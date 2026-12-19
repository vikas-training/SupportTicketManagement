# Scenario execution results (request / response evidence)

## P01 - Register new normal user

- Endpoint: `POST /register`
- Expected HTTP: 201   Actual HTTP: 201
- Request JSON:
```json
{
  "name": "Asha Rao",
  "email": "asha@example.com",
  "password": "Support@123"
}
```
- Response body:
```json
{
  "message": "User registered successfully",
  "user": {
    "id": 2,
    "name": "Asha Rao",
    "email": "asha@example.com",
    "role": "user",
    "is_active": true
  }
}
```
- Log (INFO): `2026-12-19 20:31:24,717 | INFO | support_tickets | New user registered: user_id=2 email=asha@example.com`

## P02 - Login valid credentials

- Endpoint: `POST /login`
- Expected HTTP: 200   Actual HTTP: 200
- Request JSON:
```json
{
  "email": "asha@example.com",
  "password": "Support@123"
}
```
- Response body:
```json
{
  "message": "Login successful",
  "user": {
    "id": 2,
    "name": "Asha Rao",
    "email": "asha@example.com",
    "role": "user",
    "is_active": true
  }
}
```
- Log (INFO): `2026-12-19 20:31:25,457 | INFO | support_tickets | User logged in successfully: user_id=2 role=user`

## P03 - Access user dashboard

- Endpoint: `GET /dashboard`
- Expected HTTP: 200   Actual HTTP: 200
- Response body:
```json
{
  "message": "Welcome, Asha Rao! Your user ID is 2.",
  "user_id": 2,
  "user_name": "Asha Rao",
  "total_tickets": 0,
  "open_tickets": 0,
  "in_progress_tickets": 0,
  "resolved_tickets": 0,
  "recent_tickets": []
}
```
- Log (INFO): `2026-12-19 20:31:25,484 | INFO | support_tickets | User dashboard retrieved: user_id=2`

## P04 - Create support ticket

- Endpoint: `POST /tickets`
- Expected HTTP: 201   Actual HTTP: 201
- Request JSON:
```json
{
  "title": "Unable to access email",
  "description": "The email application displays an access error.",
  "category": "Technical",
  "priority": "Medium"
}
```
- Response body:
```json
{
  "id": 1,
  "title": "Unable to access email",
  "description": "The email application displays an access error.",
  "category": "Technical",
  "priority": "Medium",
  "status": "Open",
  "user_id": 2,
  "created_at": "2026-12-19T15:01:25.564172",
  "updated_at": "2026-12-19T15:01:25.564178"
}
```
- Log (INFO): `2026-12-19 20:31:25,568 | INFO | support_tickets | Ticket created successfully: ticket_id=1 user_id=2`

## P05 - Retrieve all personal tickets

- Endpoint: `GET /tickets`
- Expected HTTP: 200   Actual HTTP: 200
- Response body:
```json
[
  {
    "id": 1,
    "title": "Unable to access email",
    "description": "The email application displays an access error.",
    "category": "Technical",
    "priority": "Medium",
    "status": "Open",
    "user_id": 2,
    "created_at": "2026-12-19T15:01:25.564172",
    "updated_at": "2026-12-19T15:01:25.564178"
  }
]
```
- Log (INFO): `2026-12-19 20:31:25,597 | INFO | support_tickets | Tickets retrieved (database): user_id=2 count=1`

## P06 - Retrieve individual ticket

- Endpoint: `GET /tickets/1`
- Expected HTTP: 200   Actual HTTP: 200
- Response body:
```json
{
  "id": 1,
  "title": "Unable to access email",
  "description": "The email application displays an access error.",
  "category": "Technical",
  "priority": "Medium",
  "status": "Open",
  "user_id": 2,
  "created_at": "2026-12-19T15:01:25.564172",
  "updated_at": "2026-12-19T15:01:25.564178"
}
```
- Log (INFO): `2026-12-19 20:31:25,639 | INFO | support_tickets | Ticket retrieved: ticket_id=1 user_id=2`

## P07 - Update ticket using PUT

- Endpoint: `PUT /tickets/1`
- Expected HTTP: 200   Actual HTTP: 200
- Request JSON:
```json
{
  "title": "Unable to access email",
  "description": "The issue still occurs after restarting.",
  "category": "Technical",
  "priority": "High"
}
```
- Response body:
```json
{
  "id": 1,
  "title": "Unable to access email",
  "description": "The issue still occurs after restarting.",
  "category": "Technical",
  "priority": "High",
  "status": "Open",
  "user_id": 2,
  "created_at": "2026-12-19T15:01:25.564172",
  "updated_at": "2026-12-19T15:01:25.676738"
}
```
- Log (INFO): `2026-12-19 20:31:25,684 | INFO | support_tickets | Ticket updated successfully: ticket_id=1 by user_id=2 via PUT`

