import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.config import API_PREFIX
from backend.database import get_db
from backend.deps import get_current_user
from backend.permissions import require_action
from backend.models import AIApprovalStatus, AIOutput, AIOutputType
from backend.schemas import AIApprovalIn, AIOutputOut, ReminderDraftIn
from backend.services.audit import log_audit
from backend.services.checklist import (
    get_application,
    pending_document_names,
    recalculate_completeness,
    reminder_checklist_context,
)
from backend.services.llm import (
    generate_missing_document_check,
    generate_readiness_summary,
    generate_reminder_draft,
)

router = APIRouter(prefix=API_PREFIX, tags=["ai"])


@router.post("/ai/applications/{application_id}/missing-document-check")
def create_missing_document_check(
    application_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_action(user, "missing_document_check")
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    checklist_lines = [
        (
            f"- {i.document_type.type_name}: {i.status.value} "
            f"(received {i.received_count}/{i.required_count}, mandatory={i.mandatory_flag})"
        )
        for i in app.checklist_items
    ]
    uploaded_lines = [
        f"- {sub.document_type.type_name}: {sub.versions[-1].original_file_name if sub.versions else 'no file'}"
        for sub in app.submissions
    ]
    result = generate_missing_document_check(
        applicant_name=app.applicant.full_name,
        application_ref=app.application_ref_no,
        loan_product=app.loan_product.product_name,
        employment_type=app.employment_type_code,
        checklist_lines="\n".join(checklist_lines) or "No checklist derived yet.",
        uploaded_lines="\n".join(uploaded_lines),
    )
    output = AIOutput(
        application_id=app.id,
        output_type=AIOutputType.MISSING_DOCUMENT_CHECK,
        content=json.dumps(result, indent=2),
        recommendation=result.get("recommendation"),
        model_id=result.get("model_id"),
        approval_status=AIApprovalStatus.PENDING_REVIEW,
    )
    db.add(output)
    log_audit(
        db,
        action="AI_MISSING_CHECK",
        entity_type="AIOutput",
        actor_user_id=user.id,
        application_id=app.id,
    )
    db.commit()
    return {
        "completeness_percent": app.completeness_percent,
        "pending_document_count": app.pending_document_count,
        "deterministic_missing": pending_document_names(app),
        "llm_check": result,
    }


@router.post("/ai/applications/{application_id}/reminder-drafts")
def create_reminder_draft(
    application_id: int,
    payload: ReminderDraftIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_action(user, "reminder_draft")
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    recalculate_completeness(db, app)
    checklist_summary, uploaded_summary, pending = reminder_checklist_context(app)
    due = payload.due_date or (datetime.utcnow() + timedelta(days=7)).strftime("%Y-%m-%d")
    result = generate_reminder_draft(
        applicant_name=app.applicant.full_name,
        application_ref=app.application_ref_no,
        pending_documents=pending,
        checklist_summary=checklist_summary,
        uploaded_summary=uploaded_summary,
        due_date=due,
        language=payload.language,
    )
    output = AIOutput(
        application_id=app.id,
        output_type=AIOutputType.REMINDER_DRAFT,
        content=result["content"],
        model_id=result["model_id"],
        approval_status=AIApprovalStatus.PENDING_REVIEW,
    )
    db.add(output)
    log_audit(db, action="AI_REMINDER", entity_type="AIOutput", actor_user_id=user.id, application_id=app.id)
    db.commit()
    db.refresh(output)
    return {
        **AIOutputOut.model_validate(output).model_dump(),
        "pending_documents": result.get("pending_documents", pending),
    }


@router.post("/ai/applications/{application_id}/readiness-summaries", response_model=AIOutputOut)
def create_readiness_summary(
    application_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_action(user, "readiness_summary")
    app = get_application(db, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    checklist_lines = [
        f"- {i.document_type.type_name}: {i.status.value} (received {i.received_count})"
        for i in app.checklist_items
    ]
    validation_lines = []
    for sub in app.submissions:
        validation_lines.append(
            f"- {sub.document_type.type_name}: {sub.latest_validation_status.value}"
        )
    result = generate_readiness_summary(
        applicant_name=app.applicant.full_name,
        application_ref=app.application_ref_no,
        checklist_summary="\n".join(checklist_lines),
        validation_summary="\n".join(validation_lines) or "No documents validated yet.",
    )
    output = AIOutput(
        application_id=app.id,
        output_type=AIOutputType.READINESS_SUMMARY,
        content=result["content"],
        recommendation=result["recommendation"],
        model_id=result["model_id"],
        approval_status=AIApprovalStatus.PENDING_REVIEW,
    )
    db.add(output)
    log_audit(db, action="AI_READINESS", entity_type="AIOutput", actor_user_id=user.id, application_id=app.id)
    db.commit()
    db.refresh(output)
    return AIOutputOut.model_validate(output)


@router.post("/ai/outputs/{output_id}/approvals")
def approve_ai_output(
    output_id: int,
    payload: AIApprovalIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_action(user, "approve_ai_output")
    output = db.query(AIOutput).filter(AIOutput.id == output_id).first()
    if not output:
        raise HTTPException(404, "AI output not found")
    if payload.decision not in ("Approved", "Rejected"):
        raise HTTPException(400, "decision must be Approved or Rejected")
    output.approval_status = (
        AIApprovalStatus.APPROVED if payload.decision == "Approved" else AIApprovalStatus.REJECTED
    )
    output.reviewer_comments = payload.reviewer_comments
    output.reviewed_by_user_id = user.id
    log_audit(
        db,
        action="AI_REVIEW",
        entity_type="AIOutput",
        actor_user_id=user.id,
        application_id=output.application_id,
        entity_id=output.id,
        details=payload.decision,
    )
    db.commit()
    return {"approval_status": output.approval_status.value}


@router.get("/applications/{application_id}/ai-outputs", response_model=list[AIOutputOut])
def list_ai_outputs(application_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    rows = (
        db.query(AIOutput)
        .filter(AIOutput.application_id == application_id)
        .order_by(AIOutput.created_at.desc())
        .all()
    )
    return [AIOutputOut.model_validate(r) for r in rows]