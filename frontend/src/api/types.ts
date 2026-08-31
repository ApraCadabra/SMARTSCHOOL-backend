// Types mirror the SmartSchool backend's OpenAPI contract (openapi.yaml).

export interface PaginationMeta {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface Paged<T> {
  meta: PaginationMeta
  items: T[]
}

export type NotificationType =
  | 'HOMEWORK_CREATED'
  | 'HOMEWORK_UPDATED'
  | 'STUDENT_GRADE_CREATED'
  | 'STUDENT_GRADE_UPDATED'
  | 'EXAM_CREATED'
  | 'EXAM_UPDATED'
  | 'TIMETABLE_CHANGED'

export interface Notification {
  notification_id: number
  recipient_user_id: number
  type: NotificationType
  payload: Record<string, unknown>
  resource_type: string | null
  resource_id: number | null
  destination: string | null
  read_at: string | null
  created_at: string
}

export interface ApiError {
  statusCode: number
  message: string
  error?: string | null
  code?: string | null
  violations?: { field: string; message: string }[]
}

// ---------- Auth ----------

export interface User {
  user_id: number
  role_id: number
  email: string
  phone_number: string | null
  name: string
  deleted_at: string | null
  deleted_by: number | null
}

export interface Role {
  role_id: number
  name: string
  color: string
}

export interface Permission {
  permission_id: number
  name: string
}

export interface MeResponse {
  user: User
  role: Role
  permissions: string[]
}

export interface AuthTokenResponse {
  access_token: string
  refresh_token?: string | null
  token_type: string
  expires_in_seconds: number
  user: User
}

// ---------- People ----------

export interface Guardian {
  guardian_id: number
  user_id: number
  user?: User
  deleted_at: string | null
  deleted_by: number | null
}

export interface Teacher {
  teacher_id: number
  user_id: number
  user?: User
  deleted_at: string | null
  deleted_by: number | null
}

export type Gender = 'MALE' | 'FEMALE'

export interface Student {
  student_id: number
  guardian_id: number
  name: string
  address: string | null
  gender: Gender
  date_of_birth: string
  is_verified: boolean
  deleted_at: string | null
  deleted_by: number | null
}

// ---------- Academic ----------

export interface AcademicYear {
  academic_year_id: number
  name: string
  start_date: string
  end_date: string
}

export interface SchoolClass {
  class_id: number
  academic_year_id: number
  name: string
  grade_level: number
  supervisor_id: number
  deleted_at: string | null
  deleted_by: number | null
}

export interface Subject {
  subject_id: number
  grade_level: number
  name: string
  total_grade: number
  number_of_sessions: number
  deleted_at: string | null
  deleted_by: number | null
}

export interface ClassSubject {
  class_subject_id: number
  class_id: number
  subject_id: number
  teacher_id: number
}

export interface Enrollment {
  enrollment_id: number
  student_id: number
  class_id: number
}

// ---------- Attendance ----------

export type AttendanceStatus = 'ABSENT' | 'EXCUSED_ABSENCE' | 'LATE'
export type StudentAttendanceStatusValue = 'PRESENT' | AttendanceStatus

export interface AttendanceException {
  attendance_exception_id: number
  student_id: number
  date: string
  status: AttendanceStatus
  reason: string | null
  arrival_time: string | null
  updated_by_id: number
}

export interface StudentAttendanceStatus {
  student_id: number
  date: string
  status: StudentAttendanceStatusValue
  reason: string | null
  arrival_time: string | null
  attendance_exception_id: number | null
}

export interface ClassAttendance {
  class_id: number
  date: string
  students: StudentAttendanceStatus[]
}

// ---------- Homework ----------

export interface Homework {
  homework_id: number
  class_subject_id: number
  details: string
  semester: 1 | 2
  date: string
  deleted_at: string | null
  deleted_by: number | null
}

export interface StudentHomework {
  student_homework_id: number
  homework_id: number
  student_id: number
  is_completed: boolean
}

// ---------- Grading ----------

export interface GradeComponent {
  grade_id: number
  subject_id: number
  name: string
  value: number
  deleted_at: string | null
  deleted_by: number | null
}

export interface StudentGrade {
  student_grade_id: number
  grade_id: number
  student_id: number
  value: number
  academic_year_id: number
  semester: 1 | 2
  deleted_at: string | null
  deleted_by: number | null
}

export interface Exam {
  exam_id: number
  grade_id: number
  date: string
  semester: 1 | 2
  academic_year_id: number
  deleted_at: string | null
  deleted_by: number | null
}

// ---------- Timetable ----------

export type WeekDay =
  | 'SUNDAY'
  | 'MONDAY'
  | 'TUESDAY'
  | 'WEDNESDAY'
  | 'THURSDAY'
  | 'FRIDAY'
  | 'SATURDAY'

export interface SchoolDay {
  day_id: number
  day: WeekDay
}

export interface Session {
  session_id: number
  day_id: number
  start_time: string
  end_time: string
}

export interface TimetableEntry {
  timetable_id: number
  session_id: number
  class_subject_id: number
}

export interface TimetableGenerationResult {
  valid: boolean
  entries: TimetableEntry[]
  conflicts: string[]
}

export interface TimetableConflict {
  session_id: number
  conflict_type:
    | 'CLASS_SESSION_CONFLICT'
    | 'TEACHER_SESSION_CONFLICT'
    | 'TEACHER_UNAVAILABLE'
    | 'DUPLICATE_CLASS_SUBJECT_SESSION'
  class_subject_ids: number[]
  teacher_ids: number[]
}

export interface TimetableCommitResult {
    valid: boolean
    entries: TimetableEntry[]
    conflicts: TimetableConflict[]
}

export interface TimetableValidationResult {
  valid: boolean
  conflicts: TimetableConflict[]
}

export interface TeacherAvailability {
  teacher_id: number
  session_id: number
}

// ---------- Attachments ----------

export type AttachmentTableName =
  | 'students'
  | 'homeworks'
  | 'student_homeworks'
  | 'exams'
  | 'student_grades'
  | 'attendance_exceptions'

export interface Attachment {
  attachment_id: number
  table_name: AttachmentTableName
  foreign_key_id: number
  path: string
  original_name: string
  stored_name: string
  mime_type: string
  size: number
  user_id: number
  created_at: string
}

// ---------- Admin ----------

export interface AuditLog {
  audit_log_id: number
  user_id: number | null
  action: string
  table_name: string | null
  foreign_key_id: number | null
  details: Record<string, unknown> | null
  created_at: string
}

export interface DashboardSummary {
  students?: number
  teachers?: number
  classes?: number
  absent_today?: number
  late_today?: number
}

export type ImportJobStatusValue = 'QUEUED' | 'RUNNING' | 'VALIDATED' | 'COMPLETED' | 'FAILED'

export interface JobAcceptedResponse {
  job_id: string
  status: ImportJobStatusValue
}

export interface JobStatus {
  job_id: string
  status: ImportJobStatusValue
  progress_percent?: number
  summary?: Record<string, unknown> | null
  errors?: string[]
}