## P08 - Partially update ticket using PATCH

- Endpoint: `PATCH /tickets/1`
- Expected HTTP: 200   Actual HTTP: 200
- Request JSON:
```json
{
  "priority": "Low"
}
```
- Response body:
```json
{
  "id": 1,
  "title": "Unable to access email",
  "description": "The issue still occurs after restarting.",
  "category": "Technical",
  "priority": "Low",
  "status": "Open",
  "user_id": 2,
  "created_at": "2026-12-19T15:01:25.564172",
  "updated_at": "2026-12-19T15:01:25.720458"
}
```
- Log (INFO): `2026-12-19 20:31:25,723 | INFO | support_tickets | Ticket updated successfully: ticket_id=1 by user_id=2 via PATCH`

## P09 - Delete own ticket

- Endpoint: `DELETE /tickets/2`
- Expected HTTP: 200   Actual HTTP: 200
- Response body:
```json
{
  "message": "Ticket deleted successfully"
}
```
- Log (INFO): `2026-12-19 20:31:26,490 | INFO | support_tickets | Ticket deleted: ticket_id=2 by user_id=2`

## P10 - Logout

- Endpoint: `POST /logout`
- Expected HTTP: 200   Actual HTTP: 200
- Response body:
```json
{
  "message": "Logged out successfully"
}
```
- Log (INFO): `2026-12-19 20:31:26,515 | INFO | support_tickets | User logged out: user_id=2`

## P11 - Administrator login

- Endpoint: `POST /login`
- Expected HTTP: 200   Actual HTTP: 200
- Request JSON:
```json
{
  "email": "admin@example.com",
  "password": "Admin@12345"
}
```
- Response body:
```json
{
  "message": "Login successful",
  "user": {
    "id": 1,
    "name": "Administrator",
    "email": "admin@example.com",
    "role": "admin",
    "is_active": true
  }
}
```
- Log (INFO): `2026-12-19 20:31:26,824 | INFO | support_tickets | User logged in successfully: user_id=1 role=admin`

## P12 - Access admin dashboard

- Endpoint: `GET /admin/dashboard`
- Expected HTTP: 200   Actual HTTP: 200
- Response body:
```json
{
  "total_users": 3,
  "total_tickets": 1,
  "open_tickets": 1,
  "in_progress_tickets": 0,
  "resolved_tickets": 0,
  "closed_tickets": 0
}
```
- Log (INFO): `2026-12-19 20:31:26,849 | INFO | support_tickets | Admin activity: admin_id=1 viewed admin dashboard`

## P13 - Retrieve all registered users

- Endpoint: `GET /admin/users`
- Expected HTTP: 200   Actual HTTP: 200
- Response body:
```json
[
  {
    "id": 1,
    "name": "Administrator",
    "email": "admin@example.com",
    "role": "admin",
    "is_active": true
  },
  {
    "id": 2,
    "name": "Asha Rao",
    "email": "asha@example.com",
    "role": "user",
    "is_active": true
  },
  {
    "id": 3,
    "name": "Bela Shah",
    "email": "bela@example.com",
    "role": "user",
    "is_active": true
  }
]
```
- Log (INFO): `2026-12-19 20:31:26,870 | INFO | support_tickets | Admin activity: admin_id=1 retrieved all users (count=3)`

## P14 - Retrieve all tickets

- Endpoint: `GET /admin/tickets`
- Expected HTTP: 200   Actual HTTP: 200
- Response body:
```json
[
  {
    "id": 1,
    "title": "Unable to access email",
    "description": "The issue still occurs after restarting.",
    "category": "Technical",
    "priority": "Low",
    "status": "Open",
    "user_id": 2,
    "created_at": "2026-12-19T15:01:25.564172",
    "updated_at": "2026-12-19T15:01:25.720458",
    "user": {
      "id": 2,
      "name": "Asha Rao",
      "email": "asha@example.com",
      "role": "user",
      "is_active": true
    }
  }
]
```
- Log (INFO): `2026-12-19 20:31:26,897 | INFO | support_tickets | Admin activity: admin_id=1 retrieved all tickets (count=1)`

## P15 - Admin updates ticket status

