import { api } from './client'
import type {
  AcademicYear,
  Attachment,
  AttachmentTableName,
  AttendanceException,
  AttendanceStatus,
  AuditLog,
  AuthTokenResponse,
  ClassAttendance,
  ClassSubject,
  DashboardSummary,
  Enrollment,
  Exam,
  Gender,
  GradeComponent,
  Guardian,
  Homework,
  JobAcceptedResponse,
  JobStatus,
  MeResponse,
  Notification,
  Paged,
  Permission,
  Role,
  SchoolClass,
  SchoolDay,
  Session,
  Student,
  StudentAttendanceStatus,
  StudentGrade,
  StudentHomework,
  Subject,
  Teacher,
  TeacherAvailability,
  TimetableEntry,
  TimetableCommitResult,
  TimetableGenerationResult,
  TimetableValidationResult,
  User,
  WeekDay,
} from './types'

export interface ListParams {
  page?: number
  page_size?: number
  search?: string
  include_deleted?: boolean
  [key: string]: unknown
}

// ---------- Auth ----------

export const AuthApi = {
  login: (email: string, password: string) =>
    api.post<AuthTokenResponse>('/auth/login', { email, password }).then((r) => r.data),
  logout: () => api.post('/auth/logout'),
  me: () => api.get<MeResponse>('/auth/me').then((r) => r.data),
  changePassword: (current_password: string, new_password: string) =>
    api.post('/auth/change-password', { current_password, new_password }),
}

// ---------- Notifications ----------

export const NotificationsApi = {
  list: (params: ListParams = {}) =>
    api.get<Paged<Notification>>('/notifications', { params }).then((r) => r.data),
  unreadCount: () => api.get<{ count: number }>('/notifications/unread-count').then((r) => r.data),
  markRead: (id: number) => api.patch<Notification>(`/notifications/${id}/read`).then((r) => r.data),
  markAllRead: () => api.post<{ updated_count: number }>('/notifications/mark-all-read').then((r) => r.data),
}

// ---------- Users / RBAC ----------

export const UsersApi = {
  list: (params: ListParams) => api.get<Paged<User>>('/users', { params }).then((r) => r.data),
  get: (id: number) => api.get<User>(`/users/${id}`).then((r) => r.data),
  create: (data: { role_id: number; email: string; password: string; name: string; phone_number?: string | null }) =>
    api.post<User>('/users', data).then((r) => r.data),
  update: (id: number, data: Partial<{ role_id: number; email: string; name: string; phone_number: string | null }>) =>
    api.patch<User>(`/users/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/users/${id}`),
  restore: (id: number) => api.post<User>(`/users/${id}/restore`).then((r) => r.data),
}

export const RolesApi = {
  list: (params: ListParams = {}) => api.get<Paged<Role>>('/roles', { params }).then((r) => r.data),
  get: (id: number) => api.get<Role>(`/roles/${id}`).then((r) => r.data),
  create: (data: { name: string; color: string }) => api.post<Role>('/roles', data).then((r) => r.data),
  update: (id: number, data: Partial<{ name: string; color: string }>) => api.patch<Role>(`/roles/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/roles/${id}`),
  permissions: (id: number) => api.get<Permission[]>(`/roles/${id}/permissions`).then((r) => r.data),
  replacePermissions: (id: number, permission_ids: number[]) =>
    api.put<Permission[]>(`/roles/${id}/permissions`, { permission_ids }).then((r) => r.data),
}

export const PermissionsApi = {
  list: (params: ListParams = {}) =>
    api.get<Paged<Permission>>('/permissions', { params }).then((r) => r.data),
}

// ---------- People ----------

export const TeachersApi = {
  list: (params: ListParams = {}) => api.get<Paged<Teacher>>('/teachers', { params }).then((r) => r.data),
  get: (id: number) => api.get<Teacher>(`/teachers/${id}`).then((r) => r.data),
  create: (user_id: number) => api.post<Teacher>('/teachers', { user_id }).then((r) => r.data),
  createUser: (data: { name: string; email: string; password: string; phone_number?: string | null }) =>
    api.post<Teacher>('/teachers/create-user', data).then((r) => r.data),
  remove: (id: number) => api.delete(`/teachers/${id}`),
  restore: (id: number) => api.post<Teacher>(`/teachers/${id}/restore`).then((r) => r.data),
  availability: (id: number, day_id?: number) =>
    api.get<TeacherAvailability[]>(`/teachers/${id}/availability`, { params: day_id === undefined ? undefined : { day_id } }).then((r) => r.data),
  replaceAvailability: (id: number, session_ids: number[]) =>
    api.put<TeacherAvailability[]>(`/teachers/${id}/availability`, { session_ids }).then((r) => r.data),
  myAvailability: (day_id?: number) =>
    api.get<TeacherAvailability[]>('/teachers/me/availability', { params: day_id === undefined ? undefined : { day_id } }).then((r) => r.data),
  replaceMyAvailability: (session_ids: number[]) =>
    api.put<TeacherAvailability[]>('/teachers/me/availability', { session_ids }).then((r) => r.data),
}

