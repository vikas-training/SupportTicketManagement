"""Normal API tests (real app + isolated in-memory database)."""
import logging

from tests.conftest import ADMIN, TICKET, USER_A, USER_B

import cache


def create_ticket(client, **overrides):
    payload = {**TICKET, **overrides}
    r = client.post("/tickets", json=payload)
    assert r.status_code == 201, r.text
    return r.json()


# ------------------------------------------------------------ registration ----
def test_register_success(anon_client):
    r = anon_client.post("/register", json=USER_A)
    assert r.status_code == 201
    body = r.json()
    assert body["message"] == "User registered successfully"
    assert body["user"]["email"] == USER_A["email"]
    assert body["user"]["role"] == "user"
    assert body["user"]["is_active"] is True
    assert "password" not in body["user"] and "password" not in r.text.lower().replace("message", "")


def test_register_invalid_email(anon_client):
    r = anon_client.post("/register", json={**USER_A, "email": "asha.example.com"})
    assert r.status_code == 422


def test_register_duplicate_email(anon_client):
    assert anon_client.post("/register", json=USER_A).status_code == 201
    r = anon_client.post("/register", json=USER_A)
    assert r.status_code == 409
    assert r.json()["detail"] == "Email already registered"


def test_register_missing_name(anon_client):
    r = anon_client.post("/register", json={"email": "x@example.com", "password": "Support@123"})
    assert r.status_code == 422


def test_register_short_password(anon_client):
    r = anon_client.post("/register", json={**USER_A, "password": "short"})
    assert r.status_code == 422


def test_register_cannot_assign_admin_role(anon_client):
    r = anon_client.post("/register", json={**USER_A, "role": "admin"})
    assert r.status_code == 422  # extra field rejected
    # and nothing was created with elevated rights
    login = anon_client.post("/login", json={"email": USER_A["email"], "password": USER_A["password"]})
    assert login.status_code == 401


# ------------------------------------------------------------------ login ----
def test_login_success_creates_session(anon_client):
    anon_client.post("/register", json=USER_A)
    r = anon_client.post("/login", json={"email": USER_A["email"], "password": USER_A["password"]})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "user"
    assert "session" in anon_client.cookies  # session cookie established
    assert anon_client.get("/dashboard").status_code == 200


def test_login_wrong_password(anon_client):
    anon_client.post("/register", json=USER_A)
    r = anon_client.post("/login", json={"email": USER_A["email"], "password": "WrongPassword"})
    assert r.status_code == 401


def test_login_unknown_email(anon_client):
    r = anon_client.post("/login", json={"email": "unknown@example.com", "password": "Support@123"})
    assert r.status_code == 401


def test_logout_then_protected_request_fails(user_client):
    assert user_client.get("/dashboard").status_code == 200
    assert user_client.post("/logout").status_code == 200
    r = user_client.get("/dashboard")
    assert r.status_code == 401
    assert r.json()["detail"] == "Authentication required"


# -------------------------------------------------------------- dashboards ----
def test_user_dashboard_counts_only_own_tickets(user_client, other_client):
    create_ticket(user_client)
    create_ticket(user_client, title="Second")
    create_ticket(other_client, title="Not mine")
    body = user_client.get("/dashboard").json()
    assert body["user_name"] == USER_A["name"]
    assert str(body["user_id"]) in body["message"] and USER_A["name"] in body["message"]
    assert body["total_tickets"] == 2
    assert body["open_tickets"] == 2
    assert len(body["recent_tickets"]) == 2
    assert all(t["user_id"] == body["user_id"] for t in body["recent_tickets"])


def test_dashboard_requires_login(anon_client):
    assert anon_client.get("/dashboard").status_code == 401


# --------------------------------------------------------------- create ----
def test_create_ticket(user_client):
    t = create_ticket(user_client)
    assert t["status"] == "Open"
    assert t["title"] == TICKET["title"]
    assert t["user_id"] == user_client.get("/dashboard").json()["user_id"]
    assert t["created_at"] and t["updated_at"]


