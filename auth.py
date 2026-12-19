"""Password hashing, session-based authentication and role-based authorization."""
import logging

import bcrypt
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

import crud
from database import get_db
from models import User

logger = logging.getLogger("support_tickets.auth")

AUTH_REQUIRED_DETAIL = "Authentication required"
FORBIDDEN_DETAIL = "You do not have permission to access this resource"


# ------------------------------------------------------- password hashing ----
def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:  # malformed hash
        return False


# --------------------------------------------------- session authentication ----
def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Authentication: the request must carry a valid session for an active user. -> 401 otherwise."""
    user_id = request.session.get("user_id")
    if user_id is None:
        logger.warning("Unauthorized access attempt: no active session (%s %s)",
                       request.method, request.url.path)
        raise HTTPException(status_code=401, detail=AUTH_REQUIRED_DETAIL)

    user = crud.get_user_by_id(db, user_id)
    if user is None or not user.is_active:
        request.session.clear()
        logger.warning("Unauthorized access attempt: invalid or inactive session user (%s %s)",
                       request.method, request.url.path)
        raise HTTPException(status_code=401, detail=AUTH_REQUIRED_DETAIL)
    return user


# ------------------------------------------------------ role authorization ----
def require_admin(request: Request, current_user: User = Depends(get_current_user)) -> User:
    """Authorization: administrators only. -> 403 otherwise."""
    if current_user.role != "admin":
        logger.warning("Forbidden access: normal user attempted administrator operation "
                       "(user_id=%s, %s %s)", current_user.id, request.method, request.url.path)
        raise HTTPException(status_code=403, detail=FORBIDDEN_DETAIL)
    return current_user


def require_normal_user(request: Request, current_user: User = Depends(get_current_user)) -> User:
    """Authorization: normal users only (user dashboard, ticket creation). -> 403 otherwise."""
    if current_user.role != "user":
        logger.warning("Forbidden access: role '%s' attempted a user-only operation "
                       "(user_id=%s, %s %s)", current_user.role, current_user.id,
                       request.method, request.url.path)
        raise HTTPException(status_code=403, detail=FORBIDDEN_DETAIL)
    return current_user
