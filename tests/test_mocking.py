"""MagicMock tests.

The data-access layer (crud) is injected into the endpoints with Depends(get_crud).
Here we REPLACE that dependency with a MagicMock through app.dependency_overrides, so
each endpoint is tested in isolation - no real database logic runs. The authenticated
user and the DB session are replaced as well. The application itself is NOT mocked.
"""
import logging
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import ANY, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

import cache
from auth import get_current_user
from database import get_db
from main import app, get_crud

FAKE_USER = SimpleNamespace(id=1, name="Asha Rao", email="asha@example.com", role="user", is_active=True)
NOW = datetime(2026, 12, 16, 10, 30, 0)


def sample_ticket(**overrides):
    data = dict(id=1, title="Unable to access email",
                description="The email application displays an access error.",
                category="Technical", priority="Medium", status="Open",
                user_id=1, created_at=NOW, updated_at=NOW)
    data.update(overrides)
    return SimpleNamespace(**data)


@pytest.fixture()
def mock_repo():
    return MagicMock(name="mock_crud")


@pytest.fixture()
def mocked_client(mock_repo):
    """TestClient whose dependencies (crud, current user, db session) are mocked."""
    app.dependency_overrides[get_crud] = lambda: mock_repo
    app.dependency_overrides[get_current_user] = lambda: FAKE_USER
    app.dependency_overrides[get_db] = lambda: MagicMock(name="mock_db_session")
    cache.clear_cache()
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()
    cache.clear_cache()


# ---------------------------------------------------------------- Test 1 ----
def test_mock_get_ticket_success(mocked_client, mock_repo):
    mock_repo.get_ticket.return_value = sample_ticket()

    r = mocked_client.get("/tickets/1")

    assert r.status_code == 200
    body = r.json()
    assert body["id"] == 1
    assert body["title"] == "Unable to access email"
    assert body["status"] == "Open"
    assert body["user_id"] == 1
    mock_repo.get_ticket.assert_called_once_with(ANY, 1)  # the mock really replaced crud


# ---------------------------------------------------------------- Test 2 ----
def test_mock_get_ticket_not_found(mocked_client, mock_repo):
    mock_repo.get_ticket.return_value = None  # simulate a missing ticket

    r = mocked_client.get("/tickets/42")

    assert r.status_code == 404
    assert r.json() == {"detail": "Ticket not found"}
    mock_repo.get_ticket.assert_called_once_with(ANY, 42)


# ---------------------------------------------------------------- Test 3 ----
def test_mock_post_create_ticket(mocked_client, mock_repo):
    mock_repo.create_ticket.return_value = sample_ticket(id=7)
    payload = {"title": "Unable to access email",
               "description": "The email application displays an access error.",
               "category": "Technical", "priority": "Medium",
               "user_id": 999}  # must be ignored - ownership comes from the session

    r = mocked_client.post("/tickets", json=payload)

    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 7 and body["status"] == "Open" and body["user_id"] == 1
    mock_repo.create_ticket.assert_called_once_with(
        ANY, user_id=1, title="Unable to access email",
        description="The email application displays an access error.",
        category="Technical", priority="Medium",
    )


# ---------------------------------------------------------------- Test 4 ----
def test_mock_dependency_raises_exception(mocked_client, mock_repo, caplog):
    mock_repo.create_ticket.side_effect = SQLAlchemyError("simulated failure SECRET-DETAIL")
    payload = {"title": "T", "description": "D", "category": "General", "priority": "Low"}

    with caplog.at_level(logging.INFO, logger="support_tickets"):
        r = mocked_client.post("/tickets", json=payload)

    assert r.status_code == 500
    assert r.json() == {"detail": "Database operation failed"}
    assert "SECRET-DETAIL" not in r.text                      # no internal detail leaked
    errors = [rec for rec in caplog.records if rec.levelno == logging.ERROR]
    assert any("Database operation failed during ticket creation" in rec.getMessage() for rec in errors)
    mock_repo.create_ticket.assert_called_once()