def test_create_ticket_ignores_user_id_in_body(user_client, other_client):
    other_id = other_client.get("/dashboard").json()["user_id"]
    r = user_client.post("/tickets", json={**TICKET, "user_id": other_id})
    assert r.status_code == 201
    assert r.json()["user_id"] != other_id


def test_create_ticket_missing_title(user_client):
    payload = {k: v for k, v in TICKET.items() if k != "title"}
    assert user_client.post("/tickets", json=payload).status_code == 422


def test_create_ticket_empty_description(user_client):
    assert user_client.post("/tickets", json={**TICKET, "description": ""}).status_code == 422
    assert user_client.post("/tickets", json={**TICKET, "description": "   "}).status_code == 422


def test_create_ticket_invalid_priority(user_client):
    assert user_client.post("/tickets", json={**TICKET, "priority": "Urgent"}).status_code == 422


def test_create_ticket_invalid_category(user_client):
    assert user_client.post("/tickets", json={**TICKET, "category": "Accounts"}).status_code == 422


def test_create_ticket_requires_login(anon_client):
    assert anon_client.post("/tickets", json=TICKET).status_code == 401


# ---------------------------------------------------------------- read ----
def test_list_returns_only_own_tickets(user_client, other_client):
    mine = create_ticket(user_client)
    create_ticket(other_client, title="Bela's ticket")
    r = user_client.get("/tickets")
    assert r.status_code == 200
    assert [t["id"] for t in r.json()] == [mine["id"]]


def test_get_single_ticket(user_client):
    t = create_ticket(user_client)
    r = user_client.get(f"/tickets/{t['id']}")
    assert r.status_code == 200
    assert r.json() == t


def test_get_nonexistent_ticket(user_client):
    r = user_client.get("/tickets/9999")
    assert r.status_code == 404
    assert r.json()["detail"] == "Ticket not found"


def test_get_invalid_ticket_id_type(user_client):
    assert user_client.get("/tickets/abc").status_code == 422


def test_cannot_access_another_users_ticket(user_client, other_client):
    t = create_ticket(user_client)
    for method, kwargs in [
        ("get", {}),
        ("put", {"json": TICKET}),
        ("patch", {"json": {"priority": "High"}}),
        ("delete", {}),
    ]:
        r = getattr(other_client, method)(f"/tickets/{t['id']}", **kwargs)
        assert r.status_code == 403, method  # consistent policy: 403
    # the ticket is unchanged
    assert user_client.get(f"/tickets/{t['id']}").json()["priority"] == "Medium"


# -------------------------------------------------------------- update ----
def test_put_updates_ticket(user_client):
    t = create_ticket(user_client)
    new = {"title": "Unable to access email", "description": "Still occurs after restart.",
           "category": "Technical", "priority": "High"}
    r = user_client.put(f"/tickets/{t['id']}", json=new)
    assert r.status_code == 200
    body = r.json()
    assert body["description"] == "Still occurs after restart."
    assert body["priority"] == "High"
    assert body["status"] == "Open"  # users cannot change status


def test_put_requires_all_fields(user_client):
    t = create_ticket(user_client)
    assert user_client.put(f"/tickets/{t['id']}", json={"priority": "High"}).status_code == 422


def test_put_invalid_category(user_client):
    t = create_ticket(user_client)
    r = user_client.put(f"/tickets/{t['id']}", json={**TICKET, "category": "Accounts"})
    assert r.status_code == 422


def test_put_nonexistent_ticket(user_client):
    assert user_client.put("/tickets/9999", json=TICKET).status_code == 404


def test_patch_changes_only_given_field(user_client):
    t = create_ticket(user_client)
    r = user_client.patch(f"/tickets/{t['id']}", json={"priority": "High"})
    assert r.status_code == 200
    body = r.json()
    assert body["priority"] == "High"
    for field in ("title", "description", "category", "status", "user_id"):
        assert body[field] == t[field], field


def test_patch_rejects_empty_body_null_and_invalid(user_client):
    t = create_ticket(user_client)
    url = f"/tickets/{t['id']}"
    assert user_client.patch(url, json={}).status_code == 422
    assert user_client.patch(url, json={"title": None}).status_code == 422
    assert user_client.patch(url, json={"priority": "Urgent"}).status_code == 422
    assert user_client.get(url).json() == t


