-- Populate a migrated SmartSchool PostgreSQL database with deterministic demo data.
--
-- This script is intentionally non-destructive and safe to rerun. It requires an
-- existing administrator so it cannot accidentally prevent the one-time bootstrap.
-- Every generated login uses the development-only password: DemoPass123!
--
-- Run through psql with an explicit opt-in:
--   psql -v ON_ERROR_STOP=1 -v allow_demo_seed=1 ... -f scripts/seed_demo.sql

\set ON_ERROR_STOP on

\if :{?allow_demo_seed}
\else
  \echo 'Refusing to insert known-password demo accounts.'
  \echo 'Pass -v allow_demo_seed=1 when targeting a disposable development database.'
  \quit
\endif

\if :allow_demo_seed
\else
  \echo 'allow_demo_seed must be a true value such as 1.'
  \quit
\endif

BEGIN;

SELECT pg_advisory_xact_lock(hashtext('smartschool-demo-seed-v1'));

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM users AS u
        JOIN roles AS r ON r.role_id = u.role_id
        WHERE r.name = 'Admin' AND u.deleted_at IS NULL
    ) THEN
        RAISE EXCEPTION
            'Create the initial administrator before loading demo data: python -m app.bootstrap_admin ...';
    END IF;
END
$$;

-- RBAC -----------------------------------------------------------------------

INSERT INTO roles (name)
VALUES ('Teacher'), ('Guardian')
ON CONFLICT (name) DO NOTHING;

INSERT INTO permissions (name)
VALUES
    ('users.read'),
    ('users.manage'),
    ('roles.manage'),
    ('teachers.read'),
    ('teachers.manage'),
    ('guardians.read'),
    ('guardians.manage'),
    ('academic_years.read'),
    ('academic_years.manage'),
    ('students.read'),
    ('students.manage'),
    ('students.verify'),
    ('enrollments.read'),
    ('enrollments.manage'),
    ('classes.read'),
    ('classes.manage'),
    ('subjects.read'),
    ('subjects.manage'),
    ('timetable.read'),
    ('timetable.manage'),
    ('attendance.read'),
    ('attendance.mark'),
    ('attendance.override'),
    ('homework.read'),
    ('homework.manage'),
    ('grades.read'),
    ('grades.manage'),
    ('student_grades.read'),
    ('student_grades.manage'),
    ('exams.read'),
    ('exams.manage'),
    ('attachments.read'),
    ('attachments.manage'),
    ('imports.students'),
    ('reports.read'),
    ('audit_logs.read'),
    ('dashboard.read')
ON CONFLICT (name) DO NOTHING;