export const GuardiansApi = {
  list: (params: ListParams = {}) => api.get<Paged<Guardian>>('/guardians', { params }).then((r) => r.data),
  get: (id: number) => api.get<Guardian>(`/guardians/${id}`).then((r) => r.data),
  create: (user_id: number) => api.post<Guardian>('/guardians', { user_id }).then((r) => r.data),
  createUser: (data: { name: string; email: string; password: string; phone_number?: string | null }) =>
    api.post<Guardian>('/guardians/create-user', data).then((r) => r.data),
  remove: (id: number) => api.delete(`/guardians/${id}`),
  restore: (id: number) => api.post<Guardian>(`/guardians/${id}/restore`).then((r) => r.data),
  myStudents: () => api.get<Student[]>('/guardians/me/students').then((r) => r.data),
}

export interface StudentCreatePayload {
  guardian_id: number
  name: string
  gender: Gender
  date_of_birth: string
  address?: string | null
  initial_class_id?: number | null
}

export const StudentsApi = {
  list: (params: ListParams = {}) => api.get<Paged<Student>>('/students', { params }).then((r) => r.data),
  get: (id: number) => api.get<Student>(`/students/${id}`).then((r) => r.data),
  create: (data: StudentCreatePayload) => api.post<Student>('/students', data).then((r) => r.data),
  update: (id: number, data: Partial<StudentCreatePayload>) =>
    api.patch<Student>(`/students/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/students/${id}`),
  restore: (id: number) => api.post<Student>(`/students/${id}/restore`).then((r) => r.data),
  verify: (id: number, note?: string) => api.post<Student>(`/students/${id}/verify`, { note }).then((r) => r.data),
  enrollments: (id: number) => api.get<Enrollment[]>(`/students/${id}/enrollments`).then((r) => r.data),
  attendance: (id: number, params: { date_from?: string; date_to?: string } = {}) =>
    api.get<StudentAttendanceStatus[]>(`/students/${id}/attendance`, { params }).then((r) => r.data),
  reportCard: (id: number, academic_year_id: number, semester: 1 | 2) =>
    api.get(`/students/${id}/report-card`, {
      params: { academic_year_id, semester },
      responseType: 'blob',
    }),
}

// ---------- Academic structure ----------

export const AcademicYearsApi = {
  list: (params: ListParams = {}) =>
    api.get<Paged<AcademicYear>>('/academic-years', { params }).then((r) => r.data),
  current: () => api.get<AcademicYear>('/academic-years/current').then((r) => r.data),
  create: (data: { name: string; start_date: string; end_date: string }) =>
    api.post<AcademicYear>('/academic-years', data).then((r) => r.data),
  update: (id: number, data: Partial<{ name: string; start_date: string; end_date: string }>) =>
    api.patch<AcademicYear>(`/academic-years/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/academic-years/${id}`),
}

export interface ClassCreatePayload {
  academic_year_id: number
  name: string
  grade_level: number
  supervisor_id: number
}

export const ClassesApi = {
  list: (params: ListParams = {}) => api.get<Paged<SchoolClass>>('/classes', { params }).then((r) => r.data),
  get: (id: number) => api.get<SchoolClass>(`/classes/${id}`).then((r) => r.data),
  create: (data: ClassCreatePayload) => api.post<SchoolClass>('/classes', data).then((r) => r.data),
  update: (id: number, data: Partial<ClassCreatePayload>) =>
    api.patch<SchoolClass>(`/classes/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/classes/${id}`),
  restore: (id: number) => api.post<SchoolClass>(`/classes/${id}/restore`).then((r) => r.data),
  students: (id: number) => api.get<Student[]>(`/classes/${id}/students`).then((r) => r.data),
  attendance: (id: number, date: string) =>
    api.get<ClassAttendance>(`/classes/${id}/attendance`, { params: { date } }).then((r) => r.data),
  submitAttendance: (
    id: number,
    date: string,
    exceptions: { student_id: number; status: AttendanceStatus; reason?: string | null; arrival_time?: string | null }[],
  ) => api.put<ClassAttendance>(`/classes/${id}/attendance`, { date, exceptions }).then((r) => r.data),
}

export interface SubjectCreatePayload {
  grade_level: number
  name: string
  total_grade: number
  number_of_sessions: number
}

