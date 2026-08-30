// Human-friendly Arabic labels + grouping for the backend's raw permission
// strings (e.g. "students.manage"), used by the Roles & Permissions page.

export interface PermissionGroup {
  label: string
  icon: string
  items: { name: string; label: string; hint?: string }[]
}

export const PERMISSION_GROUPS: PermissionGroup[] = [
  {
    label: 'لوحة التحكم والنظام',
    icon: 'dashboard',
    items: [
      { name: 'dashboard.read', label: 'عرض لوحة التحكم' },
      { name: 'reports.read', label: 'عرض التقارير وكشوف الدرجات' },
      { name: 'audit_logs.read', label: 'عرض سجل النشاط' },
      { name: 'users.read', label: 'عرض المستخدمين' },
      { name: 'users.manage', label: 'إدارة المستخدمين', hint: 'إنشاء وتعديل وحذف الحسابات' },
      { name: 'roles.manage', label: 'إدارة الأدوار والصلاحيات' },
    ],
  },
  {
    label: 'شؤون الطلاب',
    icon: 'students',
    items: [
      { name: 'students.read', label: 'عرض بيانات الطلاب' },
      { name: 'students.manage', label: 'إدارة بيانات الطلاب', hint: 'تسجيل الطلاب وتعديل بياناتهم' },
      { name: 'students.verify', label: 'توثيق سجلات الطلاب المستوردة' },
      { name: 'enrollments.read', label: 'عرض تسجيل الطلاب بالفصول' },
      { name: 'enrollments.manage', label: 'إدارة تسجيل الطلاب بالفصول' },
      { name: 'imports.students', label: 'استيراد بيانات الطلاب من ملف' },
    ],
  },
  {
    label: 'الحضور والغياب',
    icon: 'attendance',
    items: [
      { name: 'attendance.read', label: 'عرض سجلات الحضور' },
      { name: 'attendance.mark', label: 'تسجيل الحضور والغياب اليومي' },
      { name: 'attendance.override', label: 'تعديل الحضور (عذر طبي أو تأخير)' },
    ],
  },
  {
    label: 'الواجبات والتقييم',
    icon: 'homework',
    items: [
      { name: 'homework.read', label: 'عرض الواجبات' },
      { name: 'homework.manage', label: 'إضافة وإدارة الواجبات' },
      { name: 'grades.read', label: 'عرض مكوّنات التقييم' },
      { name: 'grades.manage', label: 'تعريف مكوّنات التقييم', hint: 'مثل الامتحانات والمشاركة الصفية' },
      { name: 'student_grades.read', label: 'عرض درجات الطلاب' },
      { name: 'student_grades.manage', label: 'رصد درجات الطلاب' },
      { name: 'exams.read', label: 'عرض جدول الامتحانات' },
      { name: 'exams.manage', label: 'جدولة الامتحانات' },
    ],
  },
  {
    label: 'الهيكل الأكاديمي',
    icon: 'classes',
    items: [
      { name: 'academic_years.read', label: 'عرض الأعوام الدراسية' },
      { name: 'academic_years.manage', label: 'إدارة الأعوام الدراسية' },
      { name: 'classes.read', label: 'عرض الفصول الدراسية' },
      { name: 'classes.manage', label: 'إدارة الفصول الدراسية' },
      { name: 'subjects.read', label: 'عرض المواد الدراسية' },
      { name: 'subjects.manage', label: 'إدارة المواد الدراسية' },
      { name: 'timetable.read', label: 'عرض الجدول الدراسي' },
      {
        name: 'timetable.manage',
        label: 'إدارة وتوليد الجدول الدراسي',
        hint: 'محجوزة لمدير النظام فقط — تفعيلها لدور آخر لن يمنحه إمكانية التعديل على الجدول',
      },
    ],
  },
  {
    label: 'الطاقم وأولياء الأمور',
    icon: 'teacher',
    items: [
      { name: 'teachers.read', label: 'عرض بيانات المعلمين' },
      { name: 'teachers.manage', label: 'إدارة بيانات المعلمين' },
      { name: 'guardians.read', label: 'عرض بيانات أولياء الأمور' },
      { name: 'guardians.manage', label: 'إدارة بيانات أولياء الأمور' },
    ],
  },
  {
    label: 'المرفقات',
    icon: 'file',
    items: [
      { name: 'attachments.read', label: 'عرض وتنزيل المرفقات' },
      { name: 'attachments.manage', label: 'رفع وحذف المرفقات' },
    ],
  },
]

const LABEL_BY_NAME = new Map(PERMISSION_GROUPS.flatMap((g) => g.items).map((i) => [i.name, i.label]))

export function permissionLabel(name: string): string {
  return LABEL_BY_NAME.get(name) ?? name
}

const ROLE_NAME_LABELS: Record<string, string> = {
  Admin: 'مدير النظام',
  Secretary: 'سكرتيرة',
  Teacher: 'معلم',
  Guardian: 'ولي أمر',
}

export function roleDisplayName(name: string): string {
  return ROLE_NAME_LABELS[name] ?? name
}

