import {
  AcademicYearsApi,
  ClassesApi,
  ClassSubjectsApi,
  GradesApi,
  GuardiansApi,
  StudentsApi,
  SubjectsApi,
  TeachersApi,
  UsersApi,
} from '@/api/endpoints'
import type { SearchOption } from '@/components/ui/SearchSelect'
import { localize } from '@/i18n/LocaleContext'

export async function loadGuardianOptions(query: string): Promise<SearchOption[]> {
  const { items } = await GuardiansApi.list({ page_size: 20, search: query || undefined })
  return items.map((g) => ({
    value: g.guardian_id,
    label: g.user?.name ?? localize(`ولي أمر #${g.guardian_id}`),
    hint: g.user?.email,
  }))
}

export async function loadTeacherOptions(query: string): Promise<SearchOption[]> {
  const { items } = await TeachersApi.list({ page_size: 20, search: query || undefined })
  return items.map((t) => ({
    value: t.teacher_id,
    label: t.user?.name ?? localize(`معلم #${t.teacher_id}`),
    hint: t.user?.email,
  }))
}

export async function loadClassOptions(query: string): Promise<SearchOption[]> {
  const { items } = await ClassesApi.list({ page_size: 20, search: query || undefined })
  return items.map((c) => ({ value: c.class_id, label: c.name, hint: localize('الصف {{level}}', undefined, { level: c.grade_level }) }))
}

export async function loadSubjectOptions(query: string): Promise<SearchOption[]> {
  const { items } = await SubjectsApi.list({ page_size: 20, search: query || undefined })
  return items.map((s) => ({ value: s.subject_id, label: s.name, hint: localize('الصف {{level}}', undefined, { level: s.grade_level }) }))
}

export async function loadStudentOptions(query: string): Promise<SearchOption[]> {
  const { items } = await StudentsApi.list({ page_size: 20, search: query || undefined })
  return items.map((s) => ({ value: s.student_id, label: s.name }))
}

export async function loadAcademicYearOptions(query: string): Promise<SearchOption[]> {
  const { items } = await AcademicYearsApi.list({ page_size: 20, search: query || undefined })
  return items.map((y) => ({ value: y.academic_year_id, label: y.name }))
}

export async function loadClassSubjectOptions(query = ''): Promise<SearchOption[]> {
  // /class-subjects has no server-side search parameter (its "search" would need to
  // match across joined class/subject/teacher names), and the school-wide list is
  // small and bounded — filter client-side instead, same approach used for /classes.
  const [{ items }, { items: classes }, { items: subjects }, { items: teachers }] = await Promise.all([
    ClassSubjectsApi.list({ page_size: 200 }),
    ClassesApi.list({ page_size: 200 }),
    SubjectsApi.list({ page_size: 200 }),
    TeachersApi.list({ page_size: 200 }),
  ])
  const classById = new Map(classes.map((c) => [c.class_id, c.name]))
  const subjectById = new Map(subjects.map((s) => [s.subject_id, s.name]))
  const teacherById = new Map(teachers.map((t) => [t.teacher_id, t.user?.name]))
  const options = items.map((cs) => ({
    value: cs.class_subject_id,
    label: `${classById.get(cs.class_id) ?? localize(`فصل #${cs.class_id}`)} — ${subjectById.get(cs.subject_id) ?? localize(`مادة #${cs.subject_id}`)}`,
    hint: teacherById.get(cs.teacher_id) ?? undefined,
  }))
  const term = query.trim().toLowerCase()
  if (!term) return options
  return options.filter((o) => o.label.toLowerCase().includes(term) || o.hint?.toLowerCase().includes(term))
}

export async function loadUserOptions(query: string): Promise<SearchOption[]> {
  const { items } = await UsersApi.list({ page_size: 20, search: query || undefined })
  return items.map((u) => ({ value: u.user_id, label: u.name, hint: u.email }))
}

export async function loadGradeComponentOptions(query: string): Promise<SearchOption[]> {
  const [{ items }, { items: subjects }] = await Promise.all([
    GradesApi.list({ page_size: 20, search: query || undefined }),
    SubjectsApi.list({ page_size: 200 }),
  ])
  const subjectById = new Map(subjects.map((s) => [s.subject_id, s.name]))
  return items.map((g) => ({
    value: g.grade_id,
    label: `${g.name} — ${subjectById.get(g.subject_id) ?? localize(`مادة #${g.subject_id}`)}`,
    hint: localize(`من ${g.value}`),
  }))
}
