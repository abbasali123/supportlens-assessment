from datetime import datetime

from pydantic import BaseModel, Field

from app.models import TraceCategory


class ChatRequest(BaseModel):
    user_message: str = Field(min_length=1, max_length=2000)


class CreateTraceRequest(BaseModel):
    user_message: str = Field(min_length=1, max_length=2000)
    bot_response: str = Field(min_length=1, max_length=5000)
    response_time_ms: int = Field(ge=1, le=60000)


class TraceResponse(BaseModel):
    id: str
    user_message: str
    bot_response: str
    category: TraceCategory
    timestamp: datetime
    response_time_ms: int

    model_config = {"from_attributes": True}


class CategoryBreakdown(BaseModel):
    category: TraceCategory
    count: int
    percentage: float


class AnalyticsResponse(BaseModel):
    total_traces: int
    average_response_time_ms: float
    by_category: list[CategoryBreakdown]


class HealthDependency(BaseModel):
    status: str
    detail: str
    latency_ms: float | None = None


class HealthResponse(BaseModel):
    status: str
    uptime_seconds: int
    dependencies: dict[str, HealthDependency]