const AUDIT_ACTION_LABELS: Record<string, string> = {
  INITIAL_ADMIN_CREATED: 'إنشاء حساب المدير الأول',
  LOGIN_SUCCEEDED: 'تسجيل دخول ناجح',
  LOGIN_FAILED: 'محاولة دخول فاشلة',
  LOGIN_RATE_LIMITED: 'حظر مؤقت لمحاولات الدخول',
  LOGOUT: 'تسجيل خروج',
  PASSWORD_CHANGED: 'تغيير كلمة المرور',
  USER_CREATED: 'إضافة مستخدم',
  USER_UPDATED: 'تعديل بيانات مستخدم',
  USER_SOFT_DELETED: 'حذف مستخدم',
  USER_RESTORED: 'استرجاع مستخدم',
  ROLE_CREATED: 'إضافة دور وظيفي',
  ROLE_UPDATED: 'تعديل دور وظيفي',
  ROLE_DELETED: 'حذف دور وظيفي',
  ROLE_CHANGED: 'تغيير دور مستخدم',
  PERMISSION_CREATED: 'إضافة صلاحية',
  PERMISSION_UPDATED: 'تعديل صلاحية',
  PERMISSION_DELETED: 'حذف صلاحية',
  PERMISSIONS_CHANGED: 'تعديل صلاحيات دور',
  STUDENT_CREATED: 'تسجيل طالب جديد',
  STUDENT_UPDATED: 'تعديل بيانات طالب',
  STUDENT_SOFT_DELETED: 'حذف طالب',
  STUDENT_RESTORED: 'استرجاع طالب',
  STUDENT_VERIFIED: 'توثيق سجل طالب',
  STUDENT_IMPORTED: 'استيراد سجل طالب من ملف',
  STUDENT_IMPORT_VALIDATED: 'التحقق من ملف استيراد الطلاب',
  STUDENT_IMPORT_COMPLETED: 'اكتمال استيراد الطلاب',
  GUARDIAN_CREATED: 'إضافة ولي أمر',
  GUARDIAN_UPDATED: 'تعديل بيانات ولي أمر',
  GUARDIAN_SOFT_DELETED: 'حذف ولي أمر',
  GUARDIAN_RESTORED: 'استرجاع ولي أمر',
  TEACHER_CREATED: 'إضافة معلم',
  TEACHER_UPDATED: 'تعديل بيانات معلم',
  TEACHER_SOFT_DELETED: 'حذف معلم',
  TEACHER_RESTORED: 'استرجاع معلم',
  TEACHER_AVAILABILITY_REPLACED: 'تحديث أوقات تواجد معلم',
  ACADEMIC_YEAR_CREATED: 'إضافة عام دراسي',
  ACADEMIC_YEAR_UPDATED: 'تعديل عام دراسي',
  ACADEMIC_YEAR_DELETED: 'حذف عام دراسي',
  CLASS_CREATED: 'إضافة فصل دراسي',
  CLASS_UPDATED: 'تعديل فصل دراسي',
  CLASS_SOFT_DELETED: 'حذف فصل دراسي',
  CLASS_RESTORED: 'استرجاع فصل دراسي',
  SUBJECT_CREATED: 'إضافة مادة دراسية',
  SUBJECT_UPDATED: 'تعديل مادة دراسية',
  SUBJECT_SOFT_DELETED: 'حذف مادة دراسية',
  SUBJECT_RESTORED: 'استرجاع مادة دراسية',
  CLASS_SUBJECT_CREATED: 'ربط مادة بمعلم وفصل',
  CLASS_SUBJECT_UPDATED: 'تعديل ربط مادة',
  CLASS_SUBJECT_DELETED: 'إلغاء ربط مادة',
  ENROLLMENT_CREATED: 'تسجيل طالب في فصل',
  ENROLLMENT_DELETED: 'إلغاء تسجيل طالب في فصل',
  ENROLLMENT_TRANSFERRED: 'نقل طالب إلى فصل آخر',
  ATTENDANCE_EXCEPTION_CREATED: 'تسجيل حالة غياب أو تأخير',
  ATTENDANCE_EXCEPTION_UPDATED: 'تعديل حالة حضور',
  ATTENDANCE_EXCEPTION_DELETED: 'حذف حالة حضور (إعادة لحاضر)',
  HOMEWORK_CREATED: 'إضافة واجب',
  HOMEWORK_UPDATED: 'تعديل واجب',
  HOMEWORK_SOFT_DELETED: 'حذف واجب',
  HOMEWORK_RESTORED: 'استرجاع واجب',
  STUDENT_HOMEWORK_UPDATED: 'تحديث حالة إنجاز واجب',
  GRADE_CREATED: 'إضافة مكوّن تقييم',
  GRADE_UPDATED: 'تعديل مكوّن تقييم',
  GRADE_SOFT_DELETED: 'حذف مكوّن تقييم',
  GRADE_RESTORED: 'استرجاع مكوّن تقييم',
  STUDENT_GRADE_CREATED: 'رصد درجة طالب',
  STUDENT_GRADE_UPDATED: 'تعديل درجة طالب',
  STUDENT_GRADE_SOFT_DELETED: 'حذف درجة طالب',
  STUDENT_GRADE_RESTORED: 'استرجاع درجة طالب',
  EXAM_CREATED: 'جدولة امتحان',
  EXAM_UPDATED: 'تعديل موعد امتحان',
  EXAM_SOFT_DELETED: 'حذف امتحان',
  EXAM_RESTORED: 'استرجاع امتحان',
  DAY_CREATED: 'إضافة يوم دوام',
  DAY_UPDATED: 'تعديل يوم دوام',
  DAY_DELETED: 'حذف يوم دوام',
  SESSION_CREATED: 'إضافة حصة زمنية',
  SESSION_UPDATED: 'تعديل حصة زمنية',
  SESSION_DELETED: 'حذف حصة زمنية',
  TIMETABLE_CREATED: 'إضافة حصة للجدول',
  TIMETABLE_UPDATED: 'تعديل حصة في الجدول',
  TIMETABLE_DELETED: 'حذف حصة من الجدول',
  TIMETABLE_GENERATED: 'توليد الجدول الدراسي تلقائياً',
  ATTACHMENT_UPLOADED: 'رفع مرفق',
  ATTACHMENT_DELETED: 'حذف مرفق',
}

export function auditActionLabel(action: string): string {
  return AUDIT_ACTION_LABELS[action] ?? action
}
