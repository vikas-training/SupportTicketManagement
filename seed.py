"""Controlled administrator set-up (the admin is NEVER created via public registration).

Reads ADMIN_NAME, ADMIN_EMAIL and ADMIN_PASSWORD from environment variables.
It is also called automatically when the application starts.
"""
import logging
import os

import crud
from auth import hash_password
from database import Base, SessionLocal, engine

logger = logging.getLogger("support_tickets.seed")


def seed_admin() -> None:
    email = os.getenv("ADMIN_EMAIL")
    password = os.getenv("ADMIN_PASSWORD")
    name = os.getenv("ADMIN_NAME", "Administrator")
    if not email or not password:
        logger.info("ADMIN_EMAIL / ADMIN_PASSWORD not set - administrator seeding skipped")
        return

    email = email.strip().lower()
    db = SessionLocal()
    try:
        if crud.get_user_by_email(db, email) is not None:
            logger.info("Administrator account already exists - seeding skipped")
            return
        admin = crud.create_user(db, name=name, email=email,
                                 hashed_password=hash_password(password), role="admin")
        logger.info("Administrator account created: user_id=%s", admin.id)
    finally:
        db.close()


if __name__ == "__main__":
    from logging_config import setup_logging

    setup_logging()
    Base.metadata.create_all(bind=engine)
    seed_admin()
