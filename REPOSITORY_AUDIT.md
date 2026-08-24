# SmartSchool Repository Audit

## Scope

This audit covers `pyproject.toml`, `README.md`, `.env.example`, the complete `app/`
and `tests/` trees, and the supplied OpenAPI 3.0.3 contract in `openapi.yaml` (API
version 3.2.0, 78 paths, and 110 component schemas). Generated packaging output in
`build/` and `smartschool_backend.egg-info/` was inspected but is not application
source and should not be edited by hand.

## What already exists and is sound

- The requested package boundaries (`api`, `core`, `db`, `dependencies`, `models`,
  `repositories`, `schemas`, and `services`) already exist.
- The FastAPI application-factory pattern, versioned router, async lifespan, and
  liveness route form a useful foundation.
- SQLAlchemy 2 async engine/session primitives and a declarative base are present.
- Settings use `pydantic-settings`, a `SMARTSCHOOL_` prefix, `.env` support, cached
  loading, and a production guard against the checked-in development secret.
- Password hashing uses Argon2 through `pwdlib`; JWT encoding/decoding uses an
  explicit configured algorithm and UTC timestamps.
- The existing smoke and security tests are small but target useful foundational
  behavior.
- Several simple schema constraints already match the contract, including positive
  identifiers, pagination lower bounds, and core Role/Permission fields.

## Incomplete foundation

- There is no Alembic dependency or migration environment.
- There is no shared application exception hierarchy or contract-shaped exception
  handling for HTTP, request-validation, and unexpected errors.
- Logging is not configured centrally.
- There is no readiness check that verifies the database connection.
- There is no reusable test database/session setup.
- PostgreSQL is treated as an optional extra and `.env.example` defaults to SQLite,
  although PostgreSQL is the declared project database.
- The installed local environment does not currently contain the declared dev
  dependencies (`httpx2`, `ruff`) and therefore cannot collect the HTTP tests.

## Missing application implementation

- `app/models/`, `app/repositories/`, and `app/services/` contain only package
  markers. No domain models, persistence operations, business services, or
  migrations exist.
- The only HTTP endpoint is `/health`; none of the contract's authentication, RBAC,
  academic, attendance, homework, grading, timetable, attachment, import, report,
  audit, dashboard, restore, or readiness operations are implemented.
- The authentication dependency returns only a JWT subject. It does not load an
  active User, check session state, resolve permissions, or support row-level rules.

## Schema inconsistencies

The current schema branch substantially predates the supplied contract. Important
examples include:

- `HealthResponse` uses invalid Pydantic field declarations and does not match the
  liveness response.
- Student incorrectly stores `class_id` and separate first/last names, and omits
  `gender`, `date_of_birth`, `is_verified`, and soft-delete metadata.
- Class uses `year` instead of `academic_year_id` and `grade_level`.
- Subject uses `year`; Grade points to `class_subject_id` instead of `subject_id`;
  StudentGrade omits its own ID, academic year, semester, and soft-delete metadata.
- Attendance is represented as an obsolete `Absence` resource with an `excuse`
  field instead of the exception-only attendance model and status rules.
- Homework incorrectly stores `session_id` and omits semester and soft-delete
  metadata.
- Exam omits semester, academic year, and soft-delete metadata.
- Attachment field names and server-derived metadata do not match the contract.
- Authentication/me/error/dashboard/job schemas have incompatible fields or names.
- Update schemas frequently make contract-required fields optional, or fail to
  enforce the contract's `minProperties: 1` behavior.
- Several files use invalid `Field(min_number=..., max_number=...)` arguments.
- `page.py` imports SQLAlchemy's `Session` as a response item, imports notification
  schemas that are explicitly out of scope, and exposes page envelope names that do
  not match the contract.
- `notification.py` implements notification/push request schemas despite
  notifications being explicitly excluded from the current system.
- AcademicYear, Enrollment, AuditLog, attendance response, timetable-generation,
  and several other contract schemas are absent.

Contract-aligned request-local schema corrections are safe to make independently of
later database/business implementation. Cross-table rules must remain in services.

## Contract/repository issues requiring care

- The supplied filename typo and local server port were confirmed after Milestone 1:
  the contract is now named `openapi.yaml` and advertises the backend on port 8000.
- `/health` and `/health/readiness` already contain `security: []` in the supplied
  contract, so the public health implementation is contract-compliant. The earlier
  audit concern about inherited bearer security was incorrect and is resolved here.
- The contract requires refresh/session invalidation and a 30-minute inactivity
  policy but does not define the persistence model for refresh sessions. A secure
  server-side session/refresh-token design must be selected in Milestone 2.
- Homework creation permits eager or lazy StudentHomework creation but requires one
  consistent strategy. This should be selected in Milestone 6.
- Attendance-history responses require avoiding invented PRESENT dates outside an
  enrollment period, while Enrollment has no start/end timestamps. The intended
  school-day/enrollment-period interpretation should be confirmed before Milestone 5.

## Baseline command results

- `pytest`: collection failed because the environment lacks `httpx2`, which the
  installed Starlette TestClient requires.
- `ruff check .`: could not run because Ruff is not installed in the local virtual
  environment.
- The OpenAPI YAML parses successfully with PyYAML.
