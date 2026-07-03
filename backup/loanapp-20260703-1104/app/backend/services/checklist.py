from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session, joinedload

from backend.models import (
    ApplicationChecklistItem,
    ApplicationStatus,
    ChecklistItemStatus,
    DocumentSubmission,
    DocumentType,
    DocumentValidation,
    FollowUpTask,
    LoanApplication,
    ValidationStatus,
)


SALARIED_HOME_TYPES = ("KYC", "SALARY_SLIPS", "BANK_STATEMENTS", "ADDRESS_PROOF")


def generate_ref_no() -> str:
    return f"LA-{datetime.now().strftime('%Y%m%d')}-{datetime.now().strftime('%H%M%S')}"


def derive_checklist(db: Session, application: LoanApplication) -> list[ApplicationChecklistItem]:
    existing = {
        item.document_type_id: item
        for item in application.checklist_items
    }
    types = (
        db.query(DocumentType)
        .filter(DocumentType.type_code.in_(SALARIED_HOME_TYPES))
        .all()
    )
    items: list[ApplicationChecklistItem] = []
    for dt in types:
        if dt.id in existing:
            items.append(existing[dt.id])
            continue
        item = ApplicationChecklistItem(
            application_id=application.id,
            document_type_id=dt.id,
            mandatory_flag=True,
            required_count=2 if dt.type_code == "SALARY_SLIPS" else 1,
            received_count=0,
            status=ChecklistItemStatus.MISSING,
        )
        db.add(item)
        items.append(item)
    db.flush()
    _sync_checklist_from_submissions(db, application)
    return items


def _sync_checklist_from_submissions(db: Session, application: LoanApplication) -> None:
    submissions = (
        db.query(DocumentSubmission)
        .filter(DocumentSubmission.application_id == application.id)
        .all()
    )
    by_type: dict[int, list[DocumentSubmission]] = {}
    for sub in submissions:
        by_type.setdefault(sub.document_type_id, []).append(sub)

    for item in application.checklist_items:
        subs = by_type.get(item.document_type_id, [])
        item.received_count = len(subs)
        if not subs:
            if item.status != ChecklistItemStatus.WAIVED:
                item.status = ChecklistItemStatus.MISSING
            continue
        latest = subs[-1]
        if item.status == ChecklistItemStatus.WAIVED:
            continue
        if latest.latest_validation_status == ValidationStatus.VALID:
            item.status = ChecklistItemStatus.VALID
        elif latest.latest_validation_status == ValidationStatus.INVALID:
            item.status = ChecklistItemStatus.INVALID
        elif latest.latest_validation_status == ValidationStatus.RESUBMISSION_REQUIRED:
            item.status = ChecklistItemStatus.INVALID
        else:
            item.status = ChecklistItemStatus.PENDING_REVIEW


def finalize_pending_documents(
    db: Session,
    application: LoanApplication,
    *,
    reviewer_user_id: int,
    remarks: str = "Review completed — documents accepted.",
) -> int:
    """Mark pending submissions Valid when application review completes."""
    submissions = (
        db.query(DocumentSubmission)
        .options(joinedload(DocumentSubmission.versions))
        .filter(
            DocumentSubmission.application_id == application.id,
            DocumentSubmission.latest_validation_status == ValidationStatus.PENDING_REVIEW,
        )
        .all()
    )
    for sub in submissions:
        version = sub.versions[-1] if sub.versions else None
        sub.latest_validation_status = ValidationStatus.VALID
        db.add(
            DocumentValidation(
                submission_id=sub.id,
                version_id=version.id if version else None,
                validation_status=ValidationStatus.VALID,
                remarks=remarks,
                validated_by_user_id=reviewer_user_id,
                used_llm=False,
            )
        )
    if submissions:
        recalculate_completeness(db, application)
    return len(submissions)


def _mandatory_satisfied(item: ApplicationChecklistItem) -> bool:
    if item.status in (ChecklistItemStatus.VALID, ChecklistItemStatus.WAIVED):
        return True
    if item.status == ChecklistItemStatus.INVALID:
        return False
    return item.received_count >= item.required_count


def recalculate_completeness(db: Session, application: LoanApplication) -> None:
    _sync_checklist_from_submissions(db, application)
    mandatory = [i for i in application.checklist_items if i.mandatory_flag]
    if not mandatory:
        application.completeness_percent = 0
        application.pending_document_count = 0
        application.ready_for_review_flag = False
        return

    satisfied = 0
    pending = 0
    for item in mandatory:
        if _mandatory_satisfied(item):
            satisfied += 1
        else:
            pending += 1
            _ensure_task(db, application, item)

    application.completeness_percent = int(round(100 * satisfied / len(mandatory)))
    application.pending_document_count = pending
    application.ready_for_review_flag = all(_mandatory_satisfied(i) for i in mandatory)
    if application.current_status == ApplicationStatus.DRAFT and satisfied > 0:
        application.current_status = ApplicationStatus.DOCUMENTS_PENDING