- Endpoint: `PATCH /admin/tickets/1`
- Expected HTTP: 200   Actual HTTP: 200
- Request JSON:
```json
{
  "status": "In Progress"
}
```
- Response body:
```json
{
  "id": 1,
  "title": "Unable to access email",
  "description": "The issue still occurs after restarting.",
  "category": "Technical",
  "priority": "Low",
  "status": "In Progress",
  "user_id": 2,
  "created_at": "2026-12-19T15:01:25.564172",
  "updated_at": "2026-12-19T15:01:26.923868"
}
```
- Log (INFO): `2026-12-19 20:31:26,925 | INFO | support_tickets | Admin activity: Administrator updated ticket status/priority: admin_id=1 ticket_id=1 changes={'status': 'In Progress'}`

## P16 - Admin updates ticket priority

- Endpoint: `PATCH /admin/tickets/1`
- Expected HTTP: 200   Actual HTTP: 200
- Request JSON:
```json
{
  "priority": "High"
}
```
- Response body:
```json
{
  "id": 1,
  "title": "Unable to access email",
  "description": "The issue still occurs after restarting.",
  "category": "Technical",
  "priority": "High",
  "status": "In Progress",
  "user_id": 2,
  "created_at": "2026-12-19T15:01:25.564172",
  "updated_at": "2026-12-19T15:01:26.949094"
}
```
- Log (INFO): `2026-12-19 20:31:26,950 | INFO | support_tickets | Admin activity: Administrator updated ticket status/priority: admin_id=1 ticket_id=1 changes={'priority': 'High'}`

## P17 - Admin deletes ticket

- Endpoint: `DELETE /tickets/1`
- Expected HTTP: 200   Actual HTTP: 200
- Response body:
```json
{
  "message": "Ticket deleted successfully"
}
```
- Log (INFO): `2026-12-19 20:31:26,969 | INFO | support_tickets | Admin activity: admin_id=1 deleted ticket_id=1`

## N01 - Register invalid email

- Endpoint: `POST /register`
- Expected HTTP: 422   Actual HTTP: 422
- Request JSON:
```json
{
  "name": "Asha Rao",
  "email": "asha.example.com",
  "password": "Support@123"
}
```
- Response body:
```json
{
  "detail": [
    {
      "loc": [
        "body",
        "email"
      ],
      "msg": "value is not a valid email address: An email address must have an @-sign.",
      "type": "value_error"
    }
  ]
}
```
- Log (WARNING): `2026-12-19 20:31:24,801 | WARNING | support_tickets | Invalid request data: POST /register - body.email: value is not a valid email address: An email address must have an @-sign.`

## N02 - Register duplicate email

- Endpoint: `POST /register`
- Expected HTTP: 409   Actual HTTP: 409
- Request JSON:
```json
{
  "name": "Asha Rao",
  "email": "asha@example.com",
  "password": "Support@123"
}
```
- Response body:
```json
{
  "detail": "Email already registered"
}
```
- Log (WARNING): `2026-12-19 20:31:24,820 | WARNING | support_tickets | Registration failed: email already registered (asha@example.com)`

## N03 - Register missing mandatory fields

- Endpoint: `POST /register`
- Expected HTTP: 422   Actual HTTP: 422
- Request JSON:
```json
{
  "email": "asha2@example.com",
  "password": "Support@123"
}
```
- Response body:
```json
{
  "detail": [
    {
      "loc": [
        "body",
        "name"
      ],
      "msg": "Field required",
      "type": "missing"
    }
  ]
}
```
- Log (WARNING): `2026-12-19 20:31:24,840 | WARNING | support_tickets | Invalid request data: POST /register - body.name: Field required`

## N04 - Login incorrect password

- Endpoint: `POST /login`
- Expected HTTP: 401   Actual HTTP: 401
- Request JSON:
```json
{
  "email": "asha@example.com",
  "password": "WrongPassword"
}
```
- Response body:
```json
{
  "detail": "Invalid email or password"
}
```
- Log (WARNING): `2026-12-19 20:31:25,145 | WARNING | support_tickets | Invalid login credentials for email=asha@example.com`

## N05 - Login unregistered email

- Endpoint: `POST /login`
- Expected HTTP: 401   Actual HTTP: 401
- Request JSON:
```json
{
  "email": "unknown@example.com",
  "password": "Support@123"
}
```
- Response body:
```json
{
  "detail": "Invalid email or password"
}
```
- Log (WARNING): `2026-12-19 20:31:25,166 | WARNING | support_tickets | Invalid login credentials for email=unknown@example.com`

## N06 - Dashboard without login

