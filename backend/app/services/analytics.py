from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Trace, TraceCategory
from app.schemas import AnalyticsResponse, CategoryBreakdown


CATEGORY_ORDER = [
    TraceCategory.billing,
    TraceCategory.refund,
    TraceCategory.account_access,
    TraceCategory.cancellation,
    TraceCategory.general_inquiry,
]


def build_analytics(db: Session) -> AnalyticsResponse:
    total = db.query(func.count(Trace.id)).scalar() or 0
    avg_response = db.query(func.avg(Trace.response_time_ms)).scalar() or 0

    raw_counts = dict(db.query(Trace.category, func.count(Trace.id)).group_by(Trace.category).all())

    breakdown: list[CategoryBreakdown] = []
    for category in CATEGORY_ORDER:
        count = int(raw_counts.get(category, 0))
        percentage = (count / total * 100) if total else 0.0
        breakdown.append(
            CategoryBreakdown(
                category=category,
                count=count,
                percentage=round(percentage, 2),
            )
        )

    return AnalyticsResponse(
        total_traces=total,
        average_response_time_ms=round(float(avg_response), 2),
        by_category=breakdown,
    )
