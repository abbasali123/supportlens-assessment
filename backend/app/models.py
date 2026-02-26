import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TraceCategory(str, enum.Enum):
    billing = "Billing"
    refund = "Refund"
    account_access = "Account Access"
    cancellation = "Cancellation"
    general_inquiry = "General Inquiry"


class Trace(Base):
    __tablename__ = "traces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_message: Mapped[str] = mapped_column(Text, nullable=False)
    bot_response: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[TraceCategory] = mapped_column(Enum(TraceCategory, name="trace_category"), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False, default=datetime.utcnow, index=True)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
