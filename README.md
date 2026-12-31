# TaskManagementApi

A REST API for task management with user registration, JWT authentication, and PostgreSQL data storage.

This project demonstrates the development and operation of a Python backend application using FastAPI, SQLAlchemy, Alembic, PostgreSQL, Docker Compose, and Pytest.

## Features

- User registration.
- JWT-based authentication.
- Password hashing using Argon2.
- Task creation, retrieval, updating, and deletion.
- Full (`PUT`) and partial (`PATCH`) task updates.
- User-specific task access and ownership validation.
- Request data validation.
- Application and database exception handling.
- Console and file logging.
- Database schema management with Alembic.
- Automated tests.
- Application and PostgreSQL containerization using Docker Compose.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Programming language |
| FastAPI | REST API framework |
| Pydantic 2 | Data validation and schemas |
| SQLAlchemy 2 | ORM and database access |
| PostgreSQL 18 | Relational database |
| Alembic | Database migrations |
| PyJWT | JWT token generation and validation |
| pwdlib + Argon2 | Password hashing |
| Uvicorn | ASGI server |
| Docker | Application containerization |
| Docker Compose | Multi-container environment |
| Pytest | Automated testing |

## Architecture

The application consists of two main services:

- **API** — FastAPI application.
- **Database** — PostgreSQL.

Docker Compose manages both services and provides an internal network for communication between them.

The API connects to PostgreSQL using SQLAlchemy. Database schema changes are managed through Alembic migrations.

### Project Structure

```text
TaskManagementApi/
├── migrations/
│   └── versions/          # Alembic migration scripts
├── tests/                 # Automated tests
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_database.py
│   ├── test_exceptions.py
│   ├── test_security.py
│   ├── test_tasks.py
│   └── test_users.py
├── .dockerignore
├── .env.example
├── .gitignore
├── alembic.ini
├── compose.yaml
├── Dockerfile
├── database.py            # Database connection and sessions
├── dependencies.py        # Authentication dependencies
├── exceptions.py          # Exception handlers
├── logging_config.py      # Logging configuration
├── main.py                # FastAPI application and endpoints
├── models.py              # SQLAlchemy models
├── requirements.txt
└── security.py             # Password hashing and JWT
```

## Data Models

### User

| Field | Description |
|---|---|
| `id` | Primary key |
| `email` | Unique email address |
| `hashed_password` | Hashed password |

### Task

| Field | Description |
|---|---|
| `id` | Primary key |
| `title` | Task title, up to 255 characters |
| `description` | Task description |
| `completed` | Completion status |
| `priority` | Priority from 0 to 10 |
| `user_id` | Foreign key referencing the task owner |

One user can have multiple tasks. Each task belongs to one user.

Priority is validated both at the API level and through a PostgreSQL check constraint.

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Authenticate and obtain an access token |

Registration and login accept JSON request bodies.

Example registration:

```json
{
  "email": "user@example.com",
  "password": "securepassword"
}
```

Example login:

```json
{
  "email": "user@example.com",
  "password": "securepassword"
}
```

Successful login returns:

```json
{
  "access_token": "your-jwt-token",
  "token_type": "bearer"
}
```

### Tasks

