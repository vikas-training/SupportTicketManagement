"""Shared fixtures. Tests run against an isolated IN-MEMORY SQLite database and write
their log to a temporary folder, so the real database and logs/application.log
are never touched."""
import os
import tempfile

# Must be set BEFORE main.py is imported (main reads them at import time).
os.environ.setdefault("SESSION_SECRET_KEY", "pytest-only-secret-key")
os.environ["LOG_DIR"] = tempfile.mkdtemp(prefix="ticket_test_logs_")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import cache
import crud
from auth import hash_password
from database import Base, get_db
from main import app

USER_A = {"name": "Asha Rao", "email": "asha@example.com", "password": "Support@123"}
USER_B = {"name": "Bela Shah", "email": "bela@example.com", "password": "Support@456"}
ADMIN = {"name": "Admin", "email": "admin@example.com", "password": "Admin@12345"}

TICKET = {
    "title": "Unable to access email",
    "description": "The email application displays an access error.",
    "category": "Technical",
    "priority": "Medium",
}


def register_and_login(client: TestClient, creds: dict) -> None:
    r = client.post("/register", json=creds)
    assert r.status_code == 201, r.text
    r = client.post("/login", json={"email": creds["email"], "password": creds["password"]})
    assert r.status_code == 200, r.text


@pytest.fixture()
def session_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    yield factory
    engine.dispose()


@pytest.fixture()
def override_db(session_factory):
    """Point the app at the isolated test database and start with an empty cache."""
    def _get_test_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_test_db
    cache.clear_cache()
    yield
    app.dependency_overrides.clear()
    cache.clear_cache()


def _new_client() -> TestClient:
    # raise_server_exceptions=False -> unexpected errors come back as the HTTP 500 response
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def anon_client(override_db):
    return _new_client()


@pytest.fixture()
def user_client(override_db):
    client = _new_client()
    register_and_login(client, USER_A)
    return client


@pytest.fixture()
def other_client(override_db):
    client = _new_client()
    register_and_login(client, USER_B)
    return client


@pytest.fixture()
def admin_client(override_db, session_factory):
    db = session_factory()
    crud.create_user(db, name=ADMIN["name"], email=ADMIN["email"],
                     hashed_password=hash_password(ADMIN["password"]), role="admin")
    db.close()
    client = _new_client()
    r = client.post("/login", json={"email": ADMIN["email"], "password": ADMIN["password"]})
    assert r.status_code == 200, r.text
    return client


@pytest.fixture()
def ticket_payload():
    return dict(TICKET)
