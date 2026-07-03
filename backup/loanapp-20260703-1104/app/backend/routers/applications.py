from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from backend.config import API_PREFIX
from backend.database import get_db
from backend.deps import get_current_user
from backend.permissions import allowed_transitions_for, require_action
from backend.models import (
    Applicant,
    ApplicationStatus,
    AssignmentHistory,
    ClosureOutcome,
    LoanApplication,
    StatusHistory,
)
from backend.schemas import (
    ApplicationCreateIn,
    ApplicationDetailOut,
    ApplicationOut,
    AssignmentIn,
    ChecklistItemOut,
    ClosureIn,
    DocumentSubmissionOut,
    StatusTransitionIn,
)
from backend.services.audit import log_audit
from backend.services.checklist import (
    can_transition,
    derive_checklist,
    finalize_pending_documents,
    generate_ref_no,
    get_application,
    recalculate_completeness,
)

router = APIRouter(prefix=API_PREFIX, tags=["applications"])


def _to_out(app: LoanApplication, db: Session) -> ApplicationOut:
    from backend.models import User

    owner_u = db.query(User).filter(User.id == app.owner_user_id).first() if app.owner_user_id else None
    rm_u = db.query(User).filter(User.id == app.rm_user_id).first() if app.rm_user_id else None
    return ApplicationOut(
        id=app.id,
        application_ref_no=app.application_ref_no,
        applicant_name=app.applicant.full_name,
        loan_product_name=app.loan_product.product_name,
        branch_name=app.branch.branch_name,
        requested_amount=float(app.requested_amount),
        currency_code=app.currency_code,
        employment_type_code=app.employment_type_code,
        current_status=app.current_status.value,
        completeness_percent=app.completeness_percent,
        pending_document_count=app.pending_document_count,
        ready_for_review_flag=app.ready_for_review_flag,
        owner_name=owner_u.full_name if owner_u else None,
        rm_name=rm_u.full_name if rm_u else None,
        intake_date=app.intake_date,
        closure_outcome=app.closure_outcome.value if app.closure_outcome else None,
    )


def _to_detail(app: LoanApplication, db: Session) -> ApplicationDetailOut:
    base = _to_out(app, db)
    checklist = [
        ChecklistItemOut(
            id=i.id,
            document_type_code=i.document_type.type_code,
            document_type_name=i.document_type.type_name,
            mandatory_flag=i.mandatory_flag,
            required_count=i.required_count,
            received_count=i.received_count,
            status=i.status.value,
        )
        for i in app.checklist_items
    ]
    submissions = []
    for sub in app.submissions or []:
        version = sub.versions[-1] if sub.versions else None
        submissions.append(
            DocumentSubmissionOut(
                id=sub.id,
                document_type_name=sub.document_type.type_name,
                document_type_code=sub.document_type.type_code,
                file_name=version.original_file_name if version else "—",
                validation_status=sub.latest_validation_status.value,
                submission_source=sub.submission_source,
                received_date=sub.received_date,
                version_no=version.version_no if version else 0,
            )
        )
    a = app.applicant
    return ApplicationDetailOut(
        **base.model_dump(),
        document_submissions=submissions,
        applicant={
            "full_name": a.full_name,
            "mobile_number": a.mobile_number,
            "email_address": a.email_address,
            "customer_identifier": a.customer_identifier,
            "address_line1": a.address_line1,
            "address_line2": a.address_line2,
            "city": a.city,
            "state": a.state,
            "postal_code": a.postal_code,
            "country_code": a.country_code,
        },
        checklist_items=checklist,
        allowed_status_transitions=allowed_transitions_for(app.current_status),
    )