def test_user_cannot_change_status_via_patch(user_client):
    t = create_ticket(user_client)
    # 'status' is not an editable field for users: it is ignored, so the PATCH body is empty -> 422
    r = user_client.patch(f"/tickets/{t['id']}", json={"status": "Closed"})
    assert r.status_code == 422
    assert user_client.get(f"/tickets/{t['id']}").json()["status"] == "Open"
    # even when combined with a valid field, status stays unchanged
    r = user_client.patch(f"/tickets/{t['id']}", json={"status": "Closed", "priority": "Low"})
    assert r.status_code == 200 and r.json()["status"] == "Open"


# -------------------------------------------------------------- delete ----
def test_delete_own_ticket(user_client):
    t = create_ticket(user_client)
    r = user_client.delete(f"/tickets/{t['id']}")
    assert r.status_code == 200
    assert user_client.get(f"/tickets/{t['id']}").status_code == 404


def test_delete_nonexistent_ticket(user_client):
    assert user_client.delete("/tickets/9999").status_code == 404


# ------------------------------------------------------ admin / authorization ----
def test_normal_user_cannot_use_admin_endpoints(user_client):
    assert user_client.get("/admin/dashboard").status_code == 403
    assert user_client.get("/admin/users").status_code == 403
    assert user_client.get("/admin/tickets").status_code == 403
    r = user_client.patch("/admin/tickets/1", json={"status": "Closed"})
    assert r.status_code == 403
    assert r.json()["detail"] == "You do not have permission to access this resource"


def test_admin_endpoints_require_login(anon_client):
    assert anon_client.get("/admin/dashboard").status_code == 401


def test_admin_dashboard_statistics(admin_client, user_client):
    t1 = create_ticket(user_client)
    create_ticket(user_client, title="Two")
    admin_client.patch(f"/admin/tickets/{t1['id']}", json={"status": "In Progress"})
    body = admin_client.get("/admin/dashboard").json()
    assert body == {"total_users": 2, "total_tickets": 2, "open_tickets": 1,
                    "in_progress_tickets": 1, "resolved_tickets": 0, "closed_tickets": 0}


def test_admin_lists_users_without_passwords(admin_client, user_client):
    r = admin_client.get("/admin/users")
    assert r.status_code == 200
    users = r.json()
    assert {u["email"] for u in users} == {ADMIN["email"], USER_A["email"]}
    for u in users:
        assert "password" not in u and "hash" not in str(u).lower()


def test_admin_lists_all_tickets_with_user_info(admin_client, user_client, other_client):
    create_ticket(user_client)
    create_ticket(other_client, title="B's ticket")
    r = admin_client.get("/admin/tickets")
    assert r.status_code == 200
    tickets = r.json()
    assert len(tickets) == 2
    assert {t["user"]["email"] for t in tickets} == {USER_A["email"], USER_B["email"]}
    assert all("password" not in t["user"] for t in tickets)


def test_admin_updates_status_and_priority(admin_client, user_client):
    t = create_ticket(user_client)
    r = admin_client.patch(f"/admin/tickets/{t['id']}", json={"status": "In Progress", "priority": "High"})
    assert r.status_code == 200
    assert (r.json()["status"], r.json()["priority"]) == ("In Progress", "High")
    r = admin_client.patch(f"/admin/tickets/{t['id']}", json={"status": "Resolved"})
    assert (r.json()["status"], r.json()["priority"]) == ("Resolved", "High")  # priority preserved


def test_admin_patch_validation_and_not_found(admin_client):
    assert admin_client.patch("/admin/tickets/1", json={"status": "Done"}).status_code == 422
    assert admin_client.patch("/admin/tickets/1", json={}).status_code == 422
    assert admin_client.patch("/admin/tickets/9999", json={"status": "Closed"}).status_code == 404


def test_admin_can_view_and_delete_any_ticket(admin_client, user_client):
    t = create_ticket(user_client)
    assert admin_client.get(f"/tickets/{t['id']}").status_code == 200
    assert admin_client.delete(f"/tickets/{t['id']}").status_code == 200
    assert user_client.get(f"/tickets/{t['id']}").status_code == 404


