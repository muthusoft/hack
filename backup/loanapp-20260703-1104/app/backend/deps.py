from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User, UserRole


def get_current_user(
    db: Session = Depends(get_db),
    x_user_id: int = Header(default=1, alias="X-User-Id"),
) -> User:
    user = db.query(User).filter(User.id == x_user_id, User.active_flag.is_(True)).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid user")
    return user


def require_roles(user: User, roles: set[UserRole]) -> None:
    if user.role not in roles and user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Insufficient permissions")