INSERT INTO permission_matrix (role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM roles AS r
CROSS JOIN permissions AS p
WHERE r.name = 'Admin'
ON CONFLICT (role_id, permission_id) DO NOTHING;

INSERT INTO permission_matrix (role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM roles AS r
JOIN permissions AS p ON p.name = ANY (ARRAY[
    'teachers.read',
    'guardians.read',
    'academic_years.read',
    'students.read',
    'enrollments.read',
    'classes.read',
    'subjects.read',
    'timetable.read',
    'timetable.manage',
    'attendance.read',
    'attendance.mark',
    'homework.read',
    'homework.manage',
    'grades.read',
    'student_grades.read',
    'student_grades.manage',
    'exams.read',
    'attachments.read',
    'attachments.manage',
    'reports.read',
    'dashboard.read'
])
WHERE r.name = 'Teacher'
ON CONFLICT (role_id, permission_id) DO NOTHING;

INSERT INTO permission_matrix (role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM roles AS r
JOIN permissions AS p ON p.name = ANY (ARRAY[
    'academic_years.read',
    'students.read',
    'enrollments.read',
    'classes.read',
    'subjects.read',
    'timetable.read',
    'attendance.read',
    'homework.read',
    'grades.read',
    'student_grades.read',
    'exams.read',
    'attachments.read',
    'reports.read',
    'dashboard.read'
])
WHERE r.name = 'Guardian'
ON CONFLICT (role_id, permission_id) DO NOTHING;

-- Users and profiles ---------------------------------------------------------

-- Repair addresses produced by the original seed. EmailStr rejects the
-- special-use .local suffix when API responses are serialized.
UPDATE users
SET email = replace(
    email,
    '@demo.smartschool.local',
    '@demo.smartschool.example.com'
)
WHERE email LIKE '%@demo.smartschool.local';

INSERT INTO users (role_id, email, password_hash, phone_number, name)
SELECT
    r.role_id,
    format('teacher%s@demo.smartschool.example.com', lpad(n::text, 3, '0')),
    '$argon2id$v=19$m=65536,t=3,p=4$5jRGcyt6m1fZjz5CC1KRZg$qIK1j39hs4VddM9b5LOvsePvI+TcInq7KnAByPmZOjw',
    format('+963940%s', lpad(n::text, 6, '0')),
    format('Demo Teacher %s', lpad(n::text, 3, '0'))
FROM roles AS r
CROSS JOIN generate_series(1, 24) AS generated(n)
WHERE r.name = 'Teacher'
ON CONFLICT DO NOTHING;

INSERT INTO users (role_id, email, password_hash, phone_number, name)
SELECT
    r.role_id,
    format('guardian%s@demo.smartschool.example.com', lpad(n::text, 3, '0')),
    '$argon2id$v=19$m=65536,t=3,p=4$5jRGcyt6m1fZjz5CC1KRZg$qIK1j39hs4VddM9b5LOvsePvI+TcInq7KnAByPmZOjw',
    format('+963950%s', lpad(n::text, 6, '0')),
    format('Demo Guardian %s', lpad(n::text, 3, '0'))
FROM roles AS r
CROSS JOIN generate_series(1, 120) AS generated(n)
WHERE r.name = 'Guardian'
ON CONFLICT DO NOTHING;

INSERT INTO teachers (user_id)
SELECT user_id
FROM users
WHERE email LIKE 'teacher%@demo.smartschool.example.com' AND deleted_at IS NULL
ON CONFLICT (user_id) DO NOTHING;

INSERT INTO guardians (user_id)
SELECT user_id
FROM users
WHERE email LIKE 'guardian%@demo.smartschool.example.com' AND deleted_at IS NULL
ON CONFLICT (user_id) DO NOTHING;

-- Revoked, expired rows exercise session administration without creating a
-- usable refresh credential.
WITH numbered_users AS (
    SELECT
        user_id,
        row_number() OVER (ORDER BY email) AS user_number
    FROM users
    WHERE email LIKE '%@demo.smartschool.example.com' AND deleted_at IS NULL
)
INSERT INTO auth_sessions (
    session_id,
    user_id,
    refresh_token_hash,
    created_at,
    last_activity_at,
    expires_at,
    revoked_at
)
SELECT
    'demo-session-' || lpad(user_number::text, 23, '0'),
    user_id,
    md5('demo-refresh-a-' || user_number) || md5('demo-refresh-b-' || user_number),
    CURRENT_TIMESTAMP - INTERVAL '14 days',
    CURRENT_TIMESTAMP - INTERVAL '8 days',
    CURRENT_TIMESTAMP - INTERVAL '7 days',
    CURRENT_TIMESTAMP - INTERVAL '8 days'
FROM numbered_users
WHERE user_number <= 20
ON CONFLICT DO NOTHING;

-- Academic structure ---------------------------------------------------------

INSERT INTO academic_years (name, start_date, end_date)
VALUES
    ('2024/2025', DATE '2024-09-01', DATE '2025-06-30'),
    ('2025/2026', DATE '2025-09-01', DATE '2026-06-30'),
    ('2026/2027', DATE '2026-09-01', DATE '2027-06-30')
ON CONFLICT DO NOTHING;

WITH numbered_teachers AS (
    SELECT
        t.teacher_id,
        row_number() OVER (ORDER BY u.email) AS teacher_number
    FROM teachers AS t
    JOIN users AS u ON u.user_id = t.user_id
    WHERE u.email LIKE 'teacher%@demo.smartschool.example.com' AND t.deleted_at IS NULL
),
class_candidates AS (
    SELECT
        grade_level,
        section_number,
        format('Grade %s - %s', grade_level, chr(64 + section_number)) AS class_name,
        ((grade_level - 1) * 3 + section_number) AS teacher_number
    FROM generate_series(1, 6) AS grades(grade_level)
    CROSS JOIN generate_series(1, 3) AS sections(section_number)
)
INSERT INTO classes (academic_year_id, name, grade_level, supervisor_id)
SELECT ay.academic_year_id, candidate.class_name, candidate.grade_level, teacher.teacher_id
FROM class_candidates AS candidate
JOIN numbered_teachers AS teacher
    ON teacher.teacher_number = candidate.teacher_number
JOIN academic_years AS ay ON ay.name = '2026/2027'
ON CONFLICT (academic_year_id, name) WHERE deleted_at IS NULL DO NOTHING;

WITH numbered_guardians AS (
    SELECT
        g.guardian_id,
        row_number() OVER (ORDER BY u.email) AS guardian_number
    FROM guardians AS g
    JOIN users AS u ON u.user_id = g.user_id
    WHERE u.email LIKE 'guardian%@demo.smartschool.example.com' AND g.deleted_at IS NULL
),
student_candidates AS (
    SELECT
        n AS student_number,
        guardian.guardian_id,
        ((n - 1) % 6) + 1 AS grade_level,
        format('Demo Student %s', lpad(n::text, 4, '0')) AS student_name,
        CASE WHEN n % 2 = 0 THEN 'FEMALE' ELSE 'MALE' END AS gender,
        make_date(
            2020 - (((n - 1) % 6) + 1),
            1 + (n % 12),
            1 + (n % 27)
        ) AS date_of_birth
    FROM generate_series(1, 360) AS generated(n)
    JOIN numbered_guardians AS guardian
        ON guardian.guardian_number = (((n - 1) % 120) + 1)
)
INSERT INTO students (guardian_id, name, address, gender, date_of_birth, is_verified)
SELECT
    candidate.guardian_id,
    candidate.student_name,
    format('Demo address %s, Damascus', candidate.student_number),
    candidate.gender,
    candidate.date_of_birth,
    candidate.student_number % 10 <> 0
FROM student_candidates AS candidate
WHERE NOT EXISTS (
    SELECT 1
    FROM students AS existing
    WHERE existing.guardian_id = candidate.guardian_id
      AND existing.name = candidate.student_name
      AND existing.date_of_birth = candidate.date_of_birth
);

WITH demo_students AS (
    SELECT
        student_id,
        substring(name FROM '[0-9]+')::integer AS student_number
    FROM students
    WHERE name LIKE 'Demo Student %' AND deleted_at IS NULL
)
INSERT INTO enrollments (student_id, class_id)
SELECT student.student_id, class_.class_id
FROM demo_students AS student
JOIN academic_years AS ay ON ay.name = '2026/2027'
JOIN classes AS class_
    ON class_.academic_year_id = ay.academic_year_id
   AND class_.grade_level = (((student.student_number - 1) % 6) + 1)
   AND class_.name = format(
       'Grade %s - %s',
       ((student.student_number - 1) % 6) + 1,
       chr(65 + (((student.student_number - 1) / 6) % 3)::integer)
   )
   AND class_.deleted_at IS NULL
ON CONFLICT (student_id, class_id) DO NOTHING;

WITH subject_names(name, total_grade, number_of_sessions) AS (
    VALUES
        ('Arabic', 100.00::numeric, 5),
        ('Mathematics', 100.00::numeric, 5),
        ('Science', 100.00::numeric, 4),
        ('English', 100.00::numeric, 4),
        ('Social Studies', 100.00::numeric, 3)
)
INSERT INTO subjects (grade_level, name, total_grade, number_of_sessions)
SELECT grade_level, subject.name, subject.total_grade, subject.number_of_sessions
FROM generate_series(1, 6) AS grades(grade_level)
CROSS JOIN subject_names AS subject
ON CONFLICT (grade_level, name) WHERE deleted_at IS NULL DO NOTHING;

WITH numbered_teachers AS (
    SELECT
        t.teacher_id,
        row_number() OVER (ORDER BY u.email) AS teacher_number
    FROM teachers AS t
    JOIN users AS u ON u.user_id = t.user_id
    WHERE u.email LIKE 'teacher%@demo.smartschool.example.com' AND t.deleted_at IS NULL
),
class_subject_candidates AS (
    SELECT
        class_.class_id,
        subject.subject_id,
        row_number() OVER (ORDER BY class_.class_id, subject.subject_id) AS pair_number
    FROM classes AS class_
    JOIN academic_years AS ay
        ON ay.academic_year_id = class_.academic_year_id AND ay.name = '2026/2027'
    JOIN subjects AS subject
        ON subject.grade_level = class_.grade_level AND subject.deleted_at IS NULL
    WHERE class_.deleted_at IS NULL
      AND class_.name LIKE 'Grade % - _'
      AND subject.name = ANY (
          ARRAY['Arabic', 'Mathematics', 'Science', 'English', 'Social Studies']
      )
)
INSERT INTO class_subjects (class_id, subject_id, teacher_id)
SELECT candidate.class_id, candidate.subject_id, teacher.teacher_id
FROM class_subject_candidates AS candidate
JOIN numbered_teachers AS teacher
    ON teacher.teacher_number = (((candidate.pair_number - 1) % 24) + 1)
ON CONFLICT (class_id, subject_id) DO NOTHING;

-- Weekly schedule ------------------------------------------------------------

INSERT INTO days (day)
VALUES
    ('SUNDAY'),
    ('MONDAY'),
    ('TUESDAY'),
    ('WEDNESDAY'),
    ('THURSDAY'),
    ('FRIDAY'),
    ('SATURDAY')
ON CONFLICT (day) DO NOTHING;

INSERT INTO sessions (day_id, start_time, end_time)
SELECT
    day.day_id,
    TIME '08:00' + ((slot - 1) * INTERVAL '50 minutes'),
    TIME '08:45' + ((slot - 1) * INTERVAL '50 minutes')
FROM days AS day
CROSS JOIN generate_series(1, 7) AS slots(slot)
WHERE day.day IN ('SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY')
ON CONFLICT (day_id, start_time, end_time) DO NOTHING;

INSERT INTO teacher_availability (teacher_id, session_id)
SELECT teacher.teacher_id, session.session_id
FROM teachers AS teacher
JOIN users AS user_ ON user_.user_id = teacher.user_id
CROSS JOIN sessions AS session
JOIN days AS day ON day.day_id = session.day_id
WHERE user_.email LIKE 'teacher%@demo.smartschool.example.com'
  AND teacher.deleted_at IS NULL
  AND day.day IN ('SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY')
ON CONFLICT (teacher_id, session_id) DO NOTHING;

WITH numbered_class_subjects AS (
    SELECT
        class_subject.class_subject_id,
        row_number() OVER (
            ORDER BY class_subject.class_id, class_subject.subject_id
        ) AS pair_number
    FROM class_subjects AS class_subject
    JOIN classes AS class_ ON class_.class_id = class_subject.class_id
    JOIN academic_years AS ay
        ON ay.academic_year_id = class_.academic_year_id AND ay.name = '2026/2027'
    JOIN subjects AS subject ON subject.subject_id = class_subject.subject_id
    WHERE class_.deleted_at IS NULL
      AND class_.name LIKE 'Grade % - _'
      AND subject.name = ANY (
          ARRAY['Arabic', 'Mathematics', 'Science', 'English', 'Social Studies']
      )
),
numbered_sessions AS (
    SELECT
        session.session_id,
        row_number() OVER (
            ORDER BY
                CASE day.day
                    WHEN 'SUNDAY' THEN 1
                    WHEN 'MONDAY' THEN 2
                    WHEN 'TUESDAY' THEN 3
                    WHEN 'WEDNESDAY' THEN 4
                    WHEN 'THURSDAY' THEN 5
                    ELSE 6
                END,
                session.start_time
        ) AS session_number
    FROM sessions AS session
    JOIN days AS day ON day.day_id = session.day_id
    WHERE day.day IN ('SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY')
),
timetable_candidates AS (
    SELECT
        class_subject.class_subject_id,
        (((class_subject.pair_number - 1) * 2 + occurrence - 1) % 35) + 1
            AS session_number
    FROM numbered_class_subjects AS class_subject
    CROSS JOIN generate_series(1, 2) AS occurrences(occurrence)
)
INSERT INTO timetables (session_id, class_subject_id)
SELECT session.session_id, candidate.class_subject_id
FROM timetable_candidates AS candidate
JOIN numbered_sessions AS session ON session.session_number = candidate.session_number
WHERE NOT EXISTS (
    SELECT 1
    FROM timetables AS existing
    JOIN class_subjects AS existing_class_subject
        ON existing_class_subject.class_subject_id = existing.class_subject_id
    JOIN classes AS existing_class
        ON existing_class.class_id = existing_class_subject.class_id
    JOIN academic_years AS existing_year
        ON existing_year.academic_year_id = existing_class.academic_year_id
    WHERE existing_year.name = '2026/2027'
      AND existing_class.name LIKE 'Grade % - _'
)
ON CONFLICT (session_id, class_subject_id) DO NOTHING;

-- Attendance and homework ----------------------------------------------------

WITH admin_user AS (
    SELECT u.user_id
    FROM users AS u
    JOIN roles AS r ON r.role_id = u.role_id
    WHERE r.name = 'Admin' AND u.deleted_at IS NULL
    ORDER BY u.user_id
    LIMIT 1
),
demo_students AS (
    SELECT
        student_id,
        substring(name FROM '[0-9]+')::integer AS student_number
    FROM students
    WHERE name LIKE 'Demo Student %' AND deleted_at IS NULL
),
attendance_candidates AS (
    SELECT
        student.student_id,
        student.student_number,
        occurrence,
        DATE '2026-09-15'
            + ((student.student_number * 3 + occurrence * 11) % 120)::integer AS attendance_date
    FROM demo_students AS student
    CROSS JOIN generate_series(1, 3) AS occurrences(occurrence)
)
INSERT INTO attendance_exceptions (
    student_id,
    date,
    status,
    reason,
    arrival_time,
    updated_by_id
)
SELECT
    candidate.student_id,
    candidate.attendance_date,
    CASE (candidate.student_number + candidate.occurrence) % 3
        WHEN 0 THEN 'ABSENT'
        WHEN 1 THEN 'EXCUSED_ABSENCE'
        ELSE 'LATE'
    END,
    CASE WHEN (candidate.student_number + candidate.occurrence) % 3 = 1
        THEN 'Medical appointment (demo)'
        ELSE NULL
    END,
    CASE WHEN (candidate.student_number + candidate.occurrence) % 3 = 2
        THEN TIME '08:20'
        ELSE NULL
    END,
    admin.user_id
FROM attendance_candidates AS candidate
CROSS JOIN admin_user AS admin
ON CONFLICT (student_id, date) DO NOTHING;

WITH numbered_class_subjects AS (
    SELECT
        class_subject.class_subject_id,
        class_.name AS class_name,
        subject.name AS subject_name,
        row_number() OVER (
            ORDER BY class_subject.class_id, class_subject.subject_id
        ) AS pair_number
    FROM class_subjects AS class_subject
    JOIN classes AS class_ ON class_.class_id = class_subject.class_id
    JOIN academic_years AS ay
        ON ay.academic_year_id = class_.academic_year_id AND ay.name = '2026/2027'
    JOIN subjects AS subject ON subject.subject_id = class_subject.subject_id
    WHERE class_.deleted_at IS NULL
      AND class_.name LIKE 'Grade % - _'
      AND subject.deleted_at IS NULL
      AND subject.name = ANY (
          ARRAY['Arabic', 'Mathematics', 'Science', 'English', 'Social Studies']
      )
),
homework_candidates AS (
    SELECT
        class_subject_id,
        occurrence AS semester,
        CASE occurrence
            WHEN 1 THEN DATE '2026-10-01' + (pair_number % 90)::integer
            ELSE DATE '2027-02-15' + (pair_number % 90)::integer
        END AS homework_date,
        format(
            'Demo semester %s assignment for %s / %s',
            occurrence,
            class_name,
            subject_name
        ) AS details
    FROM numbered_class_subjects
    CROSS JOIN generate_series(1, 2) AS occurrences(occurrence)
)
INSERT INTO homework (class_subject_id, details, semester, date)
SELECT class_subject_id, details, semester, homework_date
FROM homework_candidates AS candidate
WHERE NOT EXISTS (
    SELECT 1
    FROM homework AS existing
    WHERE existing.class_subject_id = candidate.class_subject_id
      AND existing.details = candidate.details
      AND existing.semester = candidate.semester
      AND existing.date = candidate.homework_date
      AND existing.deleted_at IS NULL
);

INSERT INTO student_homeworks (homework_id, student_id, is_completed)
SELECT
    homework.homework_id,
    enrollment.student_id,
    (homework.homework_id + enrollment.student_id) % 3 <> 0
FROM homework
JOIN class_subjects AS class_subject
    ON class_subject.class_subject_id = homework.class_subject_id
JOIN classes AS class_ ON class_.class_id = class_subject.class_id
JOIN academic_years AS ay
    ON ay.academic_year_id = class_.academic_year_id AND ay.name = '2026/2027'
JOIN enrollments AS enrollment ON enrollment.class_id = class_.class_id
JOIN students AS student ON student.student_id = enrollment.student_id
WHERE homework.details LIKE 'Demo semester % assignment for %'
  AND homework.deleted_at IS NULL
  AND student.name LIKE 'Demo Student %'
ON CONFLICT (homework_id, student_id) DO NOTHING;

-- Grades and exams -----------------------------------------------------------

WITH grade_definitions(name, value) AS (
    VALUES
        ('Quiz', 20.00::numeric),
        ('Midterm', 30.00::numeric),
        ('Final', 50.00::numeric)
)
INSERT INTO grades (subject_id, name, value)
SELECT subject.subject_id, definition.name, definition.value
FROM subjects AS subject
CROSS JOIN grade_definitions AS definition
WHERE subject.grade_level BETWEEN 1 AND 6
  AND subject.deleted_at IS NULL
  AND subject.name = ANY (
      ARRAY['Arabic', 'Mathematics', 'Science', 'English', 'Social Studies']
  )
ON CONFLICT (subject_id, name) WHERE deleted_at IS NULL DO NOTHING;

WITH current_year AS (
    SELECT academic_year_id FROM academic_years WHERE name = '2026/2027'
),
grade_candidates AS (
    SELECT
        grade.grade_id,
        grade.value AS maximum_value,
        enrollment.student_id,
        current_year.academic_year_id,
        semester
    FROM current_year
    JOIN classes AS class_
        ON class_.academic_year_id = current_year.academic_year_id
       AND class_.deleted_at IS NULL
    JOIN enrollments AS enrollment ON enrollment.class_id = class_.class_id
    JOIN students AS student
        ON student.student_id = enrollment.student_id
       AND student.name LIKE 'Demo Student %'
       AND student.deleted_at IS NULL
    JOIN class_subjects AS class_subject ON class_subject.class_id = class_.class_id
    JOIN subjects AS subject
        ON subject.subject_id = class_subject.subject_id
       AND subject.deleted_at IS NULL
    JOIN grades AS grade
        ON grade.subject_id = subject.subject_id AND grade.deleted_at IS NULL
    CROSS JOIN generate_series(1, 2) AS semesters(semester)
)
INSERT INTO student_grades (
    grade_id,
    student_id,
    value,
    academic_year_id,
    semester
)
SELECT
    candidate.grade_id,
    candidate.student_id,
    round(
        candidate.maximum_value
            * (0.60 + ((candidate.student_id + candidate.grade_id + candidate.semester) % 36) / 100.0),
        2
    ),
    candidate.academic_year_id,
    candidate.semester
FROM grade_candidates AS candidate
ON CONFLICT (grade_id, student_id, academic_year_id, semester)
    WHERE deleted_at IS NULL DO NOTHING;

WITH current_year AS (
    SELECT academic_year_id FROM academic_years WHERE name = '2026/2027'
),
exam_candidates AS (
    SELECT
        grade.grade_id,
        semester,
        current_year.academic_year_id,
        CASE semester
            WHEN 1 THEN DATE '2026-11-01' + (grade.grade_id % 45)::integer
            ELSE DATE '2027-03-01' + (grade.grade_id % 45)::integer
        END AS exam_date
    FROM current_year
    CROSS JOIN grades AS grade
    JOIN subjects AS subject ON subject.subject_id = grade.subject_id
    CROSS JOIN generate_series(1, 2) AS semesters(semester)
    WHERE grade.deleted_at IS NULL
      AND subject.deleted_at IS NULL
      AND subject.grade_level BETWEEN 1 AND 6
      AND subject.name = ANY (
          ARRAY['Arabic', 'Mathematics', 'Science', 'English', 'Social Studies']
      )
)
INSERT INTO exams (grade_id, date, semester, academic_year_id)
SELECT grade_id, exam_date, semester, academic_year_id
FROM exam_candidates AS candidate
WHERE NOT EXISTS (
    SELECT 1
    FROM exams AS existing
    WHERE existing.grade_id = candidate.grade_id
      AND existing.date = candidate.exam_date
      AND existing.semester = candidate.semester
      AND existing.academic_year_id = candidate.academic_year_id
      AND existing.deleted_at IS NULL
);

-- Operational/demo-history tables -------------------------------------------

WITH admin_user AS (
    SELECT u.user_id
    FROM users AS u
    JOIN roles AS r ON r.role_id = u.role_id
    WHERE r.name = 'Admin' AND u.deleted_at IS NULL
    ORDER BY u.user_id
    LIMIT 1
),
numbered_students AS (
    SELECT
        student_id,
        row_number() OVER (ORDER BY student_id) AS student_number
    FROM students
    WHERE name LIKE 'Demo Student %' AND deleted_at IS NULL
)
INSERT INTO attachments (
    table_name,
    foreign_key_id,
    path,
    original_name,
    stored_name,
    mime_type,
    size,
    user_id,
    created_at
)
SELECT
    'students',
    student.student_id,
    format('demo-placeholder-student-%s.pdf', student.student_id),
    format('demo-student-%s.pdf', student.student_id),
    format('demo-placeholder-student-%s.pdf', student.student_id),
    'application/pdf',
    0,
    admin.user_id,
    CURRENT_TIMESTAMP - (student.student_number || ' hours')::interval
FROM numbered_students AS student
CROSS JOIN admin_user AS admin
WHERE student.student_number <= 40
ON CONFLICT (stored_name) DO NOTHING;

WITH admin_user AS (
    SELECT u.user_id
    FROM users AS u
    JOIN roles AS r ON r.role_id = u.role_id
    WHERE r.name = 'Admin' AND u.deleted_at IS NULL
    ORDER BY u.user_id
    LIMIT 1
),
current_year AS (
    SELECT academic_year_id FROM academic_years WHERE name = '2026/2027'
)
INSERT INTO import_jobs (
    job_id,
    academic_year_id,
    submitted_by_id,
    status,
    rows,
    summary,
    errors,
    created_at,
    completed_at
)
SELECT
    'demo-import-' || lpad(n::text, 24, '0'),
    current_year.academic_year_id,
    admin.user_id,
    'COMPLETED',
    '[]'::json,
    json_build_object(
        'total_rows', 50,
        'valid_rows', 50,
        'duplicate_rows', 0,
        'dry_run', false,
        'created_students', 50,
        'demo', true
    ),
    '[]'::json,
    CURRENT_TIMESTAMP - (n || ' days')::interval,
    CURRENT_TIMESTAMP - (n || ' days')::interval + INTERVAL '1 minute'
FROM generate_series(1, 5) AS generated(n)
CROSS JOIN admin_user AS admin
CROSS JOIN current_year
ON CONFLICT (job_id) DO NOTHING;

WITH admin_user AS (
    SELECT u.user_id
    FROM users AS u
    JOIN roles AS r ON r.role_id = u.role_id
    WHERE r.name = 'Admin' AND u.deleted_at IS NULL
    ORDER BY u.user_id
    LIMIT 1
),
demo_students AS (
    SELECT
        student_id,
        name,
        row_number() OVER (ORDER BY student_id) AS student_number
    FROM students
    WHERE name LIKE 'Demo Student %' AND deleted_at IS NULL
)
INSERT INTO audit_logs (
    user_id,
    action,
    table_name,
    foreign_key_id,
    details,
    created_at
)
SELECT
    admin.user_id,
    'DEMO_STUDENT_SEEDED',
    'students',
    student.student_id,
    json_build_object(
        'seed_key', 'demo-student-' || student.student_id,
        'student_name', student.name
    ),
    CURRENT_TIMESTAMP - (student.student_number || ' minutes')::interval
FROM demo_students AS student
CROSS JOIN admin_user AS admin
WHERE NOT EXISTS (
    SELECT 1
    FROM audit_logs AS existing
    WHERE existing.details ->> 'seed_key' = 'demo-student-' || student.student_id
);

COMMIT;

-- A compact summary is printed by psql after a successful run.
SELECT table_name, row_count
FROM (
    SELECT 'academic_years' AS table_name, count(*) AS row_count FROM academic_years
    UNION ALL SELECT 'attachments', count(*) FROM attachments
    UNION ALL SELECT 'attendance_exceptions', count(*) FROM attendance_exceptions
    UNION ALL SELECT 'audit_logs', count(*) FROM audit_logs
    UNION ALL SELECT 'auth_sessions', count(*) FROM auth_sessions
    UNION ALL SELECT 'class_subjects', count(*) FROM class_subjects
    UNION ALL SELECT 'classes', count(*) FROM classes
    UNION ALL SELECT 'days', count(*) FROM days
    UNION ALL SELECT 'enrollments', count(*) FROM enrollments
    UNION ALL SELECT 'exams', count(*) FROM exams
    UNION ALL SELECT 'grades', count(*) FROM grades
    UNION ALL SELECT 'guardians', count(*) FROM guardians
    UNION ALL SELECT 'homework', count(*) FROM homework
    UNION ALL SELECT 'import_jobs', count(*) FROM import_jobs
    UNION ALL SELECT 'permission_matrix', count(*) FROM permission_matrix
    UNION ALL SELECT 'permissions', count(*) FROM permissions
    UNION ALL SELECT 'roles', count(*) FROM roles
    UNION ALL SELECT 'sessions', count(*) FROM sessions
    UNION ALL SELECT 'student_grades', count(*) FROM student_grades
    UNION ALL SELECT 'student_homeworks', count(*) FROM student_homeworks
    UNION ALL SELECT 'students', count(*) FROM students
    UNION ALL SELECT 'subjects', count(*) FROM subjects
    UNION ALL SELECT 'teacher_availability', count(*) FROM teacher_availability
    UNION ALL SELECT 'teachers', count(*) FROM teachers
    UNION ALL SELECT 'timetables', count(*) FROM timetables
    UNION ALL SELECT 'users', count(*) FROM users
) AS counts
ORDER BY table_name;
