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
import type { Paged } from '@/api/types'
import type { SearchOption, SearchOptionsPage } from '@/components/ui/SearchSelect'
import { localize } from '@/i18n/LocaleContext'

const PICKER_PAGE_SIZE = 50

async function loadPagedOptions<T>(
  query: string,
  page: number,
  fetchPage: (params: { page: number; page_size: number; search?: string }) => Promise<Paged<T>>,
  toOption: (item: T) => SearchOption,
): Promise<SearchOptionsPage> {
  const result = await fetchPage({ page, page_size: PICKER_PAGE_SIZE, search: query || undefined })
  return {
    items: result.items.map(toOption),
    hasMore: page < result.meta.total_pages,
  }
}

export function loadGuardianOptions(query: string, page: number): Promise<SearchOptionsPage> {
  return loadPagedOptions(query, page, GuardiansApi.list, (g) => ({
    value: g.guardian_id,
    label: g.user?.name ?? localize(`ولي أمر #${g.guardian_id}`),
    hint: g.user?.email,
  }))
}

export function loadTeacherOptions(query: string, page: number): Promise<SearchOptionsPage> {
  return loadPagedOptions(query, page, TeachersApi.list, (t) => ({
    value: t.teacher_id,
    label: t.user?.name ?? localize(`معلم #${t.teacher_id}`),
    hint: t.user?.email,
  }))
}

export function loadClassOptions(query: string, page: number, gradeLevel?: number): Promise<SearchOptionsPage> {
  return loadPagedOptions(
    query,
    page,
    (params) => ClassesApi.list({ ...params, grade_level: gradeLevel }),
    (c) => ({ value: c.class_id, label: c.name, hint: localize('الصف {{level}}', undefined, { level: c.grade_level }) }),
  )
}

export function loadSubjectOptions(query: string, page: number): Promise<SearchOptionsPage> {
  return loadPagedOptions(query, page, SubjectsApi.list, (s) => ({ value: s.subject_id, label: s.name, hint: localize('الصف {{level}}', undefined, { level: s.grade_level }) }))
}

export function loadGradingSubjectOptions(
  query: string,
  page: number,
  gradeLevel?: number,
): Promise<SearchOptionsPage> {
  return loadPagedOptions(
    query,
    page,
    (params) => SubjectsApi.list({ ...params, grade_level: gradeLevel }),
    (s) => ({ value: s.subject_id, label: `${s.name}-${s.grade_level}` }),
  )
}

export function loadStudentOptions(query: string, page: number): Promise<SearchOptionsPage> {
  return loadPagedOptions(query, page, StudentsApi.list, (s) => ({ value: s.student_id, label: s.name }))
}

export function loadAcademicYearOptions(query: string, page: number): Promise<SearchOptionsPage> {
  return loadPagedOptions(query, page, AcademicYearsApi.list, (y) => ({ value: y.academic_year_id, label: y.name }))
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

export function loadUserOptions(query: string, page: number): Promise<SearchOptionsPage> {
  return loadPagedOptions(query, page, UsersApi.list, (u) => ({ value: u.user_id, label: u.name, hint: u.email }))
}

export async function loadGradeComponentOptions(query: string, page: number): Promise<SearchOptionsPage> {
  const [grades, { items: subjects }] = await Promise.all([
    GradesApi.list({ page, page_size: PICKER_PAGE_SIZE, search: query || undefined }),
    SubjectsApi.list({ page_size: 200 }),
  ])
  const subjectById = new Map(subjects.map((s) => [s.subject_id, `${s.name}-${s.grade_level}`]))
  return {
    items: grades.items.map((g) => ({
      value: g.grade_id,
      label: `${g.name} — ${subjectById.get(g.subject_id) ?? localize(`مادة #${g.subject_id}`)}`,
      hint: localize(`من ${g.value}`),
    })),
    hasMore: page < grades.meta.total_pages,
  }
}
