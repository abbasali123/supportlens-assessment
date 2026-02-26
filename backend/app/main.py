from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import Trace, TraceCategory
from app.schemas import AnalyticsResponse, ChatRequest, CreateTraceRequest, TraceResponse
from app.seed_data import generate_seed_traces
from app.services.analytics import build_analytics
from app.services.llm import llm_service

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        count = db.query(Trace).count()
        if count < 20:
            db.add_all(generate_seed_traces())
            db.commit()
    finally:
        db.close()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=TraceResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> TraceResponse:
    try:
        bot_response, response_time_ms = llm_service.generate_support_response(payload.user_message)
        category = llm_service.classify_trace(payload.user_message, bot_response)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"LLM request failed: {exc}") from exc

    trace = Trace(
        user_message=payload.user_message,
        bot_response=bot_response,
        category=category,
        response_time_ms=response_time_ms,
    )
    db.add(trace)
    db.commit()
    db.refresh(trace)
    return trace


@app.post("/traces", response_model=TraceResponse)
def create_trace(payload: CreateTraceRequest, db: Session = Depends(get_db)) -> TraceResponse:
    try:
        category = llm_service.classify_trace(payload.user_message, payload.bot_response)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Classification failed: {exc}") from exc

    trace = Trace(
        user_message=payload.user_message,
        bot_response=payload.bot_response,
        category=category,
        response_time_ms=payload.response_time_ms,
    )
    db.add(trace)
    db.commit()
    db.refresh(trace)
    return trace


@app.get("/traces", response_model=list[TraceResponse])
def list_traces(
    category: TraceCategory | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[TraceResponse]:
    query = db.query(Trace)
    if category:
        query = query.filter(Trace.category == category)
    return query.order_by(Trace.timestamp.desc()).all()


@app.get("/analytics", response_model=AnalyticsResponse)
def analytics(db: Session = Depends(get_db)) -> AnalyticsResponse:
    return build_analytics(db)
