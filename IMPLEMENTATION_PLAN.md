# SmartSchool Backend Implementation Plan

The OpenAPI contract in `openapi.yaml` is the endpoint and schema source of truth.
The prompt's domain rules supplement it. Any conflict will be reported before the
affected implementation is changed. Each milestone ends with migrations, focused
tests, configured quality checks, a diff review, and an approval gate.

Notifications, push tokens, Firebase, mobile endpoints, and notification workers are
excluded from every milestone.

## Progress

- Milestone 1 completed and verified.
- Milestone 2 completed and verified.
- Milestone 3 completed and verified.
- Milestone 4 completed and verified.
- Milestone 5 completed and verified.
- Milestone 6 completed and verified.
- Milestone 7 completed and verified.
- Milestone 8 completed and verified.
- Milestone 9 completed and verified.
- Milestone 10 completed and verified.

## Milestone 1 — Foundation

- Verify settings and environment validation for development, test, staging, and
  production; document PostgreSQL and test database configuration.
- Configure the SQLAlchemy 2 async engine, session factory, transaction cleanup,
  declarative metadata conventions, and dependency lifecycle.
- Add Alembic configuration using the application's async database URL and model
  metadata. Establish an empty migration versions directory; domain tables begin in
  their owning milestone.
- Add centralized logging and shared contract-shaped exception handlers for
  application, HTTP, request-validation, and unexpected errors.
- Keep liveness independent of external services and add database-backed readiness.
- Verify FastAPI application/router/lifespan bootstrapping.
- Add reusable isolated async test database/session fixtures and foundation tests.
- Align clearly incorrect Pydantic request/response schemas with the supplied
  contract without implementing business modules or database-querying validators.

Exit criteria: the app imports, liveness/readiness behavior is tested, settings and
database lifecycle are tested, all contract schemas import under Pydantic v2, Alembic
can load application metadata, and configured tests/lint pass.

## Milestone 2 — Authentication and RBAC

- Model and migrate Role, Permission, PermissionMatrix, User, refresh/session state,
  AuditLog support needed for security events, and User soft deletion.
- Implement case-insensitive email uniqueness, password hashing, JWT access tokens,
  refresh rotation/revocation, logout, inactivity policy, and active-user checks.
- Implement repositories/services and thin routes for login, refresh, logout, me,
  change-password, users, roles, permissions, permission replacement, user deletion,
  and restore.
- Implement `get_current_user` and `require_permission(...)` dependencies while
  keeping row-level authorization hooks separate.
- Test token/session failure modes, password secrecy, permission resolution,
  case-insensitive email conflicts, audit events, and User restore conflicts.

## Milestone 3 — People and academic core

- Model and migrate Teacher, Guardian, Student, AcademicYear, Class, and Enrollment,
  including required soft-delete fields and database constraints.
- Implement repositories, services, and contract routes for CRUD, restore, current
  academic year, guardian-linked students, class students, student verification, and
  enrollment history/transfers.
- Enforce role/profile consistency, active-reference checks, non-overlapping academic
  years, class-name uniqueness per year, and one enrollment per student/year in a
  transaction with an appropriate PostgreSQL concurrency strategy.
- Audit people/student/enrollment/verification/deletion/restoration changes.
- Test same-year enrollment conflicts, later-year enrollment, soft-delete visibility,
  active references, restore conflicts, and guardian/teacher row scope.

## Milestone 4 — Subjects and teaching assignments

- Model and migrate Subject, ClassSubject, Day, Session, and TeacherAvailability.
- Implement CRUD/list/replace operations through repositories and services.
- Enforce Subject uniqueness by grade level, ClassSubject grade-level matching and
  uniqueness, active references, valid/non-overlapping Session times, and atomic
  TeacherAvailability replacement.
- Test grade-level mismatch, duplicate assignments, session overlap, ownership of
  availability changes, and soft-delete behavior.

## Milestone 5 — Attendance

- Model and migrate AttendanceException with one row per student/date and database
  checks where expressive.
- Implement exception CRUD, complete daily class attendance projection, atomic daily
  replacement, student history, supervisor authorization, and privileged override.
- Enforce enrollment/date scope, `LATE` arrival time, `EXCUSED_ABSENCE` reason, and
  PRESENT-as-absence-of-row semantics.
- Audit every attendance change; do not trigger notifications.
- Test all required status, supervisor, override, uniqueness, projection, and audit
  rules.

## Milestone 6 — Homework

- Model and migrate Homework and StudentHomework with Homework soft deletion.
- Implement contract CRUD/list/completion routes and select one documented,
  consistent eager-or-lazy StudentHomework strategy.
- Enforce semester, academic-year date, teacher/ClassSubject ownership, enrollment,
  and active-reference rules.
- Test teacher scope, invalid dates/semesters, unenrolled students, completion
  updates, deletion, and restoration. **Completed 2026-08-25.**

## Milestone 7 — Grading and exams

- Model and migrate Grade, StudentGrade, and Exam with soft deletion and declared
  uniqueness/check constraints.
- Implement repositories/services/routes for definitions, individual and bulk
  results, exams, deletes, and restores.
- Enforce Grade totals, StudentGrade maximums, enrollment/year/grade-level matching,
  teacher ClassSubject ownership, exam date/year, atomic bulk writes, and audit logs.
- Test all required grading authorization and state rules, including restore
  revalidation and concurrent uniqueness protection. **Completed 2026-08-25.**

## Milestone 8 — Timetable

- Model and migrate the current-only Timetable table.
- Implement manual CRUD, validation, generation preview, and atomic current-table
  replacement when generation is committed.
- Enforce availability, teacher/session conflicts, class/session conflicts, and
  required Subject session counts. Store no history snapshots.
- Test manual conflicts, unavailable teachers, generation success/conflict output,
  rollback, and replacement semantics. **Completed 2026-08-25.**

## Milestone 9 — Attachments

- Model and migrate Attachment metadata without a foreign key on
  `foreign_key_id`.
- Implement storage abstraction, upload, metadata list/read, protected streaming,
  and coordinated deletion.
- Whitelist target tables; validate active target existence and target-specific read
  or write authorization; inspect real content/type and configured size; derive all
  server-owned metadata and safe filenames.
- Test unsupported/soft-deleted targets, MIME spoofing, size limits, path safety,
  unauthorized access, protected download, deletion consistency, and audit behavior.
  **Completed 2026-08-25.**

## Milestone 10 — Import, reporting, and admin functionality

- Implement validated/committed legacy student import jobs without notification
  workers; imported students remain unverified.
- Implement Arabic/RTL PDF report cards with enrollment, completeness, Grade-total,
  semester, historical-data, and row-authorization checks.
- Implement dashboard summary queries and read-only AuditLog list/detail endpoints.
- Test dry-run/commit races and rollback, duplicate review behavior, verification
  state, report completeness and authorization, Arabic rendering, dashboard counts,
  and append-only audit API behavior. **Completed 2026-08-25.**