def test_admin_cannot_use_user_only_endpoints(admin_client):
    assert admin_client.get("/dashboard").status_code == 403
    assert admin_client.post("/tickets", json=TICKET).status_code == 403


def test_admin_logout_then_admin_endpoint_fails(admin_client):
    assert admin_client.get("/admin/dashboard").status_code == 200
    assert admin_client.post("/logout").status_code == 200
    assert admin_client.get("/admin/dashboard").status_code == 401


# --------------------------------------------------------------- caching ----
def test_cache_is_invalidated_after_create_update_delete(user_client):
    assert user_client.get("/tickets").json() == []          # cached empty list
    t = create_ticket(user_client)                            # invalidates
    assert len(user_client.get("/tickets").json()) == 1
    user_client.patch(f"/tickets/{t['id']}", json={"priority": "High"})   # invalidates
    assert user_client.get("/tickets").json()[0]["priority"] == "High"
    user_client.delete(f"/tickets/{t['id']}")                 # invalidates
    assert user_client.get("/tickets").json() == []


def test_cache_is_per_user(user_client, other_client):
    create_ticket(user_client)
    assert len(user_client.get("/tickets").json()) == 1   # fills A's cache
    assert other_client.get("/tickets").json() == []      # B must not see A's cache
    key_a = cache.ticket_list_key(1)
    key_b = cache.ticket_list_key(2)
    assert key_a != key_b


def test_admin_update_invalidates_owner_cache(admin_client, user_client):
    t = create_ticket(user_client)
    assert user_client.get("/tickets").json()[0]["status"] == "Open"   # cached
    admin_client.patch(f"/admin/tickets/{t['id']}", json={"status": "Resolved"})
    assert user_client.get("/tickets").json()[0]["status"] == "Resolved"


def test_cache_entry_expires(monkeypatch):
    cache.clear_cache()
    cache.set_cache("k", [1], ttl=10)
    assert cache.get_cache("k") == [1]
    real_time = cache.time.time()
    monkeypatch.setattr(cache.time, "time", lambda: real_time + 11)
    assert cache.get_cache("k") is None


# --------------------------------------------------------------- logging ----
def test_failed_login_is_logged_without_password(anon_client, caplog):
    with caplog.at_level(logging.INFO, logger="support_tickets"):
        anon_client.post("/login", json={"email": "nobody@example.com", "password": "SuperSecret99"})
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert any("Invalid login credentials" in r.getMessage() for r in warnings)
    assert "SuperSecret99" not in caplog.text


def test_validation_failure_is_logged_without_values(anon_client, caplog):
    with caplog.at_level(logging.INFO, logger="support_tickets"):
        anon_client.post("/register", json={**USER_A, "email": "bad-email", "password": "x"})
    assert any(r.levelno == logging.WARNING and "Invalid request data" in r.getMessage()
               for r in caplog.records)
    assert "Support@123" not in caplog.text


def test_success_events_are_logged_as_info(user_client, caplog):
    with caplog.at_level(logging.INFO, logger="support_tickets"):
        t = create_ticket(user_client)
        user_client.get("/tickets")
        user_client.delete(f"/tickets/{t['id']}")
    messages = [(r.levelname, r.getMessage()) for r in caplog.records]
    assert any(l == "INFO" and "Ticket created successfully" in m for l, m in messages)
    assert any(l == "INFO" and "Tickets retrieved" in m for l, m in messages)
    assert any(l == "INFO" and "Ticket deleted" in m for l, m in messages)


def test_forbidden_and_not_found_are_logged_as_warning(user_client, other_client, caplog):
    t = create_ticket(user_client)
    with caplog.at_level(logging.INFO, logger="support_tickets"):
        other_client.get(f"/tickets/{t['id']}")
        user_client.get("/tickets/9999")
        user_client.get("/admin/dashboard")
    levels_msgs = [(r.levelname, r.getMessage()) for r in caplog.records]
    assert any(l == "WARNING" and "Forbidden access" in m for l, m in levels_msgs)
    assert any(l == "WARNING" and "Ticket not found" in m for l, m in levels_msgs)
