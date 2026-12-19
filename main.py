"""Online Support Ticket Management System - FastAPI application."""
import os
from contextlib import asynccontextmanager, contextmanager
from typing import Any, List

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from fastapi.exceptions import RequestValidationError

import cache
import crud
import schemas
from auth import (
    FORBIDDEN_DETAIL,
    get_current_user,
    hash_password,
    require_admin,
    require_normal_user,
    verify_password,
)
from database import Base, engine, get_db
from logging_config import setup_logging
from models import User
from seed import seed_admin

logger = setup_logging()

# ---------------------------------------------------------------------------
# Session secret comes from an environment variable - never hard-coded/logged.
# ---------------------------------------------------------------------------
SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")
if not SESSION_SECRET_KEY:
    raise RuntimeError("Environment variable SESSION_SECRET_KEY must be set before starting the app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # create the two tables if missing
    seed_admin()                           # controlled admin set-up (from env vars)
    logger.info("Application started")
    yield


app = FastAPI(
    title="Online Support Ticket Management System",
    description="FastAPI + SQLAlchemy + session-based authentication.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    session_cookie="session",
    max_age=60 * 60,       # 1 hour
    same_site="lax",
    https_only=False,      # set True when served over HTTPS
)


# ===========================================================================
# Dependencies / helpers
# ===========================================================================
def get_crud() -> Any:
    """Dependency that provides the data-access layer.
    Tests replace it with a MagicMock through app.dependency_overrides."""
    return crud


@contextmanager
def db_guard(db: Session, action: str):
    """Convert database failures into a logged ERROR and a safe HTTP 500."""
    try:
        yield
    except SQLAlchemyError as exc:
        try:
            db.rollback()
        except Exception:  # pragma: no cover - rollback must never hide the real error
            pass
        # Only the exception TYPE is logged: SQL error text can contain bound parameters.
        logger.error("Database operation failed during %s: %s", action, type(exc).__name__)
        raise HTTPException(status_code=500, detail="Database operation failed")


def get_ticket_or_404(db: Session, repo: Any, ticket_id: int):
    ticket = repo.get_ticket(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


def authorize_ticket_access(ticket: Any, user: User) -> None:
    """Ownership rule: normal users -> only their own tickets; administrators -> all.
    Cross-user access policy: HTTP 403 (documented in README)."""
    if user.role != "admin" and ticket.user_id != user.id:
        logger.warning(
            "Forbidden access: user_id=%s attempted to access ticket_id=%s owned by another user",
            user.id, ticket.id,
        )
        raise HTTPException(status_code=403, detail=FORBIDDEN_DETAIL)


# ===========================================================================
# Exception handlers (log first, then return a safe response)
# ===========================================================================
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Only loc / msg / type are kept: never echo the submitted values (they may hold passwords).
    errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    summary = "; ".join(".".join(str(part) for part in e["loc"]) + ": " + e["msg"] for e in errors)
    logger.warning("Invalid request data: %s %s - %s", request.method, request.url.path, summary)
    return JSONResponse(status_code=422, content={"detail": errors})


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    # 401/403 are logged where they are raised (auth.py / login / ownership checks);
    # 5xx are logged as ERROR where they are raised.
    if exc.status_code == 404:
        logger.warning("Resource not found: %s %s - %s", request.method, request.url.path, exc.detail)
    elif exc.status_code not in (401, 403) and exc.status_code < 500:
        logger.warning("Request failed with HTTP %s: %s %s - %s",
                       exc.status_code, request.method, request.url.path, exc.detail)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail},
                        headers=getattr(exc, "headers", None))


@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    logger.error("Unexpected application exception during %s %s: %s",
                 request.method, request.url.path, type(exc).__name__, exc_info=True)
    # No stack trace or internal detail is returned to the client.
    return JSONResponse(status_code=500, content={"detail": "An unexpected error occurred"})


