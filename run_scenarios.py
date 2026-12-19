"""Executes the P/N/E scenarios (P01-P17, N01-N18, E01-E06) against the real application.

* Uses an isolated in-memory database (the real support_tickets.db is never touched).
* Writes the genuine application log to logs/application.log (it is reset at the start).
* Checks, for every scenario, the HTTP status AND that the expected log line was written.
* Produces:  Evidence/scenario_results.md  and  Evidence/Scenario_Verification_Sheet.md

The log is produced by REAL execution - nothing is written by hand.
"""
import json
import os
import re
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SESSION_SECRET_KEY", "scenario-runner-secret-key")
os.environ["LOG_DIR"] = "logs"

LOG_FILE = ROOT / "logs" / "application.log"
LOG_FILE.parent.mkdir(exist_ok=True)
LOG_FILE.write_text("", encoding="utf-8")  # start with a clean log

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.exc import SQLAlchemyError  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import cache  # noqa: E402
import crud  # noqa: E402
from auth import get_current_user, hash_password  # noqa: E402
from database import Base, get_db  # noqa: E402
from main import app, get_crud  # noqa: E402

# ------------------------------------------------------------------ set-up ----
engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
Base.metadata.create_all(bind=engine)
Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _db():
    db = Session()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _db
cache.clear_cache()

ADMIN = {"email": "admin@example.com", "password": "Admin@12345"}
USER_A = {"name": "Asha Rao", "email": "asha@example.com", "password": "Support@123"}
USER_B = {"name": "Bela Shah", "email": "bela@example.com", "password": "Support@456"}
TICKET = {"title": "Unable to access email",
          "description": "The email application displays an access error.",
          "category": "Technical", "priority": "Medium"}

_db_session = Session()
crud.create_user(_db_session, name="Administrator", email=ADMIN["email"],
                 hashed_password=hash_password(ADMIN["password"]), role="admin")
_db_session.close()


def new_client():
    return TestClient(app, raise_server_exceptions=False)


anon, user_a, user_b, admin = new_client(), new_client(), new_client(), new_client()

# ---------------------------------------------------------------- recorder ----
results = []  # one dict per scenario


def slug(text):
    return "".join(w.capitalize() for w in re.findall(r"[A-Za-z0-9]+", text))


def step(sid, title, client, method, url, expected, level=None, fragment=None, **kwargs):
    before = len(LOG_FILE.read_text(encoding="utf-8"))
    resp = client.request(method, url, **kwargs)
    new_log = LOG_FILE.read_text(encoding="utf-8")[before:]
    try:
        body = resp.json()
    except ValueError:
        body = resp.text
    log_line = next((ln for ln in new_log.splitlines()
                     if f"| {level} |" in ln and fragment in ln), None) if level else None
    results.append({
        "id": sid, "title": title, "method": method, "url": url,
        "request": kwargs.get("json"), "expected": expected, "status": resp.status_code,
        "status_ok": resp.status_code == expected, "body": body,
        "level": level, "fragment": fragment,
        "log_ok": log_line is not None, "log_line": log_line,
    })
    return resp


@contextmanager
def overrides(mapping):
    app.dependency_overrides.update(mapping)
    cache.clear_cache()
    try:
        yield
    finally:
        for key in mapping:
            app.dependency_overrides.pop(key, None)
        app.dependency_overrides[get_db] = _db


FAKE_USER = SimpleNamespace(id=1, name="Asha Rao", email="asha@example.com", role="user", is_active=True)
NOW = datetime(2026, 12, 16, 10, 30)
FAKE_TICKET = SimpleNamespace(id=1, title="T", description="D", category="Technical", priority="Medium",
                              status="Open", user_id=1, created_at=NOW, updated_at=NOW)

# ===================================================== registration & login ====
step("P01", "Register new normal user", anon, "POST", "/register", 201, "INFO", "New user registered", json=USER_A)
step("N01", "Register invalid email", anon, "POST", "/register", 422, "WARNING", "Invalid request data",
     json={**USER_A, "email": "asha.example.com"})
step("N02", "Register duplicate email", anon, "POST", "/register", 409, "WARNING", "Registration failed", json=USER_A)
step("N03", "Register missing mandatory fields", anon, "POST", "/register", 422, "WARNING", "Invalid request data",
     json={"email": "asha2@example.com", "password": "Support@123"})
step("N18", "Public registration tries admin role", anon, "POST", "/register", 422, "WARNING", "Invalid request data",
     json={"name": "Evil", "email": "evil@example.com", "password": "Support@123", "role": "admin"})
step("N04", "Login incorrect password", anon, "POST", "/login", 401, "WARNING", "Invalid login credentials",
     json={"email": USER_A["email"], "password": "WrongPassword"})
step("N05", "Login unregistered email", anon, "POST", "/login", 401, "WARNING", "Invalid login credentials",
     json={"email": "unknown@example.com", "password": "Support@123"})
step("N06", "Dashboard without login", anon, "GET", "/dashboard", 401, "WARNING", "Unauthorized access attempt")

