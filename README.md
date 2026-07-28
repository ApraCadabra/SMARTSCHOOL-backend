# SMARTSCHOOL Backend

FastAPI backend for the SMARTSCHOOL school management system.

## Requirements

- Python 3.11 or newer

## Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the application and development tools:

```powershell
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

The repository includes a local `.env` with development defaults. Copy
`.env.example` when configuring another environment, and always replace
`SMARTSCHOOL_SECRET_KEY` before running in production. All application
environment variables use the `SMARTSCHOOL_` prefix.

## Run

```powershell
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

- Interactive API docs: `http://127.0.0.1:8000/docs`
- Root endpoint: `GET /`
- Health endpoint: `GET /api/v1/health`

## Test and lint

```powershell
pytest
ruff check .
```

## Optional PostgreSQL support

Install the PostgreSQL driver and set an async database URL:

```powershell
python -m pip install -e ".[postgres]"
$env:SMARTSCHOOL_DATABASE_URL = "postgresql+asyncpg://user:password@localhost/smartschool"
```

Database tables are intentionally not created at application startup. Add
migrations (for example, with Alembic) when the first models are introduced.