@router.post("/applications", response_model=ApplicationDetailOut, status_code=201)
def create_application(
    payload: ApplicationCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_action(user, "create_application")
    from backend.models import LoanProduct

    product = db.query(LoanProduct).filter(LoanProduct.id == payload.loan_product_id).first()
    if not product:
        raise HTTPException(400, "Invalid loan product")
    if not (float(product.min_amount) <= payload.requested_amount <= float(product.max_amount)):
        raise HTTPException(400, "Requested amount outside product limits")

    applicant = Applicant(**payload.applicant.model_dump())
    db.add(applicant)
    db.flush()

    app = LoanApplication(
        application_ref_no=generate_ref_no(),
        applicant_id=applicant.id,
        loan_product_id=payload.loan_product_id,
        branch_id=payload.branch_id,
        requested_amount=payload.requested_amount,
        currency_code=payload.currency_code,
        employment_type_code=payload.employment_type_code,
        applicant_profile_code=payload.applicant_profile_code,
        intake_date=payload.intake_date,
        current_status=ApplicationStatus.DRAFT,
        created_by_user_id=user.id,
    )
    db.add(app)
    db.flush()
    derive_checklist(db, app)
    recalculate_completeness(db, app)
    log_audit(db, action="CREATE", entity_type="LoanApplication", actor_user_id=user.id, application_id=app.id)
    db.commit()
    return _to_detail(get_application(db, app.id), db)


@router.get("/applications", response_model=list[ApplicationOut])
def list_applications(
    status: str | None = Query(None),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    q = (
        db.query(LoanApplication)
        .options(
            joinedload(LoanApplication.applicant),
            joinedload(LoanApplication.loan_product),
            joinedload(LoanApplication.branch),
        )
    )
    if status:
        try:
            q = q.filter(LoanApplication.current_status == ApplicationStatus(status))
        except ValueError:
            raise HTTPException(400, "Invalid status filter")
    apps = q.order_by(LoanApplication.updated_at.desc()).all()
    return [_to_out(a, db) for a in apps]


@router.get("/applications/{application_id}", response_model=ApplicationDetailOut)
def get_app(application_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    recalculate_completeness(db, app)
    if app.current_status in (
        ApplicationStatus.READY_FOR_REVIEW,
        ApplicationStatus.SENT_FOR_REVIEW,
        ApplicationStatus.CLOSED,
    ):
        finalize_pending_documents(
            db,
            app,
            reviewer_user_id=user.id,
            remarks=f"Documents accepted — application status is {app.current_status.value}.",
        )
    db.commit()
    return _to_detail(get_application(db, application_id), db)


@router.post("/applications/{application_id}/checklist/derive", response_model=ApplicationDetailOut)
def derive_app_checklist(application_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    require_action(user, "derive_checklist")
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    derive_checklist(db, app)
    recalculate_completeness(db, app)
    log_audit(db, action="DERIVE_CHECKLIST", entity_type="Checklist", actor_user_id=user.id, application_id=app.id)
    db.commit()
    return _to_detail(get_application(db, application_id), db)


@router.get("/applications/{application_id}/checklist")
def get_checklist(application_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    return {
        "application_id": app.id,
        "completeness_percent": app.completeness_percent,
        "pending_document_count": app.pending_document_count,
        "items": [
            {
                "id": i.id,
                "document_type": i.document_type.type_name,
                "status": i.status.value,
                "mandatory": i.mandatory_flag,
                "received_count": i.received_count,
            }
            for i in app.checklist_items
        ],
    }


@router.post("/applications/{application_id}/assignments", status_code=201)
def assign_application(
    application_id: int,
    payload: AssignmentIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_action(user, "assign_application")
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    app.owner_user_id = payload.owner_user_id
    app.rm_user_id = payload.rm_user_id
    db.add(
        AssignmentHistory(
            application_id=app.id,
            assigned_by_user_id=user.id,
            owner_user_id=payload.owner_user_id,
            rm_user_id=payload.rm_user_id,
            assignment_reason=payload.assignment_reason,
            reassignment_reason=payload.reassignment_reason,
        )
    )
    log_audit(db, action="ASSIGN", entity_type="Assignment", actor_user_id=user.id, application_id=app.id)
    db.commit()
    return {"status": "assigned", "owner_user_id": payload.owner_user_id}


@router.post("/applications/{application_id}/status-transitions")
def transition_status(
    application_id: int,
    payload: StatusTransitionIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    try:
        target = ApplicationStatus(payload.target_status)
    except ValueError:
        raise HTTPException(400, "Invalid target status")
    if not can_transition(app.current_status, target):
        allowed = ", ".join(allowed_transitions_for(app.current_status)) or "none"
        raise HTTPException(
            400,
            f"Transition {app.current_status.value} -> {target.value} not allowed. "
            f"Allowed from current status: {allowed}",
        )
    from backend.permissions import STATUS_ACTION_MAP

    action = STATUS_ACTION_MAP.get(target)
    if target == ApplicationStatus.SENT_FOR_REVIEW:
        action = "status_sent_for_review"
    if action:
        require_action(user, action)
    if target == ApplicationStatus.READY_FOR_REVIEW and not app.ready_for_review_flag:
        raise HTTPException(400, "Cannot mark Ready for Review — mandatory documents incomplete")
    prev = app.current_status.value
    app.current_status = target
    if target in (ApplicationStatus.READY_FOR_REVIEW, ApplicationStatus.SENT_FOR_REVIEW):
        finalized = finalize_pending_documents(
            db,
            app,
            reviewer_user_id=user.id,
            remarks=f"Documents accepted at application status {target.value}.",
        )
    else:
        finalized = 0
    db.add(
        StatusHistory(
            application_id=app.id,
            from_status=prev,
            to_status=target.value,
            changed_by_user_id=user.id,
            reason=payload.reason,
        )
    )
    log_audit(db, action="STATUS_CHANGE", entity_type="LoanApplication", actor_user_id=user.id, application_id=app.id, details=target.value)
    db.commit()
    return {"current_status": target.value, "documents_finalized": finalized}


@router.post("/applications/{application_id}/closure")
def close_application(
    application_id: int,
    payload: ClosureIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_action(user, "close_application")
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    try:
        outcome = ClosureOutcome(payload.closure_outcome)
    except ValueError:
        raise HTTPException(400, "Invalid closure outcome")
    if outcome == ClosureOutcome.READY_FOR_REVIEW and not app.ready_for_review_flag:
        raise HTTPException(400, "Application not ready for review closure")
    app.closure_outcome = outcome
    app.closure_reason = payload.closure_reason
    app.closure_date = payload.closure_date or datetime.utcnow()
    app.current_status = ApplicationStatus.CLOSED
    finalized = finalize_pending_documents(
        db,
        app,
        reviewer_user_id=user.id,
        remarks="Review completed — application closed.",
    )
    log_audit(db, action="CLOSE", entity_type="LoanApplication", actor_user_id=user.id, application_id=app.id)
    db.commit()
    return {
        "closure_outcome": outcome.value,
        "current_status": app.current_status.value,
        "documents_finalized": finalized,
    }