step("P02", "Login valid credentials", user_a, "POST", "/login", 200, "INFO", "User logged in successfully",
     json={"email": USER_A["email"], "password": USER_A["password"]})
step("P03", "Access user dashboard", user_a, "GET", "/dashboard", 200, "INFO", "User dashboard retrieved")

# ============================================================== ticket creation ====
step("N09", "Create ticket missing title", user_a, "POST", "/tickets", 422, "WARNING", "Invalid request data",
     json={k: v for k, v in TICKET.items() if k != "title"})
step("N10", "Create ticket empty description", user_a, "POST", "/tickets", 422, "WARNING", "Invalid request data",
     json={**TICKET, "description": ""})
step("N11", "Create ticket invalid priority", user_a, "POST", "/tickets", 422, "WARNING", "Invalid request data",
     json={**TICKET, "priority": "Urgent"})
r = step("P04", "Create support ticket", user_a, "POST", "/tickets", 201, "INFO", "Ticket created successfully", json=TICKET)
t1 = r.json()["id"]
step("P05", "Retrieve all personal tickets", user_a, "GET", "/tickets", 200, "INFO", "Tickets retrieved")
step("P06", "Retrieve individual ticket", user_a, "GET", f"/tickets/{t1}", 200, "INFO", "Ticket retrieved")
step("P07", "Update ticket using PUT", user_a, "PUT", f"/tickets/{t1}", 200, "INFO", "Ticket updated successfully",
     json={"title": "Unable to access email", "description": "The issue still occurs after restarting.",
           "category": "Technical", "priority": "High"})
step("P08", "Partially update ticket using PATCH", user_a, "PATCH", f"/tickets/{t1}", 200, "INFO",
     "Ticket updated successfully", json={"priority": "Low"})
step("N15", "Update ticket invalid category", user_a, "PUT", f"/tickets/{t1}", 422, "WARNING", "Invalid request data",
     json={**TICKET, "category": "Accounts"})
step("N12", "Retrieve non-existing ticket", user_a, "GET", "/tickets/9999", 404, "WARNING", "Ticket not found")
step("N13", "Update non-existing ticket", user_a, "PUT", "/tickets/9999", 404, "WARNING", "Ticket not found", json=TICKET)
step("N14", "Delete non-existing ticket", user_a, "DELETE", "/tickets/9999", 404, "WARNING", "Ticket not found")

# ====================================================== authorization (user B) ====
new_client().post("/register", json=USER_B)  # setup for the authorization scenarios
step("P-setup", "Login second user", user_b, "POST", "/login", 200, "INFO", "User logged in successfully",
     json={"email": USER_B["email"], "password": USER_B["password"]})
step("N08", "Access another user's ticket", user_b, "GET", f"/tickets/{t1}", 403, "WARNING", "Forbidden access")
step("N07", "Admin dashboard as normal user", user_b, "GET", "/admin/dashboard", 403, "WARNING", "Forbidden access")
step("N17", "Normal user admin ticket update", user_b, "PATCH", f"/admin/tickets/{t1}", 403, "WARNING",
     "Forbidden access", json={"status": "Closed"})

# ===================================================== delete own ticket / logout ====
t2 = user_a.post("/tickets", json={**TICKET, "title": "Ticket to delete"}).json()["id"]
step("P09", "Delete own ticket", user_a, "DELETE", f"/tickets/{t2}", 200, "INFO", "Ticket deleted")
step("P10", "Logout", user_a, "POST", "/logout", 200, "INFO", "User logged out")
step("N16", "Protected endpoint after logout", user_a, "GET", "/dashboard", 401, "WARNING", "Unauthorized access attempt")

# ===================================================================== admin ====
step("P11", "Administrator login", admin, "POST", "/login", 200, "INFO", "User logged in successfully", json=ADMIN)
step("P12", "Access admin dashboard", admin, "GET", "/admin/dashboard", 200, "INFO", "Admin activity")
step("P13", "Retrieve all registered users", admin, "GET", "/admin/users", 200, "INFO", "Admin activity")
step("P14", "Retrieve all tickets", admin, "GET", "/admin/tickets", 200, "INFO", "Admin activity")
step("P15", "Admin updates ticket status", admin, "PATCH", f"/admin/tickets/{t1}", 200, "INFO",
     "Administrator updated ticket", json={"status": "In Progress"})
step("P16", "Admin updates ticket priority", admin, "PATCH", f"/admin/tickets/{t1}", 200, "INFO",
     "Administrator updated ticket", json={"priority": "High"})
step("P17", "Admin deletes ticket", admin, "DELETE", f"/tickets/{t1}", 200, "INFO", "Admin activity")

# ============================================== exceptions (controlled failures) ====
user_dep = {get_current_user: lambda: FAKE_USER, get_db: lambda: MagicMock()}

mock = MagicMock()
mock.create_ticket.side_effect = SQLAlchemyError("simulated database failure")
with overrides({**user_dep, get_crud: lambda: mock}):
    step("E01", "Database failure during ticket creation", new_client(), "POST", "/tickets", 500, "ERROR",
         "Database operation failed during ticket creation",
         json={"title": "T", "description": "D", "category": "General", "priority": "Low"})

