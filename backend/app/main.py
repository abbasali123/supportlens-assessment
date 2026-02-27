import logging
import time
from datetime import datetime
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, SessionLocal, engine, get_db, probe_database
from app.logging_config import RequestContext, configure_logging
from app.models import Trace, TraceCategory
from app.schemas import (
    AnalyticsResponse,
    ChatRequest,
    CreateTraceRequest,
    HealthDependency,
    HealthResponse,
    TraceResponse,
)
from app.seed_data import generate_seed_traces
from app.services.analytics import build_analytics
from app.services.llm import llm_service

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()
process_started_at = time.monotonic()

app = FastAPI(title=settings.app_name, version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("x-request-id", str(uuid4()))
    with RequestContext(request_id=request_id):
        started = time.perf_counter()
        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as exc:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            logger.exception(
                "Unhandled request failure",
                extra={
                    "event": "request",
                    "method": request.method,
                    "path": request.url.path,
                    "query": request.url.query,
                    "status_code": 500,
                    "duration_ms": duration_ms,
                    "client_ip": request.client.host if request.client else "unknown",
                    "user_agent": request.headers.get("user-agent"),
                    "error": str(exc),
                },
            )
            raise

        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        response.headers["x-request-id"] = request_id

        # Health checks are noisy in orchestrated environments: log only degraded/failures.
        if request.url.path != "/health" or status_code >= 500:
            logger.info(
                "HTTP request",
                extra={
                    "event": "request",
                    "method": request.method,
                    "path": request.url.path,
                    "query": request.url.query,
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                    "client_ip": request.client.host if request.client else "unknown",
                    "user_agent": request.headers.get("user-agent"),
                },
            )
        return response


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Trace.id).first() is None:
            db.add_all(generate_seed_traces())
            db.commit()
            logger.info("Seed data loaded", extra={"event": "seed", "detail": "Inserted initial trace dataset"})
    finally:
        db.close()


@app.get("/health", response_model=HealthResponse)
def health(response: Response) -> HealthResponse:
    uptime_seconds = int(time.monotonic() - process_started_at)

    db_started = time.perf_counter()
    db_ok, db_detail = probe_database()
    db_latency = round((time.perf_counter() - db_started) * 1000, 2)

    llm_status, llm_detail, llm_latency = llm_service.probe_provider()

    dependencies = {
        "database": HealthDependency(
            status="reachable" if db_ok else "unreachable",
            detail=db_detail,
            latency_ms=db_latency,
        ),
        "llm_provider": HealthDependency(
            status=llm_status,
            detail=llm_detail,
            latency_ms=llm_latency,
        ),
    }

    if not db_ok:
        overall_status = "unhealthy"
        response.status_code = 503
    elif llm_status == "unreachable":
        overall_status = "degraded"
    elif llm_status == "not_configured":
        overall_status = "degraded"
    else:
        overall_status = "healthy"

    return HealthResponse(
        status=overall_status,
        uptime_seconds=uptime_seconds,
        dependencies=dependencies,
    )


@app.post("/chat", response_model=TraceResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> TraceResponse:
    try:
        bot_response, response_time_ms = llm_service.generate_support_response(payload.user_message)
        category = llm_service.classify_trace(payload.user_message, bot_response)
    except Exception as exc:
        logger.exception(
            "Chat request failed while calling LLM",
            extra={
                "event": "llm_chat_failure",
                "llm_status": "failed",
                "error": str(exc),
            },
        )
        raise HTTPException(status_code=502, detail=f"LLM request failed: {exc}") from exc

    trace = Trace(
        user_message=payload.user_message,
        bot_response=bot_response,
        category=category,
        response_time_ms=response_time_ms,
        timestamp=datetime.utcnow(),
    )
    db.add(trace)
    db.commit()
    db.refresh(trace)

    logger.info(
        "Trace created from chat",
        extra={
            "event": "trace_created",
            "trace_id": trace.id,
            "category": trace.category.value,
            "response_time_ms": trace.response_time_ms,
        },
    )
    return trace


@app.post("/traces", response_model=TraceResponse)
def create_trace(payload: CreateTraceRequest, db: Session = Depends(get_db)) -> TraceResponse:
    try:
        category = llm_service.classify_trace(payload.user_message, payload.bot_response)
    except Exception as exc:
        logger.exception(
            "Trace classification failed",
            extra={
                "event": "llm_classification_failure",
                "llm_status": "failed",
                "error": str(exc),
            },
        )
        raise HTTPException(status_code=502, detail=f"Classification failed: {exc}") from exc

    trace = Trace(
        user_message=payload.user_message,
        bot_response=payload.bot_response,
        category=category,
        response_time_ms=payload.response_time_ms,
        timestamp=datetime.utcnow(),
    )
    db.add(trace)
    db.commit()
    db.refresh(trace)
    logger.info(
        "Trace created from API",
        extra={
            "event": "trace_created",
            "trace_id": trace.id,
            "category": trace.category.value,
            "response_time_ms": trace.response_time_ms,
        },
    )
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
