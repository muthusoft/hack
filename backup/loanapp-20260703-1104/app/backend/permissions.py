"""Role-based action permissions and workflow guide (mirrors API enforcement)."""
from __future__ import annotations

from backend.models import ApplicationStatus, User, UserRole
from backend.services.checklist import ALLOWED_TRANSITIONS, can_transition

ACTION_ROLES: dict[str, set[UserRole]] = {
    "create_application": {UserRole.LOAN_OFFICER, UserRole.SUPERVISOR, UserRole.ADMIN},
    "derive_checklist": {UserRole.LOAN_OFFICER, UserRole.OPERATIONS, UserRole.SUPERVISOR, UserRole.ADMIN},
    "upload_document": {
        UserRole.LOAN_OFFICER,
        UserRole.OPERATIONS,
        UserRole.RELATIONSHIP_MANAGER,
        UserRole.ADMIN,
    },
    "validate_document": {UserRole.OPERATIONS, UserRole.REVIEWER, UserRole.SUPERVISOR, UserRole.ADMIN},
    "missing_document_check": {
        UserRole.LOAN_OFFICER,
        UserRole.RELATIONSHIP_MANAGER,
        UserRole.OPERATIONS,
        UserRole.REVIEWER,
        UserRole.SUPERVISOR,
        UserRole.ADMIN,
    },
    "assign_application": {UserRole.ADMIN},
    "reminder_draft": {
        UserRole.RELATIONSHIP_MANAGER,
        UserRole.LOAN_OFFICER,
        UserRole.OPERATIONS,
        UserRole.ADMIN,
    },
    "readiness_summary": {UserRole.REVIEWER, UserRole.OPERATIONS, UserRole.SUPERVISOR, UserRole.ADMIN},
    "status_under_validation": {
        UserRole.LOAN_OFFICER,
        UserRole.OPERATIONS,
        UserRole.RELATIONSHIP_MANAGER,
        UserRole.SUPERVISOR,
        UserRole.ADMIN,
    },
    "status_awaiting_customer": {
        UserRole.LOAN_OFFICER,
        UserRole.OPERATIONS,
        UserRole.RELATIONSHIP_MANAGER,
        UserRole.SUPERVISOR,
        UserRole.ADMIN,
    },
    "status_ready_for_review": {UserRole.OPERATIONS, UserRole.REVIEWER, UserRole.SUPERVISOR, UserRole.ADMIN},
    "status_sent_for_review": {UserRole.REVIEWER, UserRole.OPERATIONS, UserRole.SUPERVISOR, UserRole.ADMIN},
    "approve_ai_output": {UserRole.REVIEWER, UserRole.OPERATIONS, UserRole.SUPERVISOR, UserRole.ADMIN},
    "close_application": {UserRole.REVIEWER, UserRole.OPERATIONS, UserRole.SUPERVISOR, UserRole.ADMIN},
}

STATUS_ACTION_MAP: dict[ApplicationStatus, str] = {
    ApplicationStatus.UNDER_VALIDATION: "status_under_validation",
    ApplicationStatus.AWAITING_CUSTOMER: "status_awaiting_customer",
    ApplicationStatus.READY_FOR_REVIEW: "status_ready_for_review",
    ApplicationStatus.DOCUMENTS_PENDING: "status_under_validation",
    ApplicationStatus.SENT_FOR_REVIEW: "status_ready_for_review",
    ApplicationStatus.CLOSED: "close_application",
    ApplicationStatus.CANCELLED: "status_awaiting_customer",
}

WORKFLOW_STEPS: list[dict[str, str]] = [
    {
        "step": "1",
        "phase": "Intake",
        "actor": "Loan Officer",
        "action": "Create application, derive checklist, upload received documents",
    },
    {
        "step": "2",
        "phase": "Completeness",
        "actor": "Loan Officer / RM",
        "action": "Run LLM missing-document check; generate customer reminder drafts",
    },
    {
        "step": "3",
        "phase": "Admin assignment",
        "actor": "Admin",
        "action": "Assign Loan Officer (owner) and Relationship Manager to the application (optional — reviewers still access all apps)",
    },
    {
        "step": "4",
        "phase": "Operations",
        "actor": "Operations User",
        "action": "Move case to Under Validation when document collection is underway",
    },
    {
        "step": "5",
        "phase": "Review prep",
        "actor": "Operations",
        "action": "Generate AI readiness summary when documents are complete",
    },
    {
        "step": "6",
        "phase": "Review",
        "actor": "Reviewer",
        "action": "Open any application from the queue; approve AI summary",
    },
    {
        "step": "7",
        "phase": "Review completion",
        "actor": "Reviewer",
        "action": "Mark Ready for Review → Send for Review → Close application",
    },
]


def user_can(user: User, action: str) -> bool:
    if user.role == UserRole.ADMIN:
        return True
    return user.role in ACTION_ROLES.get(action, set())


def require_action(user: User, action: str) -> None:
    from fastapi import HTTPException

    if not user_can(user, action):
        roles = sorted(r.value for r in ACTION_ROLES.get(action, set()))
        raise HTTPException(
            status_code=403,
            detail=f"Insufficient permissions. Allowed roles: {', '.join(roles)}",
        )


def allowed_transitions_for(status: ApplicationStatus) -> list[str]:
    return sorted(s.value for s in ALLOWED_TRANSITIONS.get(status, set()))


def permissions_payload() -> dict:
    return {action: sorted(r.value for r in roles) for action, roles in ACTION_ROLES.items()}


def workflow_payload() -> dict:
    return {"steps": WORKFLOW_STEPS, "permissions": permissions_payload()}