export const SubjectsApi = {
  list: (params: ListParams = {}) => api.get<Paged<Subject>>('/subjects', { params }).then((r) => r.data),
  create: (data: SubjectCreatePayload) => api.post<Subject>('/subjects', data).then((r) => r.data),
  update: (id: number, data: Partial<SubjectCreatePayload>) =>
    api.patch<Subject>(`/subjects/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/subjects/${id}`),
  restore: (id: number) => api.post<Subject>(`/subjects/${id}/restore`).then((r) => r.data),
}

export const ClassSubjectsApi = {
  list: (params: ListParams = {}) =>
    api.get<Paged<ClassSubject>>('/class-subjects', { params }).then((r) => r.data),
  create: (data: { class_id: number; subject_id: number; teacher_id: number }) =>
    api.post<ClassSubject>('/class-subjects', data).then((r) => r.data),
  update: (id: number, data: Partial<{ class_id: number; subject_id: number; teacher_id: number }>) =>
    api.patch<ClassSubject>(`/class-subjects/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/class-subjects/${id}`),
}

export const EnrollmentsApi = {
  list: (params: ListParams = {}) =>
    api.get<Paged<Enrollment>>('/enrollments', { params }).then((r) => r.data),
  create: (data: { student_id: number; class_id: number }) =>
    api.post<Enrollment>('/enrollments', data).then((r) => r.data),
  update: (id: number, data: { class_id: number }) =>
    api.patch<Enrollment>(`/enrollments/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/enrollments/${id}`),
}

// ---------- Attendance (record-level) ----------

export const AttendanceApi = {
  list: (params: ListParams = {}) =>
    api.get<Paged<AttendanceException>>('/attendance-exceptions', { params }).then((r) => r.data),
  create: (data: { student_id: number; date: string; status: AttendanceStatus; reason?: string | null; arrival_time?: string | null }) =>
    api.post<AttendanceException>('/attendance-exceptions', data).then((r) => r.data),
  update: (
    id: number,
    data: Partial<{ status: AttendanceStatus; reason: string | null; arrival_time: string | null }>,
  ) => api.patch<AttendanceException>(`/attendance-exceptions/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/attendance-exceptions/${id}`),
}

// ---------- Homework ----------

export interface HomeworkCreatePayload {
  class_subject_id: number
  details: string
  semester: 1 | 2
  date: string
}

export const HomeworkApi = {
  list: (params: ListParams = {}) => api.get<Paged<Homework>>('/homework', { params }).then((r) => r.data),
  create: (data: HomeworkCreatePayload) => api.post<Homework>('/homework', data).then((r) => r.data),
  update: (id: number, data: Partial<HomeworkCreatePayload>) =>
    api.patch<Homework>(`/homework/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/homework/${id}`),
  restore: (id: number) => api.post<Homework>(`/homework/${id}/restore`).then((r) => r.data),
  students: (id: number, params: ListParams = {}) =>
    api.get<Paged<StudentHomework>>(`/homework/${id}/students`, { params }).then((r) => r.data),
}

export const StudentHomeworkApi = {
  setCompleted: (homeworkId: number, studentId: number, is_completed: boolean) =>
    api
      .patch<StudentHomework>(`/student-homework/${homeworkId}/${studentId}`, { is_completed })
      .then((r) => r.data),
}

// ---------- Grading ----------

export const GradesApi = {
  list: (params: ListParams = {}) =>
    api.get<Paged<GradeComponent>>('/grades', { params }).then((r) => r.data),
  create: (data: { subject_id: number; name: string; value: number }) =>
    api.post<GradeComponent>('/grades', data).then((r) => r.data),
  update: (id: number, data: Partial<{ subject_id: number; name: string; value: number }>) =>
    api.patch<GradeComponent>(`/grades/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/grades/${id}`),
  restore: (id: number) => api.post<GradeComponent>(`/grades/${id}/restore`).then((r) => r.data),
}

export interface StudentGradeCreatePayload {
  grade_id: number
  student_id: number
  value: number
  academic_year_id: number
  semester: 1 | 2
}

export const StudentGradesApi = {
  list: (params: ListParams = {}) =>
    api.get<Paged<StudentGrade>>('/student-grades', { params }).then((r) => r.data),
  create: (data: StudentGradeCreatePayload) =>
    api.post<StudentGrade>('/student-grades', data).then((r) => r.data),
  bulkCreate: (rows: StudentGradeCreatePayload[]) =>
    api.post<StudentGrade[]>('/student-grades/bulk', { rows }).then((r) => r.data),
  update: (id: number, data: Partial<{ value: number; semester: 1 | 2 }>) =>
    api.patch<StudentGrade>(`/student-grades/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/student-grades/${id}`),
}