# ===========================================================================
# Authentication
# ===========================================================================
@app.post("/register", response_model=schemas.RegisterResponse, status_code=201, tags=["Authentication"])
def register(payload: schemas.UserRegister, db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    """Register a normal user. The role is ALWAYS 'user'."""
    email = payload.email.lower()
    with db_guard(db, "user registration"):
        if repo.get_user_by_email(db, email) is not None:
            logger.warning("Registration failed: email already registered (%s)", email)
            raise HTTPException(status_code=409, detail="Email already registered")
        try:
            user = repo.create_user(
                db, name=payload.name, email=email,
                hashed_password=hash_password(payload.password), role="user",
            )
        except IntegrityError:  # two simultaneous registrations with the same email
            db.rollback()
            logger.warning("Registration failed: email already registered (%s)", email)
            raise HTTPException(status_code=409, detail="Email already registered")
    logger.info("New user registered: user_id=%s email=%s", user.id, user.email)
    return schemas.RegisterResponse(
        message="User registered successfully", user=schemas.UserResponse.model_validate(user)
    )


@app.post("/login", response_model=schemas.LoginResponse, tags=["Authentication"])
def login(payload: schemas.UserLogin, request: Request,
          db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    """Verify credentials and create a session (cookie)."""
    email = payload.email.lower()
    with db_guard(db, "login"):
        user = repo.get_user_by_email(db, email)

    if user is None or not verify_password(payload.password, user.password):
        logger.warning("Invalid login credentials for email=%s", email)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        logger.warning("Login refused: inactive account user_id=%s", user.id)
        raise HTTPException(status_code=403, detail="Account is inactive")

    request.session.clear()  # new session on every login (prevents session fixation)
    request.session["user_id"] = user.id
    request.session["role"] = user.role
    logger.info("User logged in successfully: user_id=%s role=%s", user.id, user.role)
    return schemas.LoginResponse(
        message="Login successful", user=schemas.UserResponse.model_validate(user)
    )


@app.post("/logout", response_model=schemas.MessageResponse, tags=["Authentication"])
def logout(request: Request, current_user: User = Depends(get_current_user)):
    """Clear the session. Later protected requests return 401."""
    request.session.clear()
    logger.info("User logged out: user_id=%s", current_user.id)
    return schemas.MessageResponse(message="Logged out successfully")


# ===========================================================================
# User dashboard
# ===========================================================================
@app.get("/dashboard", response_model=schemas.DashboardResponse, tags=["User"])
def user_dashboard(current_user: User = Depends(require_normal_user),
                   db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    with db_guard(db, "user dashboard retrieval"):
        counts = repo.get_ticket_status_counts(db, user_id=current_user.id)
        recent = repo.get_recent_tickets(db, current_user.id, 5)
    recent_tickets = [schemas.TicketResponse.model_validate(t) for t in recent]
    logger.info("User dashboard retrieved: user_id=%s", current_user.id)
    return schemas.DashboardResponse(
        message=f"Welcome, {current_user.name}! Your user ID is {current_user.id}.",
        user_id=current_user.id,
        user_name=current_user.name,
        total_tickets=sum(counts.values()),
        open_tickets=counts.get("Open", 0),
        in_progress_tickets=counts.get("In Progress", 0),
        resolved_tickets=counts.get("Resolved", 0),
        recent_tickets=recent_tickets,
    )


# ===========================================================================
# Ticket CRUD
# ===========================================================================
@app.post("/tickets", response_model=schemas.TicketResponse, status_code=201, tags=["Tickets"])
def create_ticket(payload: schemas.TicketCreate, current_user: User = Depends(require_normal_user),
                  db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    """Create a ticket. user_id is taken from the session, never from the body."""
    with db_guard(db, "ticket creation"):
        ticket = repo.create_ticket(
            db, user_id=current_user.id, title=payload.title, description=payload.description,
            category=payload.category, priority=payload.priority,
        )
    cache.invalidate_user_tickets(current_user.id)
    logger.info("Ticket created successfully: ticket_id=%s user_id=%s", ticket.id, current_user.id)
    return ticket


@app.get("/tickets", response_model=List[schemas.TicketResponse], tags=["Tickets"])
def list_my_tickets(current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    """Tickets of the logged-in user (cached per user)."""
    key = cache.ticket_list_key(current_user.id)
    cached = cache.get_cache(key)
    if cached is not None:
        logger.info("Tickets retrieved (cache hit): user_id=%s count=%s", current_user.id, len(cached))
        return cached

    with db_guard(db, "ticket retrieval"):
        tickets = repo.get_tickets_by_user(db, current_user.id)
    result = [schemas.TicketResponse.model_validate(t) for t in tickets]
    cache.set_cache(key, result)
    logger.info("Tickets retrieved (database): user_id=%s count=%s", current_user.id, len(result))
    return result


@app.get("/tickets/{ticket_id}", response_model=schemas.TicketResponse, tags=["Tickets"])
def get_ticket(ticket_id: int = Path(..., ge=1), current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    with db_guard(db, "ticket retrieval"):
        ticket = get_ticket_or_404(db, repo, ticket_id)
    authorize_ticket_access(ticket, current_user)
    logger.info("Ticket retrieved: ticket_id=%s user_id=%s", ticket.id, current_user.id)
    return ticket


def _apply_update(method: str, ticket_id: int, changes: dict, current_user: User,
                  db: Session, repo: Any):
    """Shared by PUT and PATCH."""
    with db_guard(db, "ticket update"):
        ticket = get_ticket_or_404(db, repo, ticket_id)
        authorize_ticket_access(ticket, current_user)
        owner_id = ticket.user_id
        ticket = repo.update_ticket(db, ticket, changes)
    cache.invalidate_user_tickets(owner_id)
    logger.info("Ticket updated successfully: ticket_id=%s by user_id=%s via %s",
                ticket_id, current_user.id, method)
    if current_user.role == "admin":
        logger.info("Admin activity: admin_id=%s modified ticket_id=%s via %s",
                    current_user.id, ticket_id, method)
    return ticket


@app.put("/tickets/{ticket_id}", response_model=schemas.TicketResponse, tags=["Tickets"])
def update_ticket(payload: schemas.TicketUpdate, ticket_id: int = Path(..., ge=1),
                  current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    """Full update (all editable fields required)."""
    return _apply_update("PUT", ticket_id, payload.model_dump(), current_user, db, repo)


@app.patch("/tickets/{ticket_id}", response_model=schemas.TicketResponse, tags=["Tickets"])
def patch_ticket(payload: schemas.TicketPatch, ticket_id: int = Path(..., ge=1),
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    """Partial update: only the fields sent are changed (exclude_unset=True)."""
    return _apply_update("PATCH", ticket_id, payload.model_dump(exclude_unset=True),
                         current_user, db, repo)


@app.delete("/tickets/{ticket_id}", response_model=schemas.MessageResponse, tags=["Tickets"])
def delete_ticket(ticket_id: int = Path(..., ge=1), current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    with db_guard(db, "ticket deletion"):
        ticket = get_ticket_or_404(db, repo, ticket_id)
        authorize_ticket_access(ticket, current_user)
        owner_id = ticket.user_id
        repo.delete_ticket(db, ticket)
    cache.invalidate_user_tickets(owner_id)
    logger.info("Ticket deleted: ticket_id=%s by user_id=%s", ticket_id, current_user.id)
    if current_user.role == "admin":
        logger.info("Admin activity: admin_id=%s deleted ticket_id=%s", current_user.id, ticket_id)
    return schemas.MessageResponse(message="Ticket deleted successfully")


# ===========================================================================
# Administrator endpoints
# ===========================================================================
@app.get("/admin/dashboard", response_model=schemas.AdminDashboardResponse, tags=["Admin"])
def admin_dashboard(admin: User = Depends(require_admin),
                    db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    with db_guard(db, "admin dashboard retrieval"):
        counts = repo.get_ticket_status_counts(db)
        total_users = repo.count_users(db)
    logger.info("Admin activity: admin_id=%s viewed admin dashboard", admin.id)
    return schemas.AdminDashboardResponse(
        total_users=total_users,
        total_tickets=sum(counts.values()),
        open_tickets=counts.get("Open", 0),
        in_progress_tickets=counts.get("In Progress", 0),
        resolved_tickets=counts.get("Resolved", 0),
        closed_tickets=counts.get("Closed", 0),
    )


@app.get("/admin/users", response_model=List[schemas.UserResponse], tags=["Admin"])
def admin_list_users(admin: User = Depends(require_admin),
                     db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    with db_guard(db, "user listing"):
        users = repo.get_all_users(db)
    logger.info("Admin activity: admin_id=%s retrieved all users (count=%s)", admin.id, len(users))
    return users


@app.get("/admin/tickets", response_model=List[schemas.AdminTicketResponse], tags=["Admin"])
def admin_list_tickets(admin: User = Depends(require_admin),
                       db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    with db_guard(db, "admin ticket listing"):
        tickets = repo.get_all_tickets(db)
        result = [schemas.AdminTicketResponse.model_validate(t) for t in tickets]
    logger.info("Admin activity: admin_id=%s retrieved all tickets (count=%s)", admin.id, len(result))
    return result


@app.patch("/admin/tickets/{ticket_id}", response_model=schemas.TicketResponse, tags=["Admin"])
def admin_update_ticket(payload: schemas.AdminTicketPatch, ticket_id: int = Path(..., ge=1),
                        admin: User = Depends(require_admin),
                        db: Session = Depends(get_db), repo: Any = Depends(get_crud)):
    """Administrator updates ticket status and/or priority."""
    changes = payload.model_dump(exclude_unset=True)
    with db_guard(db, "admin ticket update"):
        ticket = get_ticket_or_404(db, repo, ticket_id)
        owner_id = ticket.user_id
        ticket = repo.update_ticket(db, ticket, changes)
    cache.invalidate_user_tickets(owner_id)
    logger.info("Admin activity: Administrator updated ticket status/priority: admin_id=%s "
                "ticket_id=%s changes=%s", admin.id, ticket_id, changes)
    return ticket
