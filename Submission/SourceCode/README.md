# Online Support Ticket Management System

FastAPI application for registering users, authenticating sessions, managing
support tickets, and providing administrator operations. This project contains
two SQLAlchemy database tables, Swagger UI, session authentication, logging,
in-memory caching, 41 mandatory scenarios, and additional Pytest and MagicMock
tests.

## Start here

Open this README if you are starting the project for the first time. No frontend
installation is required. Swagger UI is the browser interface used to call the
API.

## Requirements

- Python 3.8 or later
- pip
- A terminal
- A browser

The project has already been tested with Python 3.8.10.

## Installation

```bash
cd /home/labuser/SupportTicketManagement

python3 -m venv venv
source venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows, activate the virtual environment with:

```text
venv\Scripts\activate
```

The application uses `support_tickets.db` as the SQLite database.

## Environment configuration

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Set `.env` to a valid configuration:

```dotenv
SESSION_SECRET_KEY=replace-with-a-long-random-secret
ADMIN_NAME=System Administrator
ADMIN_EMAIL=admin@support.com
```

Generate a local secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Do not commit `.env`, database credentials, session secrets, passwords, or
password hashes.

## Database and administrator setup

Initialize the two database tables:

```bash
python init_db.py
```

Create the controlled administrator account:

```bash
python seed_admin.py
```

Enter the administrator password when prompted. The public `/register` endpoint
always creates a normal `user` account, even if a `role` field is included.

## Run the application

```bash
source venv/bin/activate
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Keep this terminal running. Open these URLs:

- API root: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json

The Swagger interface is the real API interface. It does not run MagicMock unit
tests.

## Technology

- FastAPI
- SQLite
- SQLAlchemy
- Pydantic
- Starlette `SessionMiddleware`
- Argon2 password hashing through `pwdlib`
- Python logging
- Pytest and `unittest.mock.MagicMock`
- Swagger UI at `/docs`

## Database model

The application uses exactly two tables:

- `Users`: id, name, email, password hash, role, active status, and creation time
- `SupportTickets`: id, title, description, category, priority, status, creation
  and update times, and `user_id`

One `User` can have many `SupportTickets`. `SupportTickets.user_id` is a foreign
key to `Users.id`.

## Project structure

```text
SupportTicketManagement/
|-- main.py
|-- database.py
|-- models.py
|-- schemas.py
|-- auth.py
|-- crud.py
|-- logging_config.py
|-- cache.py
|-- init_db.py
|-- seed_admin.py
|-- tests/
|-- logs/
|-- Submission/
|   |-- SourceCode/
|   |-- Swagger_Screenshots/
|   |-- Pytest_Results/
|   |-- Logs/
|   `-- Scenario_Verification_Sheet.md
|-- requirements.txt
`-- README.md
```

## Main workflows

### Normal-user workflow in Swagger

1. Expand `POST /register`.
2. Select **Try it out**.
3. Enter a name, valid email, and password with at least 8 characters.
4. Select **Execute** and confirm an HTTP `201` response.
5. Expand `POST /login`.
6. Enter the same email and password and select **Execute**.
7. Confirm a `200` response and the session cookie in the browser response.
8. Expand `GET /dashboard` and execute it.
9. Expand `POST /tickets`, enter valid ticket JSON, and execute it.
10. Use `GET /tickets`, `GET /tickets/{ticket_id}`, `PUT /tickets/{ticket_id}`,
    `PATCH /tickets/{ticket_id}`, and `DELETE /tickets/{ticket_id}`.
11. Expand `POST /logout` and execute it.
12. Repeat a protected request and confirm HTTP `401`.

Normal users cannot read or modify tickets belonging to another user.

### Administrator workflow in Swagger

1. Use `POST /login` with the seeded administrator email and password.
2. Confirm HTTP `200`.
3. Execute `GET /admin/dashboard`.
4. Execute `GET /admin/users`.
5. Execute `GET /admin/tickets`.
6. Use `PATCH /admin/tickets/{ticket_id}` with status and/or priority.
7. Use `DELETE /admin/tickets/{ticket_id}`.
8. Execute `POST /logout`.

Do not use JWT. Session authentication is implemented with Starlette
`SessionMiddleware`.

## Implemented behavior

- Separate Pydantic request and response models
- Email, password, enum, and required-field validation
- Password hashing and verification
- Authenticated session cookies
- Normal-user ownership checks
- Administrator role checks
- Complete and partial ticket updates
- Cache per user for `GET /tickets`
- Cache invalidation after create, update, and delete operations
- INFO, WARNING, and ERROR application logs
- Safe 401, 403, 404, 409, 422, and 500 responses
- Controlled exception testing with Pytest and MagicMock

## Testing

The tests use an isolated in-memory SQLite database and do not modify the real
application database.

```bash
source venv/bin/activate
pytest -q tests/test_all_41_scenarios.py -v
pytest -v
```

The first command produces the 41 mandatory scenario evidence. The second
command produces the complete suite, including normal API and MagicMock tests.

## Submission evidence

The submission contains:

- `Submission/Pytest_Results/pytest_results.txt`
- `Submission/Pytest_Results/41_scenarios_results.txt`
- `Submission/Pytest_Results/41_scenarios_execution.png`
- `Submission/Validity_Acceptance_Sheet.md`
- `Submission/Validity_Acceptance.png`
- `Submission/Scenario_Verification_Sheet.md`
- `Submission/Swagger_Screenshots/`
- `Submission/Logs/application.log`
- `Submission/SourceCode/`
- `Submission/README.md`

## Git evidence

The project is a local Git repository. The final submission commit is:

```text
25c729578ae57a0f7569d2ca5fab59a69729885c
```

No remote Git URL was configured in this environment. Create or add the
participant's GitHub/GitLab remote before submission if an online repository
URL is required.

## Swagger screenshot evidence

The required screenshot folders are:

- `Submission/Swagger_Screenshots/Positive/` contains P01-P17.
- `Submission/Swagger_Screenshots/Negative/` contains N01-N18.
- `Submission/Swagger_Screenshots/Exceptions/` contains E01-E06.

Each screenshot should contain the operation, request JSON where applicable,
executed response body, and HTTP status code. The scenario verification sheet
maps every screenshot to its corresponding log or Pytest evidence.

## Log verification

The application writes to `logs/application.log`. It contains timestamps and
log levels for:

- successful registration, login, logout, CRUD operations, and admin actions
- failed login, unauthorized access, and forbidden access
- invalid request data and missing resources
- database and unexpected exceptions

Passwords, password hashes, and session secrets are not logged.

## Troubleshooting

### Port already in use

Stop the existing server process or start the application on another port:

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8001 --reload
```

Then open `http://127.0.0.1:8001/docs`.

### Missing environment secret

Confirm `.env` exists and contains `SESSION_SECRET_KEY`.

### Login session not retained

Use the same browser page and keep using Swagger. Do not open an incognito window
unless the session is established again in that window.

### Database table or administrator missing

Run:

```bash
python init_db.py
python seed_admin.py
```