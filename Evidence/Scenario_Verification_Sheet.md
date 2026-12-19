# Scenario Verification Sheet

Generated automatically by `run_scenarios.py` from a real execution.

| Scenario ID | Scenario | Executed | Expected -> Actual HTTP | Log verified | Log level / entry |
|---|---|---|---|---|---|
| P01 | Register new normal user | Yes | 201 -> 201 OK | Yes | `2026-12-19 20:31:24,717 \| INFO \| support_tickets \| New user registered: user_id=2 email=asha@example.com` |
| P02 | Login valid credentials | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:25,457 \| INFO \| support_tickets \| User logged in successfully: user_id=2 role=user` |
| P03 | Access user dashboard | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:25,484 \| INFO \| support_tickets \| User dashboard retrieved: user_id=2` |
| P04 | Create support ticket | Yes | 201 -> 201 OK | Yes | `2026-12-19 20:31:25,568 \| INFO \| support_tickets \| Ticket created successfully: ticket_id=1 user_id=2` |
| P05 | Retrieve all personal tickets | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:25,597 \| INFO \| support_tickets \| Tickets retrieved (database): user_id=2 count=1` |
| P06 | Retrieve individual ticket | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:25,639 \| INFO \| support_tickets \| Ticket retrieved: ticket_id=1 user_id=2` |
| P07 | Update ticket using PUT | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:25,684 \| INFO \| support_tickets \| Ticket updated successfully: ticket_id=1 by user_id=2 via PUT` |
| P08 | Partially update ticket using PATCH | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:25,723 \| INFO \| support_tickets \| Ticket updated successfully: ticket_id=1 by user_id=2 via PATCH` |
| P09 | Delete own ticket | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:26,490 \| INFO \| support_tickets \| Ticket deleted: ticket_id=2 by user_id=2` |
| P10 | Logout | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:26,515 \| INFO \| support_tickets \| User logged out: user_id=2` |
| P11 | Administrator login | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:26,824 \| INFO \| support_tickets \| User logged in successfully: user_id=1 role=admin` |
| P12 | Access admin dashboard | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:26,849 \| INFO \| support_tickets \| Admin activity: admin_id=1 viewed admin dashboard` |
| P13 | Retrieve all registered users | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:26,870 \| INFO \| support_tickets \| Admin activity: admin_id=1 retrieved all users (count=3)` |
| P14 | Retrieve all tickets | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:26,897 \| INFO \| support_tickets \| Admin activity: admin_id=1 retrieved all tickets (count=1)` |
| P15 | Admin updates ticket status | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:26,925 \| INFO \| support_tickets \| Admin activity: Administrator updated ticket status/priority: admin_id=1 ticket_id=1 changes={'status': 'In Progress'}` |
| P16 | Admin updates ticket priority | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:26,950 \| INFO \| support_tickets \| Admin activity: Administrator updated ticket status/priority: admin_id=1 ticket_id=1 changes={'priority': 'High'}` |
| P17 | Admin deletes ticket | Yes | 200 -> 200 OK | Yes | `2026-12-19 20:31:26,969 \| INFO \| support_tickets \| Admin activity: admin_id=1 deleted ticket_id=1` |
| N01 | Register invalid email | Yes | 422 -> 422 OK | Yes | `2026-12-19 20:31:24,801 \| WARNING \| support_tickets \| Invalid request data: POST /register - body.email: value is not a valid email address: An email address must have an @-sign.` |
| N02 | Register duplicate email | Yes | 409 -> 409 OK | Yes | `2026-12-19 20:31:24,820 \| WARNING \| support_tickets \| Registration failed: email already registered (asha@example.com)` |
| N03 | Register missing mandatory fields | Yes | 422 -> 422 OK | Yes | `2026-12-19 20:31:24,840 \| WARNING \| support_tickets \| Invalid request data: POST /register - body.name: Field required` |
| N04 | Login incorrect password | Yes | 401 -> 401 OK | Yes | `2026-12-19 20:31:25,145 \| WARNING \| support_tickets \| Invalid login credentials for email=asha@example.com` |
| N05 | Login unregistered email | Yes | 401 -> 401 OK | Yes | `2026-12-19 20:31:25,166 \| WARNING \| support_tickets \| Invalid login credentials for email=unknown@example.com` |
| N06 | Dashboard without login | Yes | 401 -> 401 OK | Yes | `2026-12-19 20:31:25,182 \| WARNING \| support_tickets.auth \| Unauthorized access attempt: no active session (GET /dashboard)` |
| N07 | Admin dashboard as normal user | Yes | 403 -> 403 OK | Yes | `2026-12-19 20:31:26,426 \| WARNING \| support_tickets.auth \| Forbidden access: normal user attempted administrator operation (user_id=3, GET /admin/dashboard)` |
| N08 | Access another user's ticket | Yes | 403 -> 403 OK | Yes | `2026-12-19 20:31:26,407 \| WARNING \| support_tickets \| Forbidden access: user_id=3 attempted to access ticket_id=1 owned by another user` |
| N09 | Create ticket missing title | Yes | 422 -> 422 OK | Yes | `2026-12-19 20:31:25,506 \| WARNING \| support_tickets \| Invalid request data: POST /tickets - body.title: Field required` |
| N10 | Create ticket empty description | Yes | 422 -> 422 OK | Yes | `2026-12-19 20:31:25,524 \| WARNING \| support_tickets \| Invalid request data: POST /tickets - body.description: String should have at least 1 character` |
| N11 | Create ticket invalid priority | Yes | 422 -> 422 OK | Yes | `2026-12-19 20:31:25,541 \| WARNING \| support_tickets \| Invalid request data: POST /tickets - body.priority: Input should be 'Low', 'Medium' or 'High'` |
| N12 | Retrieve non-existing ticket | Yes | 404 -> 404 OK | Yes | `2026-12-19 20:31:25,769 \| WARNING \| support_tickets \| Resource not found: GET /tickets/9999 - Ticket not found` |
| N13 | Update non-existing ticket | Yes | 404 -> 404 OK | Yes | `2026-12-19 20:31:25,790 \| WARNING \| support_tickets \| Resource not found: PUT /tickets/9999 - Ticket not found` |
| N14 | Delete non-existing ticket | Yes | 404 -> 404 OK | Yes | `2026-12-19 20:31:25,810 \| WARNING \| support_tickets \| Resource not found: DELETE /tickets/9999 - Ticket not found` |
| N15 | Update ticket invalid category | Yes | 422 -> 422 OK | Yes | `2026-12-19 20:31:25,748 \| WARNING \| support_tickets \| Invalid request data: PUT /tickets/1 - body.category: Input should be 'Technical', 'Billing' or 'General'` |
| N16 | Protected endpoint after logout | Yes | 401 -> 401 OK | Yes | `2026-12-19 20:31:26,532 \| WARNING \| support_tickets.auth \| Unauthorized access attempt: no active session (GET /dashboard)` |
| N17 | Normal user admin ticket update | Yes | 403 -> 403 OK | Yes | `2026-12-19 20:31:26,443 \| WARNING \| support_tickets.auth \| Forbidden access: normal user attempted administrator operation (user_id=3, PATCH /admin/tickets/1)` |
| N18 | Public registration tries admin role | Yes | 422 -> 422 OK | Yes | `2026-12-19 20:31:24,864 \| WARNING \| support_tickets \| Invalid request data: POST /register - body.role: Extra inputs are not permitted` |
| E01 | Database failure during ticket creation | Yes | 500 -> 500 OK | Yes | `2026-12-19 20:31:26,992 \| ERROR \| support_tickets \| Database operation failed during ticket creation: SQLAlchemyError` |
| E02 | Database failure during ticket retrieval | Yes | 500 -> 500 OK | Yes | `2026-12-19 20:31:27,013 \| ERROR \| support_tickets \| Database operation failed during ticket retrieval: SQLAlchemyError` |
| E03 | Unexpected exception during ticket update | Yes | 500 -> 500 OK | Yes | `2026-12-19 20:31:27,032 \| ERROR \| support_tickets \| Unexpected application exception during PATCH /tickets/1: RuntimeError` |
| E04 | Unexpected exception during ticket deletion | Yes | 500 -> 500 OK | Yes | `2026-12-19 20:31:27,067 \| ERROR \| support_tickets \| Unexpected application exception during DELETE /tickets/1: RuntimeError` |
| E05 | Mocked dependency raises exception | Yes | 500 -> 500 OK | Yes | `2026-12-19 20:31:27,101 \| ERROR \| support_tickets \| Unexpected application exception during GET /tickets/1: ValueError` |
| E06 | Database session dependency fails | Yes | 500 -> 500 OK | Yes | `2026-12-19 20:31:27,128 \| ERROR \| support_tickets \| Unexpected application exception during GET /tickets: RuntimeError` |

Secrets/passwords/hashes absent from log: **Yes**
