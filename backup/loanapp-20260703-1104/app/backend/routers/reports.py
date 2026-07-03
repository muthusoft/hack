from fastapi import APIRouter, Depends

from backend.deps import get_current_user
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.config import API_PREFIX
from backend.database import get_db
from backend.deps import get_current_user
from backend.models import ApplicationStatus, FollowUpTask, LoanApplication
from backend.schemas import ReportSummaryOut

router = APIRouter(prefix=API_PREFIX, tags=["reports"])


@router.get("/reports/applications", response_model=ReportSummaryOut)
def application_report(db: Session = Depends(get_db), user=Depends(get_current_user)):
    total = db.query(LoanApplication).count()
    ready = (
        db.query(LoanApplication)
        .filter(LoanApplication.current_status == ApplicationStatus.READY_FOR_REVIEW)
        .count()
    )
    pending = (
        db.query(LoanApplication)
        .filter(LoanApplication.current_status == ApplicationStatus.DOCUMENTS_PENDING)
        .count()
    )
    avg = db.query(func.avg(LoanApplication.completeness_percent)).scalar() or 0
    closed = (
        db.query(LoanApplication)
        .filter(LoanApplication.current_status == ApplicationStatus.CLOSED)
        .count()
    )
    overdue = db.query(FollowUpTask).filter(FollowUpTask.resolved.is_(False)).count()
    return ReportSummaryOut(
        total_applications=total,
        ready_for_review_count=ready,
        documents_pending_count=pending,
        closed_count=closed,
        average_completeness=round(float(avg), 1),
        overdue_tasks=overdue,
    )