def _ensure_task(db: Session, application: LoanApplication, item: ApplicationChecklistItem) -> None:
    dt = item.document_type
    title = f"Resolve {dt.type_name}"
    existing = (
        db.query(FollowUpTask)
        .filter(
            FollowUpTask.application_id == application.id,
            FollowUpTask.title == title,
            FollowUpTask.resolved.is_(False),
        )
        .first()
    )
    if existing:
        return
    owner = application.owner_user_id or application.created_by_user_id
    db.add(
        FollowUpTask(
            application_id=application.id,
            title=title,
            description=f"Mandatory document {dt.type_name} is {item.status.value}.",
            owner_user_id=owner,
            priority="High",
            due_date=datetime.utcnow(),
        )
    )


def get_application(db: Session, app_id: int) -> LoanApplication | None:
    return (
        db.query(LoanApplication)
        .options(
            joinedload(LoanApplication.applicant),
            joinedload(LoanApplication.loan_product),
            joinedload(LoanApplication.branch),
            joinedload(LoanApplication.checklist_items).joinedload(
                ApplicationChecklistItem.document_type
            ),
            joinedload(LoanApplication.submissions).joinedload(DocumentSubmission.document_type),
            joinedload(LoanApplication.submissions).joinedload(DocumentSubmission.versions),
        )
        .filter(LoanApplication.id == app_id)
        .first()
    )


def pending_document_names(application: LoanApplication) -> list[str]:
    """Documents the customer still needs to submit (excludes received items under internal review)."""
    names: list[str] = []
    for item in application.checklist_items:
        if not item.mandatory_flag or _mandatory_satisfied(item):
            continue
        name = item.document_type.type_name
        if item.status == ChecklistItemStatus.INVALID:
            names.append(f"{name} (resubmission required)")
        elif item.received_count > 0 and item.received_count < item.required_count:
            need = item.required_count - item.received_count
            names.append(f"{name} ({need} more of {item.required_count} required)")
        else:
            names.append(name)
    return names


def reminder_checklist_context(application: LoanApplication) -> tuple[str, str, list[str]]:
    """Build checklist/upload context and accurate pending list for reminder LLM."""
    checklist_lines = [
        (
            f"- {i.document_type.type_name}: {i.status.value} "
            f"(received {i.received_count}/{i.required_count}, mandatory={i.mandatory_flag})"
        )
        for i in application.checklist_items
    ]
    uploaded_lines = [
        f"- {sub.document_type.type_name}: {sub.versions[-1].original_file_name if sub.versions else 'no file'}"
        for sub in application.submissions or []
    ]
    pending = pending_document_names(application)
    return "\n".join(checklist_lines) or "No checklist derived yet.", "\n".join(uploaded_lines), pending


ALLOWED_TRANSITIONS: dict[ApplicationStatus, set[ApplicationStatus]] = {
    ApplicationStatus.DRAFT: {ApplicationStatus.DOCUMENTS_PENDING, ApplicationStatus.CANCELLED},
    ApplicationStatus.DOCUMENTS_PENDING: {
        ApplicationStatus.UNDER_VALIDATION,
        ApplicationStatus.AWAITING_CUSTOMER,
        ApplicationStatus.READY_FOR_REVIEW,
        ApplicationStatus.CANCELLED,
    },
    ApplicationStatus.UNDER_VALIDATION: {
        ApplicationStatus.AWAITING_CUSTOMER,
        ApplicationStatus.READY_FOR_REVIEW,
        ApplicationStatus.DOCUMENTS_PENDING,
    },
    ApplicationStatus.AWAITING_CUSTOMER: {
        ApplicationStatus.DOCUMENTS_PENDING,
        ApplicationStatus.UNDER_VALIDATION,
        ApplicationStatus.CANCELLED,
    },
    ApplicationStatus.READY_FOR_REVIEW: {
        ApplicationStatus.SENT_FOR_REVIEW,
        ApplicationStatus.UNDER_VALIDATION,
        ApplicationStatus.CLOSED,
    },
    ApplicationStatus.SENT_FOR_REVIEW: {ApplicationStatus.CLOSED},
}


def can_transition(current: ApplicationStatus, target: ApplicationStatus) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, set())