- Endpoint: `GET /dashboard`
- Expected HTTP: 401   Actual HTTP: 401
- Response body:
```json
{
  "detail": "Authentication required"
}
```
- Log (WARNING): `2026-12-19 20:31:25,182 | WARNING | support_tickets.auth | Unauthorized access attempt: no active session (GET /dashboard)`

## N07 - Admin dashboard as normal user

- Endpoint: `GET /admin/dashboard`
- Expected HTTP: 403   Actual HTTP: 403
- Response body:
```json
{
  "detail": "You do not have permission to access this resource"
}
```
- Log (WARNING): `2026-12-19 20:31:26,426 | WARNING | support_tickets.auth | Forbidden access: normal user attempted administrator operation (user_id=3, GET /admin/dashboard)`

## N08 - Access another user's ticket

- Endpoint: `GET /tickets/1`
- Expected HTTP: 403   Actual HTTP: 403
- Response body:
```json
{
  "detail": "You do not have permission to access this resource"
}
```
- Log (WARNING): `2026-12-19 20:31:26,407 | WARNING | support_tickets | Forbidden access: user_id=3 attempted to access ticket_id=1 owned by another user`

## N09 - Create ticket missing title

- Endpoint: `POST /tickets`
- Expected HTTP: 422   Actual HTTP: 422
- Request JSON:
```json
{
  "description": "The email application displays an access error.",
  "category": "Technical",
  "priority": "Medium"
}
```
- Response body:
```json
{
  "detail": [
    {
      "loc": [
        "body",
        "title"
      ],
      "msg": "Field required",
      "type": "missing"
    }
  ]
}
```
- Log (WARNING): `2026-12-19 20:31:25,506 | WARNING | support_tickets | Invalid request data: POST /tickets - body.title: Field required`

## N10 - Create ticket empty description

- Endpoint: `POST /tickets`
- Expected HTTP: 422   Actual HTTP: 422
- Request JSON:
```json
{
  "title": "Unable to access email",
  "description": "",
  "category": "Technical",
  "priority": "Medium"
}
```
- Response body:
```json
{
  "detail": [
    {
      "loc": [
        "body",
        "description"
      ],
      "msg": "String should have at least 1 character",
      "type": "string_too_short"
    }
  ]
}
```
- Log (WARNING): `2026-12-19 20:31:25,524 | WARNING | support_tickets | Invalid request data: POST /tickets - body.description: String should have at least 1 character`

## N11 - Create ticket invalid priority

- Endpoint: `POST /tickets`
- Expected HTTP: 422   Actual HTTP: 422
- Request JSON:
```json
{
  "title": "Unable to access email",
  "description": "The email application displays an access error.",
  "category": "Technical",
  "priority": "Urgent"
}
```
- Response body:
```json
{
  "detail": [
    {
      "loc": [
        "body",
        "priority"
      ],
      "msg": "Input should be 'Low', 'Medium' or 'High'",
      "type": "literal_error"
    }
  ]
}
```
- Log (WARNING): `2026-12-19 20:31:25,541 | WARNING | support_tickets | Invalid request data: POST /tickets - body.priority: Input should be 'Low', 'Medium' or 'High'`

## N12 - Retrieve non-existing ticket

- Endpoint: `GET /tickets/9999`
- Expected HTTP: 404   Actual HTTP: 404
- Response body:
```json
{
  "detail": "Ticket not found"
}
```
- Log (WARNING): `2026-12-19 20:31:25,769 | WARNING | support_tickets | Resource not found: GET /tickets/9999 - Ticket not found`

## N13 - Update non-existing ticket

- Endpoint: `PUT /tickets/9999`
- Expected HTTP: 404   Actual HTTP: 404
- Request JSON:
```json
{
  "title": "Unable to access email",
  "description": "The email application displays an access error.",
  "category": "Technical",
  "priority": "Medium"
}
```
- Response body:
```json
{
  "detail": "Ticket not found"
}
```
- Log (WARNING): `2026-12-19 20:31:25,790 | WARNING | support_tickets | Resource not found: PUT /tickets/9999 - Ticket not found`

## N14 - Delete non-existing ticket

- Endpoint: `DELETE /tickets/9999`
- Expected HTTP: 404   Actual HTTP: 404
- Response body:
```json
{
  "detail": "Ticket not found"
}
```
- Log (WARNING): `2026-12-19 20:31:25,810 | WARNING | support_tickets | Resource not found: DELETE /tickets/9999 - Ticket not found`

## N15 - Update ticket invalid category

