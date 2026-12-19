# Online Support Ticket Management System (FastAPI)

## 1. Project description and objectives
A REST API where registered users raise and track support tickets and an administrator
manages all users/tickets. It demonstrates: SQLAlchemy modelling, Pydantic validation,
REST CRUD (POST/GET/PUT/PATCH/DELETE), session-based authentication, role-based
authorization, logging, in-memory caching, Swagger testing, Pytest and MagicMock.

## 2. Technologies
FastAPI · SQLite · SQLAlchemy · Pydantic v2 · Starlette `SessionMiddleware` (sessions, **no JWT**) ·
bcrypt password hashing · Python `logging` · dict cache with TTL · Pytest + `TestClient` · `unittest.mock.MagicMock`.

## 3. Folder structure
```
SupportTicketManagement/
|-- main.py            routes, middleware, exception handlers, lifespan
|-- database.py        engine, SessionLocal, Base, get_db
|-- models.py          User, SupportTicket (exactly two tables)
|-- schemas.py         Pydantic request/response models
|-- auth.py            hashing, session auth, role checks (401/403)
|-- crud.py            all database operations
|-- seed.py            controlled administrator set-up
|-- logging_config.py  logging -> logs/application.log
|-- cache.py           per-user in-memory cache with expiry
|-- run_scenarios.py   executes all P/N/E scenarios, builds log + traceability sheet
|-- tests/             conftest.py, test_tickets.py, test_mocking.py
|-- logs/  Evidence/  Pytest_Results/  Swagger_Screenshots/{Positive,Negative,Exceptions}
|-- setup.ps1          creates a local virtual environment and installs dependencies
|-- requirements.txt   .env.example   pytest.ini
```

## 4. Database relationship
`users (1) ──< (many) support_tickets` — `SupportTicket.user_id` is a foreign key to `User.id`.
SQLAlchemy: `User.tickets = relationship(..., back_populates="user", cascade="all, delete-orphan")`
and `SupportTicket.user = relationship("User", back_populates="tickets")`.

## 5. Installation

Windows PowerShell (recommended):
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\setup.ps1
.\.venv\Scripts\Activate.ps1
```

The setup script creates `.venv` and installs dependencies through that environment's Python,
so packages are not downloaded or installed into the system Python.

Linux/macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

To install dependencies manually in an existing `.venv` on Windows:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 6. Environment variables
| Variable | Purpose |
|---|---|
| `SESSION_SECRET_KEY` | **required** – signs session cookies (never hard-coded or logged) |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME` | used by the controlled admin set-up |
| `DATABASE_URL` | optional, default `sqlite:///./support_tickets.db` |
| `CACHE_TTL_SECONDS` | optional, default 60 |

Linux/macOS:
```bash
export SESSION_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export ADMIN_EMAIL=admin@example.com ADMIN_PASSWORD='Admin@12345' ADMIN_NAME=Administrator
```
Windows PowerShell:
```powershell
$env:SESSION_SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
$env:ADMIN_EMAIL="admin@example.com"; $env:ADMIN_PASSWORD="Admin@12345"; $env:ADMIN_NAME="Administrator"
```

## 7. Run the application
```bash
uvicorn main:app --reload
```
Swagger UI: **http://127.0.0.1:8000/docs**

## 8. Administrator account setup
The admin is never created through `/register` (which always assigns `role=user` and rejects a `role` field).
With `ADMIN_EMAIL` / `ADMIN_PASSWORD` exported, the admin is seeded automatically on application start,
or manually with `python seed.py`. Then log in via `POST /login`.

## 9. Normal user registration
`POST /register` with `{"name": "...", "email": "...", "password": "min 8 chars"}`, then `POST /login`.
Swagger/browser keeps the `session` cookie automatically.

## 10. Running tests
```bash
pytest
python run_scenarios.py
```
Tests use an in-memory database and a temporary log folder – the real DB and log are untouched.

## 11. Implemented features
* Registration (409 duplicate, 422 invalid, bcrypt hash, role always `user`), login (401, inactive → 403), logout.
* Sessions: `SessionMiddleware`; `user_id` + `role` stored; session cleared on login/logout; user re-loaded from DB on every request.
* Authorization: 401 unauthenticated, 403 wrong role. Users see only their own tickets; admin sees all.
* **Cross-user policy: HTTP 403** (ticket existence is checked first, so a missing id gives 404). Tested in `test_cannot_access_another_users_ticket`.
* Ticket CRUD with separate models: create, PUT (full), PATCH (partial, `exclude_unset`), delete; `user_id` always from session.
  Users cannot change `status`; only the admin can (`PATCH /admin/tickets/{id}`).
* Dashboards: `GET /dashboard` (user), `GET /admin/dashboard`, `GET /admin/users`, `GET /admin/tickets`.
* Role matrix: admin cannot create tickets or use the user dashboard (403).
* Logging to `logs/application.log` (timestamp | level | logger | message): INFO for successes/admin activity,
  WARNING for failed login/401/403/404/422/409, ERROR for DB failures and unexpected exceptions.
  Passwords, hashes, secrets and submitted values are never logged; clients never receive stack traces.
* Caching: `GET /tickets` cached per user (`tickets:user:<id>`), TTL 60 s, invalidated on create/PUT/PATCH/delete
  (including admin changes, which invalidate the ticket owner's entry).
* Testing: API tests, MagicMock tests, exception tests, cache tests and log tests.
  MagicMock replaces the `get_crud` dependency (plus the current user and DB session) via `app.dependency_overrides`.