# -------------------------------------------------- exception scenarios E01-E06 ----
def test_E01_database_failure_during_ticket_creation(mocked_client, mock_repo, caplog):
    mock_repo.create_ticket.side_effect = SQLAlchemyError("db down")
    with caplog.at_level(logging.INFO, logger="support_tickets"):
        r = mocked_client.post("/tickets", json={"title": "T", "description": "D",
                                                 "category": "Billing", "priority": "High"})
    assert r.status_code == 500
    assert any(rec.levelno == logging.ERROR and "ticket creation" in rec.getMessage()
               for rec in caplog.records)


def test_E02_database_failure_during_ticket_retrieval(mocked_client, mock_repo, caplog):
    mock_repo.get_tickets_by_user.side_effect = SQLAlchemyError("db down")
    with caplog.at_level(logging.INFO, logger="support_tickets"):
        r = mocked_client.get("/tickets")
    assert r.status_code == 500
    assert r.json() == {"detail": "Database operation failed"}
    assert any(rec.levelno == logging.ERROR and "ticket retrieval" in rec.getMessage()
               for rec in caplog.records)


def test_E03_unexpected_exception_during_ticket_update(mocked_client, mock_repo, caplog):
    mock_repo.get_ticket.return_value = sample_ticket()
    mock_repo.update_ticket.side_effect = RuntimeError("boom - internal detail")
    with caplog.at_level(logging.INFO, logger="support_tickets"):
        r = mocked_client.patch("/tickets/1", json={"priority": "High"})
    assert r.status_code == 500
    assert r.json() == {"detail": "An unexpected error occurred"}
    assert "boom" not in r.text and "Traceback" not in r.text
    assert any(rec.levelno == logging.ERROR and "Unexpected application exception" in rec.getMessage()
               for rec in caplog.records)


def test_E04_unexpected_exception_during_ticket_deletion(mocked_client, mock_repo, caplog):
    mock_repo.get_ticket.return_value = sample_ticket()
    mock_repo.delete_ticket.side_effect = RuntimeError("boom - internal detail")
    with caplog.at_level(logging.INFO, logger="support_tickets"):
        r = mocked_client.delete("/tickets/1")
    assert r.status_code == 500
    assert r.json() == {"detail": "An unexpected error occurred"}
    assert any(rec.levelno == logging.ERROR for rec in caplog.records)


def test_E05_mocked_dependency_raises_exception(mocked_client, mock_repo, caplog):
    mock_repo.get_ticket.side_effect = ValueError("controlled mock failure")
    with caplog.at_level(logging.INFO, logger="support_tickets"):
        r = mocked_client.get("/tickets/1")
    assert r.status_code == 500
    assert r.json() == {"detail": "An unexpected error occurred"}
    assert "controlled mock failure" not in r.text
    assert any(rec.levelno == logging.ERROR and "ValueError" in rec.getMessage()
               for rec in caplog.records)


def test_E06_database_session_dependency_fails(mock_repo, caplog):
    def broken_db_session():
        raise RuntimeError("session unavailable: internal detail")
        yield  # pragma: no cover  (makes this a generator dependency like get_db)

    app.dependency_overrides[get_db] = broken_db_session
    app.dependency_overrides[get_crud] = lambda: mock_repo
    app.dependency_overrides[get_current_user] = lambda: FAKE_USER
    try:
        with caplog.at_level(logging.INFO, logger="support_tickets"):
            r = TestClient(app, raise_server_exceptions=False).get("/tickets")
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 500
    assert r.json() == {"detail": "An unexpected error occurred"}
    assert "internal detail" not in r.text
    assert any(rec.levelno == logging.ERROR for rec in caplog.records)


# ------------------------------------------------------- extra mock tests ----
def test_mock_cache_avoids_second_database_call(mocked_client, mock_repo):
    mock_repo.get_tickets_by_user.return_value = [sample_ticket()]
    first = mocked_client.get("/tickets")
    second = mocked_client.get("/tickets")
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert mock_repo.get_tickets_by_user.call_count == 1  # 2nd response came from the cache


def test_mock_other_users_ticket_is_forbidden(mocked_client, mock_repo):
    mock_repo.get_ticket.return_value = sample_ticket(user_id=2)  # owned by someone else
    r = mocked_client.get("/tickets/1")
    assert r.status_code == 403
    mock_repo.update_ticket.assert_not_called()
