import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { ExamsApi, GradesApi, StudentGradesApi } from '@/api/endpoints'
import type { Exam, GradeComponent, StudentGrade } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { Badge } from '@/components/ui/Badge'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { DataTable, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { formatDate, todayIso } from '@/lib/format'
import { loadAcademicYearOptions, loadGradeComponentOptions, loadStudentOptions, loadSubjectOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'

type Tab = 'components' | 'entries' | 'exams'

export function GradingPage() {
  const [tab, setTab] = useState<Tab>('components')

  return (
    <div>
      <PageHeader title="الدرجات والامتحانات" subtitle="تعريف مكوّنات التقييم، رصد الدرجات، وجدولة الامتحانات" />

      <div className="tabs">
        <button className={`tab${tab === 'components' ? ' active' : ''}`} onClick={() => setTab('components')}>
          مكوّنات التقييم
        </button>
        <button className={`tab${tab === 'entries' ? ' active' : ''}`} onClick={() => setTab('entries')}>
          رصد الدرجات
        </button>
        <button className={`tab${tab === 'exams' ? ' active' : ''}`} onClick={() => setTab('exams')}>
          الامتحانات
        </button>
      </div>

      {tab === 'components' && <ComponentsTab />}
      {tab === 'entries' && <EntriesTab />}
      {tab === 'exams' && <ExamsTab />}
    </div>
  )
}

function ComponentsTab() {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { subjectName } = useDirectory()
  const [showCreate, setShowCreate] = useState(false)
  const [toEdit, setToEdit] = useState<GradeComponent | null>(null)
  const [toDelete, setToDelete] = useState<GradeComponent | null>(null)
  const canManage = isAdmin || can('grades.manage')
  const query = useQuery({ queryKey: ['grade-components'], queryFn: () => GradesApi.list({ page_size: 100 }) })

  const removeMutation = useMutation({
    mutationFn: (id: number) => GradesApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['grade-components'] })
      push('تم حذف مكوّن التقييم', 'success')
      setToDelete(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const columns: Column<GradeComponent>[] = [
    { key: 'name', header: 'المكوّن', render: (g) => <strong>{g.name}</strong> },
    { key: 'subject', header: 'المادة', render: (g) => subjectName(g.subject_id) },
    { key: 'value', header: 'الدرجة القصوى', render: (g) => <span className="mono-num">{g.value}</span> },
    {
      key: 'actions',
      header: '',
      width: '80px',
      render: (g) =>
        canManage && (
          <div style={{ display: 'flex', gap: 4 }}>
            <button className="icon-btn" onClick={() => setToEdit(g)}>
              <Icon name="edit" width={14} height={14} />
            </button>
            <button className="icon-btn" onClick={() => setToDelete(g)}>
              <Icon name="trash" width={14} height={14} className="text-danger" />
            </button>
          </div>
        ),
    },
  ]

  return (
    <div>
      <div className="page__actions" style={{ marginBottom: 12 }}>
        {canManage && (
          <button className="btn btn--primary btn--sm" onClick={() => setShowCreate(true)}>
            <Icon name="plus" width={14} height={14} />
            إضافة مكوّن تقييم
          </button>
        )}
      </div>
      <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(g) => g.grade_id} isLoading={query.isLoading} emptyTitle="لا توجد مكوّنات تقييم بعد" emptyHint="مثال: امتحان نصفي، مشاركة صفية، واجبات" />

      {showCreate && <ComponentFormDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && (
        <ComponentFormDrawer
          component={toEdit}
          initialSubjectLabel={subjectName(toEdit.subject_id)}
          onClose={() => setToEdit(null)}
        />
      )}

      {toDelete && (
        <ConfirmDialog
          title="حذف مكوّن التقييم"
          message={`سيتم حذف مكوّن "${toDelete.name}" — تأكد من عدم وجود درجات مرصودة عليه.`}
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toDelete.grade_id)}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}

function ComponentFormDrawer({
  component,
  initialSubjectLabel,
  onClose,
}: {
  component?: GradeComponent
  initialSubjectLabel?: string
  onClose: () => void
}) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const isEdit = Boolean(component)
  const [subject, setSubject] = useState<SearchOption | null>(
    component ? { value: component.subject_id, label: initialSubjectLabel ?? `#${component.subject_id}` } : null,
  )
  const [name, setName] = useState(component?.name ?? '')
  const [value, setValue] = useState(component?.value ?? 20)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => {
      const payload = { subject_id: subject!.value, name, value }
      return isEdit ? GradesApi.update(component!.grade_id, payload) : GradesApi.create(payload)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['grade-components'] })
      push(isEdit ? 'تم تحديث المكوّن' : 'تمت الإضافة بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title={isEdit ? 'تعديل مكوّن تقييم' : 'إضافة مكوّن تقييم'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" disabled={!subject || !name.trim() || mutation.isPending} onClick={() => mutation.mutate()}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="المادة الدراسية">
        <SearchSelect value={subject} onChange={setSubject} loadOptions={loadSubjectOptions} placeholder="اختر المادة" />
      </Field>
      <Field label="اسم المكوّن" hint="مثال: امتحان نصفي">
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field label="الدرجة القصوى">
        <input className="input" type="number" min={1} value={value} onChange={(e) => setValue(Number(e.target.value))} />
      </Field>
    </Drawer>
  )
}

function EntriesTab() {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { studentName, gradeComponentName } = useDirectory()
  const [showCreate, setShowCreate] = useState(false)
  const [toEdit, setToEdit] = useState<StudentGrade | null>(null)
  const [toDelete, setToDelete] = useState<StudentGrade | null>(null)
  const canManage = isAdmin || can('student_grades.manage')
  const query = useQuery({ queryKey: ['student-grades'], queryFn: () => StudentGradesApi.list({ page_size: 50 }) })

  const removeMutation = useMutation({
    mutationFn: (id: number) => StudentGradesApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['student-grades'] })
      push('تم حذف الدرجة', 'success')
      setToDelete(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const columns: Column<StudentGrade>[] = [
    { key: 'student', header: 'الطالب', render: (g) => studentName(g.student_id) },
    { key: 'component', header: 'المكوّن', render: (g) => gradeComponentName(g.grade_id) },
    { key: 'value', header: 'الدرجة', render: (g) => <strong className="mono-num">{g.value}</strong> },
    { key: 'semester', header: 'الفصل', render: (g) => <Badge tone="neutral">الفصل {g.semester}</Badge> },
    {
      key: 'actions',
      header: '',
      width: '80px',
      render: (g) =>
        canManage && (
          <div style={{ display: 'flex', gap: 4 }}>
            <button className="icon-btn" onClick={() => setToEdit(g)}>
              <Icon name="edit" width={14} height={14} />
            </button>
            <button className="icon-btn" onClick={() => setToDelete(g)}>
              <Icon name="trash" width={14} height={14} className="text-danger" />
            </button>
          </div>
        ),
    },
  ]

  return (
    <div>
      <div className="page__actions" style={{ marginBottom: 12 }}>
        {canManage && (
          <button className="btn btn--primary btn--sm" onClick={() => setShowCreate(true)}>
            <Icon name="plus" width={14} height={14} />
            رصد درجة
          </button>
        )}
      </div>
      <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(g) => g.student_grade_id} isLoading={query.isLoading} emptyTitle="لا توجد درجات مرصودة بعد" />

      {showCreate && <EntryFormDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && <EntryFormDrawer entry={toEdit} onClose={() => setToEdit(null)} />}

      {toDelete && (
        <ConfirmDialog
          title="حذف الدرجة"
          message="سيتم حذف هذه الدرجة المرصودة نهائياً."
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toDelete.student_grade_id)}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}

function EntryFormDrawer({ entry, onClose }: { entry?: StudentGrade; onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { studentName, gradeComponentName } = useDirectory()
  const isEdit = Boolean(entry)
  const [student, setStudent] = useState<SearchOption | null>(
    entry ? { value: entry.student_id, label: studentName(entry.student_id) } : null,
  )
  const [component, setComponent] = useState<SearchOption | null>(
    entry ? { value: entry.grade_id, label: gradeComponentName(entry.grade_id) } : null,
  )
  const [year, setYear] = useState<SearchOption | null>(
    entry ? { value: entry.academic_year_id, label: `#${entry.academic_year_id}` } : null,
  )
  const [semester, setSemester] = useState<1 | 2>(entry?.semester ?? 1)
  const [value, setValue] = useState(entry?.value ?? 0)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () =>
      isEdit
        ? StudentGradesApi.update(entry!.student_grade_id, { value, semester })
        : StudentGradesApi.create({
            student_id: student!.value,
            grade_id: component!.value,
            academic_year_id: year!.value,
            semester,
            value,
          }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['student-grades'] })
      push(isEdit ? 'تم تحديث الدرجة' : 'تم رصد الدرجة بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  const canSubmit = isEdit || (student && component && year)

  return (
    <Drawer
      title={isEdit ? 'تعديل درجة' : 'رصد درجة طالب'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" disabled={!canSubmit || mutation.isPending} onClick={() => mutation.mutate()}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      {isEdit ? (
        <>
          <Field label="الطالب">
            <input className="input" value={student?.label ?? ''} disabled />
          </Field>
          <Field label="مكوّن التقييم">
            <input className="input" value={component?.label ?? ''} disabled />
          </Field>
        </>
      ) : (
        <>
          <Field label="الطالب">
            <SearchSelect value={student} onChange={setStudent} loadOptions={loadStudentOptions} placeholder="ابحث عن الطالب" />
          </Field>
          <Field label="مكوّن التقييم">
            <SearchSelect value={component} onChange={setComponent} loadOptions={loadGradeComponentOptions} placeholder="اختر المكوّن" />
          </Field>
        </>
      )}
      <div className="form-grid">
        {isEdit ? (
          <Field label="العام الدراسي">
            <input className="input" value={year?.label ?? ''} disabled />
          </Field>
        ) : (
          <Field label="العام الدراسي">
            <SearchSelect value={year} onChange={setYear} loadOptions={loadAcademicYearOptions} placeholder="اختر العام" />
          </Field>
        )}
        <Field label="الفصل الدراسي">
          <select className="input" value={semester} onChange={(e) => setSemester(Number(e.target.value) as 1 | 2)}>
            <option value={1}>الأول</option>
            <option value={2}>الثاني</option>
          </select>
        </Field>
      </div>
      <Field label="الدرجة المحصّلة">
        <input className="input" type="number" min={0} step="0.5" value={value} onChange={(e) => setValue(Number(e.target.value))} />
      </Field>
    </Drawer>
  )
}

function ExamsTab() {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { gradeComponentName } = useDirectory()
  const [showCreate, setShowCreate] = useState(false)
  const [toEdit, setToEdit] = useState<Exam | null>(null)
  const [toDelete, setToDelete] = useState<Exam | null>(null)
  const canManage = isAdmin || can('exams.manage')
  const query = useQuery({ queryKey: ['exams'], queryFn: () => ExamsApi.list({ page_size: 50 }) })

  const removeMutation = useMutation({
    mutationFn: (id: number) => ExamsApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['exams'] })
      push('تم حذف الامتحان', 'success')
      setToDelete(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const columns: Column<Exam>[] = [
    { key: 'component', header: 'مكوّن التقييم', render: (e) => gradeComponentName(e.grade_id) },
    { key: 'date', header: 'التاريخ', render: (e) => <span className="mono-num">{formatDate(e.date)}</span> },
    { key: 'semester', header: 'الفصل', render: (e) => <Badge tone="neutral">الفصل {e.semester}</Badge> },
    {
      key: 'actions',
      header: '',
      width: '80px',
      render: (e) =>
        canManage && (
          <div style={{ display: 'flex', gap: 4 }}>
            <button className="icon-btn" onClick={() => setToEdit(e)}>
              <Icon name="edit" width={14} height={14} />
            </button>
            <button className="icon-btn" onClick={() => setToDelete(e)}>
              <Icon name="trash" width={14} height={14} className="text-danger" />
            </button>
          </div>
        ),
    },
  ]

  return (
    <div>
      <div className="page__actions" style={{ marginBottom: 12 }}>
        {canManage && (
          <button className="btn btn--primary btn--sm" onClick={() => setShowCreate(true)}>
            <Icon name="plus" width={14} height={14} />
            جدولة امتحان
          </button>
        )}
      </div>
      <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(e) => e.exam_id} isLoading={query.isLoading} emptyTitle="لا توجد امتحانات مجدولة بعد" />

      {showCreate && <ExamFormDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && (
        <ExamFormDrawer
          exam={toEdit}
          initialComponentLabel={gradeComponentName(toEdit.grade_id)}
          onClose={() => setToEdit(null)}
        />
      )}

      {toDelete && (
        <ConfirmDialog
          title="حذف الامتحان"
          message="سيتم حذف موعد هذا الامتحان نهائياً."
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toDelete.exam_id)}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}

function ExamFormDrawer({
  exam,
  initialComponentLabel,
  onClose,
}: {
  exam?: Exam
  initialComponentLabel?: string
  onClose: () => void
}) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const isEdit = Boolean(exam)
  const [component, setComponent] = useState<SearchOption | null>(
    exam ? { value: exam.grade_id, label: initialComponentLabel ?? `#${exam.grade_id}` } : null,
  )
  const [year, setYear] = useState<SearchOption | null>(
    exam ? { value: exam.academic_year_id, label: `#${exam.academic_year_id}` } : null,
  )
  const [semester, setSemester] = useState<1 | 2>(exam?.semester ?? 1)
  const [date, setDate] = useState(exam?.date ?? todayIso())
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () =>
      isEdit
        ? ExamsApi.update(exam!.exam_id, { date, semester })
        : ExamsApi.create({ grade_id: component!.value, academic_year_id: year!.value, semester, date }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['exams'] })
      push(isEdit ? 'تم تحديث موعد الامتحان' : 'تمت جدولة الامتحان بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title={isEdit ? 'تعديل موعد امتحان' : 'جدولة امتحان'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" disabled={!component || !year || mutation.isPending} onClick={() => mutation.mutate()}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="مكوّن التقييم">
        {isEdit ? (
          <input className="input" value={component?.label ?? ''} disabled />
        ) : (
          <SearchSelect value={component} onChange={setComponent} loadOptions={loadGradeComponentOptions} placeholder="اختر المكوّن" />
        )}
      </Field>
      <Field label="العام الدراسي">
        {isEdit ? (
          <input className="input" value={year?.label ?? ''} disabled />
        ) : (
          <SearchSelect value={year} onChange={setYear} loadOptions={loadAcademicYearOptions} placeholder="اختر العام" />
        )}
      </Field>
      <div className="form-grid">
        <Field label="الفصل الدراسي">
          <select className="input" value={semester} onChange={(e) => setSemester(Number(e.target.value) as 1 | 2)}>
            <option value={1}>الأول</option>
            <option value={2}>الثاني</option>
          </select>
        </Field>
        <Field label="تاريخ الامتحان">
          <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </Field>
      </div>
    </Drawer>
  )
}