- Endpoint: `PUT /tickets/1`
- Expected HTTP: 422   Actual HTTP: 422
- Request JSON:
```json
{
  "title": "Unable to access email",
  "description": "The email application displays an access error.",
  "category": "Accounts",
  "priority": "Medium"
}
```
- Response body:
```json
{
  "detail": [
    {
      "loc": [
        "body",
        "category"
      ],
      "msg": "Input should be 'Technical', 'Billing' or 'General'",
      "type": "literal_error"
    }
  ]
}
```
- Log (WARNING): `2026-12-19 20:31:25,748 | WARNING | support_tickets | Invalid request data: PUT /tickets/1 - body.category: Input should be 'Technical', 'Billing' or 'General'`

## N16 - Protected endpoint after logout

- Endpoint: `GET /dashboard`
- Expected HTTP: 401   Actual HTTP: 401
- Response body:
```json
{
  "detail": "Authentication required"
}
```
- Log (WARNING): `2026-12-19 20:31:26,532 | WARNING | support_tickets.auth | Unauthorized access attempt: no active session (GET /dashboard)`

## N17 - Normal user admin ticket update

- Endpoint: `PATCH /admin/tickets/1`
- Expected HTTP: 403   Actual HTTP: 403
- Request JSON:
```json
{
  "status": "Closed"
}
```
- Response body:
```json
{
  "detail": "You do not have permission to access this resource"
}
```
- Log (WARNING): `2026-12-19 20:31:26,443 | WARNING | support_tickets.auth | Forbidden access: normal user attempted administrator operation (user_id=3, PATCH /admin/tickets/1)`

## N18 - Public registration tries admin role

- Endpoint: `POST /register`
- Expected HTTP: 422   Actual HTTP: 422
- Request JSON:
```json
{
  "name": "Evil",
  "email": "evil@example.com",
  "password": "Support@123",
  "role": "admin"
}
```
- Response body:
```json
{
  "detail": [
    {
      "loc": [
        "body",
        "role"
      ],
      "msg": "Extra inputs are not permitted",
      "type": "extra_forbidden"
    }
  ]
}
```
- Log (WARNING): `2026-12-19 20:31:24,864 | WARNING | support_tickets | Invalid request data: POST /register - body.role: Extra inputs are not permitted`

## E01 - Database failure during ticket creation

- Endpoint: `POST /tickets`
- Expected HTTP: 500   Actual HTTP: 500
- Request JSON:
```json
{
  "title": "T",
  "description": "D",
  "category": "General",
  "priority": "Low"
}
```
- Response body:
```json
{
  "detail": "Database operation failed"
}
```
- Log (ERROR): `2026-12-19 20:31:26,992 | ERROR | support_tickets | Database operation failed during ticket creation: SQLAlchemyError`

## E02 - Database failure during ticket retrieval

- Endpoint: `GET /tickets`
- Expected HTTP: 500   Actual HTTP: 500
- Response body:
```json
{
  "detail": "Database operation failed"
}
```
- Log (ERROR): `2026-12-19 20:31:27,013 | ERROR | support_tickets | Database operation failed during ticket retrieval: SQLAlchemyError`

## E03 - Unexpected exception during ticket update

- Endpoint: `PATCH /tickets/1`
- Expected HTTP: 500   Actual HTTP: 500
- Request JSON:
```json
{
  "priority": "High"
}
```
- Response body:
```json
{
  "detail": "An unexpected error occurred"
}
```
- Log (ERROR): `2026-12-19 20:31:27,032 | ERROR | support_tickets | Unexpected application exception during PATCH /tickets/1: RuntimeError`

## E04 - Unexpected exception during ticket deletion

- Endpoint: `DELETE /tickets/1`
- Expected HTTP: 500   Actual HTTP: 500
- Response body:
```json
{
  "detail": "An unexpected error occurred"
}
```
- Log (ERROR): `2026-12-19 20:31:27,067 | ERROR | support_tickets | Unexpected application exception during DELETE /tickets/1: RuntimeError`

## E05 - Mocked dependency raises exception

- Endpoint: `GET /tickets/1`
- Expected HTTP: 500   Actual HTTP: 500
- Response body:
```json
{
  "detail": "An unexpected error occurred"
}
```
- Log (ERROR): `2026-12-19 20:31:27,101 | ERROR | support_tickets | Unexpected application exception during GET /tickets/1: ValueError`

## E06 - Database session dependency fails

- Endpoint: `GET /tickets`
- Expected HTTP: 500   Actual HTTP: 500
- Response body:
```json
{
  "detail": "An unexpected error occurred"
}
```
- Log (ERROR): `2026-12-19 20:31:27,128 | ERROR | support_tickets | Unexpected application exception during GET /tickets: RuntimeError`

