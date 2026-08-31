# SMARTSCHOOL

School management system for Rushd Educational Institute — a FastAPI backend
(`app/`) and a React web portal (`frontend/`) in one repo.

## Quick start (Docker, recommended)

Requires Docker and Docker Compose. From the repo root:

```bash
cp .env.docker.example .env
docker compose up -d
```

That builds and starts Postgres, the backend, and the frontend together.
Apply database migrations and create the first administrator (one-time, until
any user exists):

```bash
docker compose exec backend alembic upgrade head
docker compose exec -it backend python -m app.bootstrap_admin --email admin@example.com --name "School Admin"
```

- Web portal: `http://localhost:3000` (or `$FRONTEND_PORT`)
- API + docs: `http://localhost:8000` / `http://localhost:8000/docs` (or `$BACKEND_PORT`)

Change `SMARTSCHOOL_SECRET_KEY` and the Postgres credentials in `.env` before
using this anywhere beyond a local demo. See `frontend/README.md` for
frontend-only local development (`npm run dev`) against this backend.

### Demo data (development only)

After creating the initial administrator, populate every database table with a
large, linked demo dataset:

```bash
docker compose exec -T db sh -c \
  'psql -v ON_ERROR_STOP=1 -v allow_demo_seed=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < scripts/seed_demo.sql
```

The script is non-destructive and safe to rerun. It creates 24 teachers, 120
guardians, 360 students, 18 classes, subjects, schedules, attendance, homework,
grades, exams, and operational history. All generated teacher and guardian
accounts use `DemoPass123!`; for example,
`teacher001@demo.smartschool.example.com`.
Never run this known-password seed against a staging or production database.

Attachment rows created by the SQL script are metadata placeholders because
attachment bytes live in the private storage volume rather than PostgreSQL.

## Manual backend setup (without Docker)

### Requirements

- Python 3.11 or newer

### Setup

Create and activate a virtual environment (Linux/macOS example):

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the application and development tools:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Copy `.env.example` to an untracked `.env`, create the PostgreSQL database, and
replace the example database password. Always replace `SMARTSCHOOL_SECRET_KEY`
outside local development. All application environment variables use the
`SMARTSCHOOL_` prefix. Tests override the database URL with isolated SQLite.

Attachments are stored in the private directory configured by
`SMARTSCHOOL_ATTACHMENT_STORAGE_DIR`; do not configure a public static-files root.
The process must be able to write that directory. The default maximum upload size is
10 MiB (`SMARTSCHOOL_ATTACHMENT_MAX_SIZE_BYTES`).

### Run

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

- Interactive API docs: `http://127.0.0.1:8000/docs`
- Root endpoint: `GET /`
- Health endpoint: `GET /api/v1/health`

### Test and lint

```bash
pytest
ruff check .
```

### Database migrations

The application uses PostgreSQL through `asyncpg`. Apply migrations before serving
an environment:

```bash
alembic upgrade head
```

Database tables are intentionally not created at application startup. Domain-table
migrations are added with the milestone that introduces each model.

After applying migrations to a new database, create the first administrator with an
interactive password prompt:

```bash
python -m app.bootstrap_admin --email admin@example.com --name "School Admin"
```

The command is disabled permanently after any User row exists. Subsequent users,
roles, and permissions must be managed through authenticated API endpoints.

### Authentication sessions

Access tokens are JWTs tied to server-side sessions. Refresh credentials are opaque,
rotated on every use, and stored only as SHA-256 hashes. The default absolute refresh
session lifetime is seven days, and both refresh and authenticated API activity are
subject to the configured 30-minute inactivity limit. Changing a password, logging
out, or soft-deleting a User revokes the relevant server-side sessions.

Login throttling is process-local for the current LAN/single-process deployment. A
shared rate-limit backend is required before running multiple API worker processes.

### Legacy imports and report cards

Student imports accept UTF-8 CSV files with the required headers
`guardian_id,name,gender,date_of_birth` and optional `address,class_id`. A dry run
creates a validated job; commit it through the import job endpoint after resolving
any duplicate-review findings. Imported students are intentionally unverified.

Report cards use Arabic/RTL and Latin text. Set `SMARTSCHOOL_REPORT_FONT_PATH` and
`SMARTSCHOOL_REPORT_LATIN_FONT_PATH` to installed Arabic-capable and Latin-capable
TrueType fonts respectively; the Docker image supplies matching Noto Sans fonts.
