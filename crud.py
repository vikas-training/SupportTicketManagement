"""Database operations (SQLAlchemy). Every function receives the session explicitly,
which makes the whole module easy to replace with a MagicMock in tests."""
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from models import SupportTicket, User, utcnow


def _commit(db: Session) -> None:
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


# ---------------------------------------------------------------- users ----
def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.get(User, user_id)


def get_all_users(db: Session) -> List[User]:
    return db.query(User).order_by(User.id).all()


def count_users(db: Session) -> int:
    return db.query(User).count()


def create_user(db: Session, name: str, email: str, hashed_password: str, role: str = "user") -> User:
    user = User(name=name, email=email, password=hashed_password, role=role, is_active=True)
    db.add(user)
    _commit(db)
    db.refresh(user)
    return user


# -------------------------------------------------------------- tickets ----
def create_ticket(db: Session, user_id: int, title: str, description: str,
                  category: str, priority: str) -> SupportTicket:
    ticket = SupportTicket(
        title=title, description=description, category=category,
        priority=priority, status="Open", user_id=user_id,
    )
    db.add(ticket)
    _commit(db)
    db.refresh(ticket)
    return ticket


def get_ticket(db: Session, ticket_id: int) -> Optional[SupportTicket]:
    return db.get(SupportTicket, ticket_id)


def get_tickets_by_user(db: Session, user_id: int) -> List[SupportTicket]:
    return (
        db.query(SupportTicket)
        .filter(SupportTicket.user_id == user_id)
        .order_by(SupportTicket.id)
        .all()
    )


def get_recent_tickets(db: Session, user_id: int, limit: int = 5) -> List[SupportTicket]:
    return (
        db.query(SupportTicket)
        .filter(SupportTicket.user_id == user_id)
        .order_by(SupportTicket.created_at.desc(), SupportTicket.id.desc())
        .limit(limit)
        .all()
    )


def get_all_tickets(db: Session) -> List[SupportTicket]:
    return (
        db.query(SupportTicket)
        .options(joinedload(SupportTicket.user))
        .order_by(SupportTicket.id)
        .all()
    )


def update_ticket(db: Session, ticket: SupportTicket, changes: dict) -> SupportTicket:
    """Apply ONLY the keys present in `changes`; every other column is untouched."""
    for field_name, value in changes.items():
        setattr(ticket, field_name, value)
    ticket.updated_at = utcnow()
    _commit(db)
    db.refresh(ticket)
    return ticket


def delete_ticket(db: Session, ticket: SupportTicket) -> None:
    db.delete(ticket)
    _commit(db)


def get_ticket_status_counts(db: Session, user_id: Optional[int] = None) -> Dict[str, int]:
    """Return {status: count}. If user_id is given, only that user's tickets are counted."""
    query = db.query(SupportTicket.status, func.count(SupportTicket.id))
    if user_id is not None:
        query = query.filter(SupportTicket.user_id == user_id)
    rows = query.group_by(SupportTicket.status).all()
    return {status: count for status, count in rows}
