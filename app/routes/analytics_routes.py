"""
Analytics routes – financial summaries and insights.

Access control:
  - Viewer:  Can access the basic summary endpoint.
  - Analyst: Same access (both roles see their own data).
  - Admin:   Sees aggregated data across all users.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.analytics import FinancialSummary
from app.services import analytics_service
from app.services.auth import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get(
    "/summary",
    response_model=FinancialSummary,
    summary="Get financial summary",
    description=(
        "Returns a comprehensive financial overview including totals, "
        "category breakdowns, monthly trends, and recent activity. "
        "Admins see data across all users; others see only their own."
    ),
)
def get_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return analytics_service.get_financial_summary(db, current_user)
