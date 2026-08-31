import { useQuery } from '@tanstack/react-query'

import { ClassesApi, GradesApi, StudentsApi, SubjectsApi, TeachersApi, UsersApi } from '@/api/endpoints'
import { localize } from '@/i18n/LocaleContext'

// Shared name-lookup directory for rendering IDs as real names across pages
// (attendance rosters, grade sheets, timetable, class detail, ...). Each
// list is cached independently by react-query, so visiting multiple pages
// that need the same directory only fetches it once.
export function useDirectory() {
  const students = useQuery({
    queryKey: ['directory-students'],
    queryFn: () => StudentsApi.list({ page_size: 200 }),
    staleTime: 60_000,
  })
  const teachers = useQuery({
    queryKey: ['directory-teachers'],
    queryFn: () => TeachersApi.list({ page_size: 200 }),
    staleTime: 60_000,
  })
  const classes = useQuery({
    queryKey: ['directory-classes'],
    queryFn: () => ClassesApi.list({ page_size: 200 }),
    staleTime: 60_000,
  })
  const subjects = useQuery({
    queryKey: ['directory-subjects'],
    queryFn: () => SubjectsApi.list({ page_size: 200 }),
    staleTime: 60_000,
  })
  const gradeComponents = useQuery({
    queryKey: ['directory-grade-components'],
    queryFn: () => GradesApi.list({ page_size: 200 }),
    staleTime: 60_000,
  })
  const users = useQuery({
    queryKey: ['directory-users'],
    queryFn: () => UsersApi.list({ page_size: 200 }),
    staleTime: 60_000,
  })

  const studentName = (id: number) => students.data?.items.find((s) => s.student_id === id)?.name ?? localize(`طالب #${id}`)
  const teacherName = (id: number) => teachers.data?.items.find((t) => t.teacher_id === id)?.user?.name ?? localize(`معلم #${id}`)
  const className = (id: number) => classes.data?.items.find((c) => c.class_id === id)?.name ?? localize(`فصل #${id}`)
  const subjectName = (id: number) => subjects.data?.items.find((s) => s.subject_id === id)?.name ?? localize(`مادة #${id}`)
  const subjectNameWithGrade = (id: number) => {
    const subject = subjects.data?.items.find((item) => item.subject_id === id)
    return subject ? `${subject.name}-${subject.grade_level}` : subjectName(id)
  }
  const gradeComponentName = (id: number) => {
    const component = gradeComponents.data?.items.find((g) => g.grade_id === id)
    if (!component) return localize(`مكوّن #${id}`)
    return `${component.name} — ${subjectNameWithGrade(component.subject_id)}`
  }

  const userName = (id: number) => users.data?.items.find((u) => u.user_id === id)?.name ?? localize(`مستخدم #${id}`)

  return { studentName, teacherName, className, subjectName, subjectNameWithGrade, gradeComponentName, userName }
}