export const ExamsApi = {
  list: (params: ListParams = {}) => api.get<Paged<Exam>>('/exams', { params }).then((r) => r.data),
  create: (data: { grade_id: number; date: string; semester: 1 | 2; academic_year_id: number }) =>
    api.post<Exam>('/exams', data).then((r) => r.data),
  update: (id: number, data: Partial<{ date: string; semester: 1 | 2 }>) =>
    api.patch<Exam>(`/exams/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/exams/${id}`),
  restore: (id: number) => api.post<Exam>(`/exams/${id}/restore`).then((r) => r.data),
}

// ---------- Timetable ----------

export const DaysApi = {
  // Unlike every other list endpoint, /days returns a bare array (there are
  // at most 7 rows — one per weekday — so pagination doesn't apply).
  list: () => api.get<SchoolDay[]>('/days').then((r) => r.data),
  create: (day: WeekDay) => api.post<SchoolDay>('/days', { day }).then((r) => r.data),
  update: (id: number, day: WeekDay) => api.patch<SchoolDay>(`/days/${id}`, { day }).then((r) => r.data),
  remove: (id: number) => api.delete(`/days/${id}`),
}

export const SessionsApi = {
  list: (params: ListParams = {}) => api.get<Paged<Session>>('/sessions', { params }).then((r) => r.data),
  create: (data: { day_id: number; start_time: string; end_time: string }) =>
    api.post<Session>('/sessions', data).then((r) => r.data),
  update: (id: number, data: Partial<{ start_time: string; end_time: string; day_id: number }>) =>
    api.patch<Session>(`/sessions/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/sessions/${id}`),
}

export const TimetableApi = {
  list: (params: ListParams = {}) =>
    api.get<Paged<TimetableEntry>>('/timetable', { params }).then((r) => r.data),
  create: (data: { session_id: number; class_subject_id: number }) =>
    api.post<TimetableEntry>('/timetable', data).then((r) => r.data),
  update: (id: number, data: Partial<{ session_id: number; class_subject_id: number }>) =>
    api.patch<TimetableEntry>(`/timetable/${id}`, data).then((r) => r.data),
  commit: (data: { entries: { timetable_id: number; session_id: number }[] }) =>
    api.put<TimetableCommitResult>('/timetable/commit', data).then((r) => r.data),
  validate: () =>
    api.get<TimetableValidationResult>('/timetable/validation').then((r) => r.data),
  remove: (id: number) => api.delete(`/timetable/${id}`),
  generate: (data: { commit?: boolean }) =>
    api.post<TimetableGenerationResult>('/timetable/generate', data).then((r) => r.data),
}

// ---------- Attachments ----------

export const AttachmentsApi = {
  list: async (table_name: AttachmentTableName, foreign_key_id?: number) => {
    const first = await api
      .get<Paged<Attachment>>('/attachments', {
        params: { table_name, foreign_key_id, page: 1, page_size: 200 },
      })
      .then((r) => r.data)
    const items = [...first.items]
    for (let page = 2; page <= first.meta.total_pages; page++) {
      const next = await api
        .get<Paged<Attachment>>('/attachments', {
          params: { table_name, foreign_key_id, page, page_size: 200 },
        })
        .then((r) => r.data)
      items.push(...next.items)
    }
    return items
  },
  upload: (table_name: AttachmentTableName, foreign_key_id: number, file: File) => {
    const form = new FormData()
    form.append('table_name', table_name)
    form.append('foreign_key_id', String(foreign_key_id))
    form.append('file', file)
    return api.post<Attachment>('/attachments', form).then((r) => r.data)
  },
  remove: (id: number) => api.delete(`/attachments/${id}`),
  content: (id: number) => api.get(`/attachments/${id}/content`, { responseType: 'blob' }),
}

// ---------- Admin ----------

export const AuditLogsApi = {
  list: (params: ListParams = {}) => api.get<Paged<AuditLog>>('/audit-logs', { params }).then((r) => r.data),
}

export const DashboardApi = {
  summary: () => api.get<DashboardSummary>('/dashboard/summary').then((r) => r.data),
}

export const ImportsApi = {
  submit: (file: File, academic_year_id: number, dry_run: boolean) => {
    const form = new FormData()
    form.append('file', file)
    form.append('academic_year_id', String(academic_year_id))
    form.append('dry_run', String(dry_run))
    return api.post<JobAcceptedResponse>('/imports/students', form).then((r) => r.data)
  },
  commit: (jobId: string) =>
    api.post<JobAcceptedResponse>(`/imports/students/${jobId}/commit`).then((r) => r.data),
  status: (jobId: string) => api.get<JobStatus>(`/jobs/${jobId}`).then((r) => r.data),
}
