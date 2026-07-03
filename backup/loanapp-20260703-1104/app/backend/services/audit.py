from sqlalchemy.orm import Session

from backend.models import AuditEvent


def log_audit(
    db: Session,
    *,
    action: str,
    entity_type: str,
    actor_user_id: int | None = None,
    application_id: int | None = None,
    entity_id: int | None = None,
    details: str | None = None,
) -> None:
    db.add(
        AuditEvent(
            application_id=application_id,
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
        )
    )