mock = MagicMock()
mock.get_tickets_by_user.side_effect = SQLAlchemyError("simulated database failure")
with overrides({**user_dep, get_crud: lambda: mock}):
    step("E02", "Database failure during ticket retrieval", new_client(), "GET", "/tickets", 500, "ERROR",
         "Database operation failed during ticket retrieval")

mock = MagicMock()
mock.get_ticket.return_value = FAKE_TICKET
mock.update_ticket.side_effect = RuntimeError("simulated unexpected failure")
with overrides({**user_dep, get_crud: lambda: mock}):
    step("E03", "Unexpected exception during ticket update", new_client(), "PATCH", "/tickets/1", 500, "ERROR",
         "Unexpected application exception", json={"priority": "High"})

mock = MagicMock()
mock.get_ticket.return_value = FAKE_TICKET
mock.delete_ticket.side_effect = RuntimeError("simulated unexpected failure")
with overrides({**user_dep, get_crud: lambda: mock}):
    step("E04", "Unexpected exception during ticket deletion", new_client(), "DELETE", "/tickets/1", 500, "ERROR",
         "Unexpected application exception")

mock = MagicMock()
mock.get_ticket.side_effect = ValueError("controlled mocked-dependency failure")
with overrides({**user_dep, get_crud: lambda: mock}):
    step("E05", "Mocked dependency raises exception", new_client(), "GET", "/tickets/1", 500, "ERROR",
         "Unexpected application exception")


def _broken_session():
    raise RuntimeError("simulated session failure")
    yield  # noqa


with overrides({get_current_user: lambda: FAKE_USER, get_crud: lambda: MagicMock(), get_db: _broken_session}):
    step("E06", "Database session dependency fails", new_client(), "GET", "/tickets", 500, "ERROR",
         "Unexpected application exception")

# ============================================================ reports ====
order = (sorted(r["id"] for r in results if r["id"].startswith("P") and r["id"] != "P-setup")
         + sorted(r["id"] for r in results if r["id"].startswith("N"))
         + sorted(r["id"] for r in results if r["id"].startswith("E")))
by_id = {r["id"]: r for r in results}
folder = {"P": "Positive", "N": "Negative", "E": "Exceptions"}

log_text = LOG_FILE.read_text(encoding="utf-8")
secrets_absent = all(s not in log_text for s in
                     (USER_A["password"], USER_B["password"], ADMIN["password"], "$2b$",
                      os.environ["SESSION_SECRET_KEY"]))

Path("Evidence").mkdir(exist_ok=True)

with open("Evidence/Scenario_Verification_Sheet.md", "w", encoding="utf-8") as f:
    f.write("# Scenario Verification Sheet\n\n")
    f.write("Generated automatically by `run_scenarios.py` from a real execution.\n\n")
    f.write("| Scenario ID | Scenario | Executed | Expected -> Actual HTTP "
            "| Log verified | Log level / entry |\n|---|---|---|---|---|---|\n")
    for sid in order:
        r = by_id[sid]
        log_cell = (r["log_line"] or "NOT FOUND").replace("|", "\\|")
        f.write(f"| {sid} | {r['title']} | Yes | {r['expected']} -> {r['status']} "
                f"{'OK' if r['status_ok'] else 'MISMATCH'} | "
                f"{'Yes' if r['log_ok'] else 'No'} | `{log_cell}` |\n")
    f.write(f"\nSecrets/passwords/hashes absent from log: **{'Yes' if secrets_absent else 'NO - CHECK!'}**\n")

with open("Evidence/scenario_results.md", "w", encoding="utf-8") as f:
    f.write("# Scenario execution results (request / response evidence)\n\n")
    for sid in order:
        r = by_id[sid]
        f.write(f"## {sid} - {r['title']}\n\n- Endpoint: `{r['method']} {r['url']}`\n")
        f.write(f"- Expected HTTP: {r['expected']}   Actual HTTP: {r['status']}\n")
        if r["request"] is not None:
            safe = json.dumps(r["request"], indent=2)
            f.write(f"- Request JSON:\n```json\n{safe}\n```\n")
        f.write(f"- Response body:\n```json\n{json.dumps(r['body'], indent=2, default=str)}\n```\n")
        f.write(f"- Log ({r['level']}): `{r['log_line']}`\n\n")

failed = [r["id"] for r in results if not (r["status_ok"] and (r["log_ok"] or not r["level"]))]
print(f"\nScenarios executed: {len(results)}   Problems: {len(failed)}")
for r in results:
    mark = "PASS" if r["status_ok"] and r["log_ok"] else "FAIL"
    print(f"  [{mark}] {r['id']:8} HTTP {r['status']} (expected {r['expected']})  log={'ok' if r['log_ok'] else 'MISSING'}  {r['title']}")
print(f"Secrets absent from log: {secrets_absent}")
print("Reports: Evidence/Scenario_Verification_Sheet.md, Evidence/scenario_results.md, logs/application.log")
sys.exit(1 if failed or not secrets_absent else 0)