All task endpoints require authentication.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/tasks` | Get all tasks belonging to the current user |
| GET | `/tasks/{task_id}` | Get a specific task |
| POST | `/tasks` | Create a task |
| PUT | `/tasks/{task_id}` | Fully update a task |
| PATCH | `/tasks/{task_id}` | Partially update a task |
| DELETE | `/tasks/{task_id}` | Delete a task |

Example task creation:

```json
{
  "title": "Learn FastAPI",
  "description": "Build a REST API",
  "completed": false,
  "priority": 5
}
```

Task priority must be between 0 and 10.

### Root Endpoint

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Check API availability |

## Authentication and Security

The application uses JWT Bearer authentication.

- Passwords are hashed using Argon2.
- JWT tokens are signed using HS256.
- Access tokens expire after 30 minutes.
- The user ID is stored in the JWT `sub` claim.
- Protected endpoints validate the token and retrieve the corresponding user from PostgreSQL.
- Users can access only their own tasks.

Protected requests must include the following header:

```text
Authorization: Bearer <access_token>
```

The JWT signing key is configured through the `SECRET_KEY` environment variable.

## Requirements

To run the application using Docker Compose:

- Docker Engine
- Docker Compose plugin

For local development without Docker:

- Python 3.14
- PostgreSQL
- pip

## Configuration

Clone the repository:

```bash
git clone <repository-url>
cd TaskManagementApi
```

Create the environment file:

```bash
cp .env.example .env
```

Configure the variables in `.env`:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection for local application execution |
| `DATABASE_URL_DOCKER` | PostgreSQL connection from the API container |
| `TEST_DATABASE_URL` | Separate database used by tests |
| `POSTGRES_PASSWORD` | PostgreSQL container password |
| `SECRET_KEY` | JWT signing key |

Replace all placeholders with your own values.

The database connection used inside Docker Compose must use the service hostname `db`, not `localhost`.

Never commit `.env` or database backup files to Git.

## Running with Docker Compose

Docker Compose is the primary way to run the application.

Build the API image and start both services:

```bash
sudo docker compose up -d --build
```

Check container status:

```bash
sudo docker compose ps
```

Apply database migrations:

```bash
sudo docker compose exec api alembic upgrade head
```

View API logs:

```bash
sudo docker compose logs -f api
```

View database logs:

```bash
sudo docker compose logs -f db
```

Stop and remove containers and the Compose network:

```bash
sudo docker compose down
```

Named PostgreSQL volumes are preserved by default.

**Warning:** The following command also removes named volumes and deletes the database data:

```bash
sudo docker compose down -v
```

### API Documentation

After starting the application, open:

- Swagger UI: `http://localhost:8000/docs`
- OpenAPI schema: `http://localhost:8000/openapi.json`

## Running Locally

Docker Compose is the recommended execution environment. Local execution is also available for development.

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure `.env` with a local PostgreSQL connection through `DATABASE_URL`.

Apply migrations:

```bash
alembic upgrade head
```

Start the application:

```bash
uvicorn main:app --reload
```

The API will be available at:

`http://localhost:8000`

## Database Migrations

Alembic manages database schema changes.

Apply all migrations:

```bash
alembic upgrade head
```

Check the current migration revision:

```bash
alembic current
```

Generate a new migration:

```bash
alembic revision --autogenerate -m "describe the change"
```

Review generated migration scripts before applying them.

When using Docker Compose, run Alembic commands inside the API container:

```bash
sudo docker compose exec api alembic upgrade head
```

## Testing

Tests use a separate PostgreSQL database configured through `TEST_DATABASE_URL`.

The test configuration overrides the application's database dependency and uses transactions that are rolled back after each test.

Run the test suite:

```bash
python -m pytest -v
```

Tests cover authentication, users, tasks, database behavior, security, and exception handling.

## Logging

The application uses Python's built-in `logging` module.

- `DEBUG` — root logger level.
- `INFO` and above — console output.
- `ERROR` and above — written to `logs/app.log`.

Logs are stored outside the source code and are excluded from Git and Docker build context.

## Database Backup and Restore

PostgreSQL backups can be created with `pg_dump` and restored with `pg_restore`.

The project uses PostgreSQL custom-format backups (`-Fc`).

A typical backup and recovery workflow:

1. Create a database backup.
2. Store the backup file separately from the running database.
3. Restore the backup into a separate test database.
4. Verify that the restored database contains the expected schema and data.

Do not commit backup files to the repository.

## Notes

This is an educational backend project focused on practical API development, database management, authentication, automated testing, and containerization.

The project is intended for local development and learning. It is not presented as a production-hardened service.
