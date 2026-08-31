import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { AttachmentsApi, ExamsApi, GradesApi, StudentGradesApi } from '@/api/endpoints'
import type { Attachment, Exam, GradeComponent, StudentGrade } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { AttachmentDownloadButton } from '@/components/ui/AttachmentDownloadButton'
import { Badge } from '@/components/ui/Badge'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { DataTable, Pager, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { formatDate, gradeLevelLabel, todayIso } from '@/lib/format'
import { loadAcademicYearOptions, loadClassOptions, loadGradeComponentOptions, loadGradingSubjectOptions, loadStudentOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'

type Tab = 'components' | 'entries' | 'exams'

const GRADE_LEVELS = Array.from({ length: 12 }, (_, index) => index + 1)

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
  const { subjectNameWithGrade } = useDirectory()
  const [showCreate, setShowCreate] = useState(false)
  const [page, setPage] = useState(1)
  const [gradeLevel, setGradeLevel] = useState<number | null>(null)
  const [subjectFilter, setSubjectFilter] = useState<SearchOption | null>(null)
  const [toEdit, setToEdit] = useState<GradeComponent | null>(null)
  const [toDelete, setToDelete] = useState<GradeComponent | null>(null)
  const canManage = isAdmin || can('grades.manage')
  const query = useQuery({
    queryKey: ['grade-components', page, gradeLevel, subjectFilter?.value],
    queryFn: () =>
      GradesApi.list({
        page,
        page_size: 25,
        grade_level: gradeLevel ?? undefined,
        subject_id: subjectFilter?.value,
      }),
  })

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
    { key: 'subject', header: 'المادة', render: (g) => subjectNameWithGrade(g.subject_id) },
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
      <div className="card" style={{ marginBottom: 12 }}>
        <div className="card__body" style={{ display: 'flex', gap: 10, alignItems: 'end', flexWrap: 'wrap' }}>
          <div style={{ width: 220 }}>
            <Field label="المستوى الدراسي">
              <select
                className="input"
                value={gradeLevel ?? ''}
                onChange={(event) => {
                  setGradeLevel(event.target.value ? Number(event.target.value) : null)
                  setSubjectFilter(null)
                  setPage(1)
                }}
              >
                <option value="">كل الصفوف</option>
                {GRADE_LEVELS.map((level) => (
                  <option key={level} value={level}>{gradeLevelLabel(level)}</option>
                ))}
              </select>
            </Field>
          </div>
          <div style={{ width: 240 }}>
            <Field label="المادة الدراسية">
              <SearchSelect
                value={subjectFilter}
                onChange={(value) => {
                  setSubjectFilter(value)
                  setPage(1)
                }}
                loadOptions={(query, pickerPage) => loadGradingSubjectOptions(query, pickerPage, gradeLevel ?? undefined)}
                placeholder="كل المواد"
              />
            </Field>
          </div>
        </div>
      </div>
      <div className="card">
        <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(g) => g.grade_id} isLoading={query.isLoading} emptyTitle="لا توجد مكوّنات تقييم بعد" emptyHint="مثال: امتحان نصفي، مشاركة صفية، واجبات" />
        {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}
      </div>

      {showCreate && <ComponentFormDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && (
        <ComponentFormDrawer
          component={toEdit}
          initialSubjectLabel={subjectNameWithGrade(toEdit.subject_id)}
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
        <SearchSelect value={subject} onChange={setSubject} loadOptions={loadGradingSubjectOptions} placeholder="اختر المادة" />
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
  const { can, isAdmin, me } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { studentName, gradeComponentName } = useDirectory()
  const [page, setPage] = useState(1)
  const [academicYear, setAcademicYear] = useState<SearchOption | null>(null)
  const [semester, setSemester] = useState<'' | '1' | '2'>('')
  const [gradeLevel, setGradeLevel] = useState<number | null>(null)
  const [classFilter, setClassFilter] = useState<SearchOption | null>(null)
  const [subjectFilter, setSubjectFilter] = useState<SearchOption | null>(null)
  const [showCreate, setShowCreate] = useState(false)
  const [toEdit, setToEdit] = useState<StudentGrade | null>(null)
  const [toDelete, setToDelete] = useState<StudentGrade | null>(null)
  const canManage = isAdmin || can('student_grades.manage')
  const canReadAttachments = me?.role.name !== 'Guardian' && (isAdmin || can('attachments.read'))
  const query = useQuery({
    queryKey: ['student-grades', page, academicYear?.value, semester, gradeLevel, classFilter?.value, subjectFilter?.value],
    queryFn: () =>
      StudentGradesApi.list({
        page,
        page_size: 25,
        academic_year_id: academicYear?.value,
        semester: semester ? Number(semester) : undefined,
        grade_level: gradeLevel ?? undefined,
        class_id: classFilter?.value,
        subject_id: subjectFilter?.value,
      }),
  })
  const attachmentsQuery = useQuery({
    queryKey: ['student-grade-attachments'],
    queryFn: () => AttachmentsApi.list('student_grades'),
    enabled: canReadAttachments,
  })
  const attachmentsByGrade = new Map(
    [...(attachmentsQuery.data ?? [])]
      .reverse()
      .map((attachment) => [attachment.foreign_key_id, attachment]),
  )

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
      key: 'attachment',
      header: 'المرفق',
      render: (g) => {
        const attachment = attachmentsByGrade.get(g.student_grade_id)
        if (!canReadAttachments) return <span className="muted">—</span>
        if (attachmentsQuery.isLoading) return <span className="spinner" />
        if (attachmentsQuery.isError) return <span className="text-danger">تعذّر تحميل الملف</span>
        return attachment ? <AttachmentDownloadButton attachment={attachment} /> : <span className="muted">لا يوجد ملف</span>
      },
    },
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
      <div className="card" style={{ marginBottom: 12 }}>
        <div className="card__body" style={{ display: 'flex', gap: 10, alignItems: 'end', flexWrap: 'wrap' }}>
          <div style={{ width: 220 }}>
            <Field label="العام الدراسي">
              <SearchSelect
                value={academicYear}
                onChange={(value) => {
                  setAcademicYear(value)
                  setPage(1)
                }}
                loadOptions={loadAcademicYearOptions}
                placeholder="كل الأعوام"
              />
            </Field>
          </div>
          <div style={{ width: 160 }}>
            <Field label="الفصل الدراسي">
              <select
                className="input"
                value={semester}
                onChange={(event) => {
                  setSemester(event.target.value as '' | '1' | '2')
                  setPage(1)
                }}
              >
                <option value="">كل الفصول</option>
                <option value="1">الفصل الأول</option>
                <option value="2">الفصل الثاني</option>
              </select>
            </Field>
          </div>
          <div style={{ width: 220 }}>
            <Field label="المستوى الدراسي">
              <select
                className="input"
                value={gradeLevel ?? ''}
                onChange={(event) => {
                  setGradeLevel(event.target.value ? Number(event.target.value) : null)
                  setClassFilter(null)
                  setSubjectFilter(null)
                  setPage(1)
                }}
              >
                <option value="">كل الصفوف</option>
                {GRADE_LEVELS.map((level) => (
                  <option key={level} value={level}>{gradeLevelLabel(level)}</option>
                ))}
              </select>
            </Field>
          </div>
          <div style={{ width: 220 }}>
            <Field label="الفصل">
              <SearchSelect
                value={classFilter}
                onChange={(value) => {
                  setClassFilter(value)
                  setPage(1)
                }}
                loadOptions={(query, pickerPage) => loadClassOptions(query, pickerPage, gradeLevel ?? undefined)}
                placeholder="كل الفصول"
              />
            </Field>
          </div>
          <div style={{ width: 240 }}>
            <Field label="المادة الدراسية">
              <SearchSelect
                value={subjectFilter}
                onChange={(value) => {
                  setSubjectFilter(value)
                  setPage(1)
                }}
                loadOptions={(query, pickerPage) => loadGradingSubjectOptions(query, pickerPage, gradeLevel ?? undefined)}
                placeholder="كل المواد"
              />
            </Field>
          </div>
        </div>
      </div>
      <div className="page__actions" style={{ marginBottom: 12 }}>
        {canManage && (
          <button className="btn btn--primary btn--sm" onClick={() => setShowCreate(true)}>
            <Icon name="plus" width={14} height={14} />
            رصد درجة
          </button>
        )}
      </div>
      <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(g) => g.student_grade_id} isLoading={query.isLoading} emptyTitle="لا توجد درجات مرصودة بعد" />
      {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}

      {showCreate && <EntryFormDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && (
        <EntryFormDrawer
          entry={toEdit}
          existingAttachment={attachmentsByGrade.get(toEdit.student_grade_id)}
          onClose={() => setToEdit(null)}
        />
      )}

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

function EntryFormDrawer({
  entry,
  existingAttachment,
  onClose,
}: {
  entry?: StudentGrade
  existingAttachment?: Attachment
  onClose: () => void
}) {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { studentName, gradeComponentName } = useDirectory()
  const isEdit = Boolean(entry)
  const canUploadAttachment = isAdmin || can('attachments.manage')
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
  const [attachment, setAttachment] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: async () => {
      if (isEdit) {
        await StudentGradesApi.update(entry!.student_grade_id, { value, semester })
        if (!attachment) return false
        await AttachmentsApi.upload('student_grades', entry!.student_grade_id, attachment)
        if (existingAttachment) {
          try {
            await AttachmentsApi.remove(existingAttachment.attachment_id)
          } catch {
            return true
          }
        }
        return false
      }

      const created = await StudentGradesApi.create({
        student_id: student!.value,
        grade_id: component!.value,
        academic_year_id: year!.value,
        semester,
        value,
      })
      if (!attachment) return false
      try {
        await AttachmentsApi.upload('student_grades', created.student_grade_id, attachment)
      } catch (uploadError) {
        try {
          await StudentGradesApi.remove(created.student_grade_id)
        } catch {
          throw new Error('تم إنشاء الدرجة، لكن تعذّر رفع مرفقها أو التراجع عن إنشائها. يرجى مراجعة سجل الدرجات.')
        }
        throw uploadError
      }
      return false
    },
    onSuccess: (cleanupFailed) => {
      queryClient.invalidateQueries({ queryKey: ['student-grades'] })
      queryClient.invalidateQueries({ queryKey: ['student-grade-attachments'] })
      push(isEdit ? 'تم تحديث الدرجة' : 'تم رصد الدرجة بنجاح', 'success')
      if (cleanupFailed) push('تم رفع المرفق الجديد، لكن تعذّر حذف النسخة السابقة.')
      onClose()
    },
    onError: (err) => {
      queryClient.invalidateQueries({ queryKey: ['student-grades'] })
      queryClient.invalidateQueries({ queryKey: ['student-grade-attachments'] })
      const apiError = extractApiError(err)
      setError(apiError.statusCode === 0 && err instanceof Error ? err.message : apiError.message)
    },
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
      {canUploadAttachment && (
        <Field
          label={isEdit ? (existingAttachment ? 'استبدال مرفق الدرجة (اختياري)' : 'إضافة مرفق للدرجة (اختياري)') : 'مرفق الدرجة (اختياري)'}
          hint={existingAttachment ? `الملف الحالي: ${existingAttachment.original_name}` : 'PDF أو صورة بصيغة JPG أو PNG أو GIF أو WEBP'}
        >
          <input
            className="input"
            type="file"
            accept=".pdf,.jpg,.jpeg,.png,.gif,.webp"
            onChange={(event) => setAttachment(event.target.files?.[0] ?? null)}
          />
        </Field>
      )}
    </Drawer>
  )
}

function ExamsTab() {
  const { can, isAdmin, me } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { gradeComponentName } = useDirectory()
  const [page, setPage] = useState(1)
  const [academicYear, setAcademicYear] = useState<SearchOption | null>(null)
  const [semester, setSemester] = useState<'' | '1' | '2'>('')
  const [gradeLevel, setGradeLevel] = useState<number | null>(null)
  const [classFilter, setClassFilter] = useState<SearchOption | null>(null)
  const [showCreate, setShowCreate] = useState(false)
  const [toEdit, setToEdit] = useState<Exam | null>(null)
  const [toDelete, setToDelete] = useState<Exam | null>(null)
  const canManage = isAdmin || can('exams.manage')
  const canReadPapers = me?.role.name !== 'Guardian' && (isAdmin || can('attachments.read'))
  const query = useQuery({
    queryKey: ['exams', page, academicYear?.value, semester, gradeLevel, classFilter?.value],
    queryFn: () =>
      ExamsApi.list({
        page,
        page_size: 25,
        academic_year_id: academicYear?.value,
        semester: semester ? Number(semester) : undefined,
        grade_level: gradeLevel ?? undefined,
        class_id: classFilter?.value,
      }),
  })
  const papersQuery = useQuery({
    queryKey: ['exam-attachments'],
    queryFn: () => AttachmentsApi.list('exams'),
    enabled: canReadPapers,
  })

  const papersByExam = new Map(
    [...(papersQuery.data ?? [])]
      .reverse()
      .map((attachment) => [attachment.foreign_key_id, attachment]),
  )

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
      key: 'paper',
      header: 'ورقة الامتحان',
      render: (e) => {
        const paper = papersByExam.get(e.exam_id)
        if (!canReadPapers) return <span className="muted">—</span>
        if (papersQuery.isLoading) return <span className="spinner" />
        if (papersQuery.isError) return <span className="text-danger">تعذّر تحميل الملف</span>
        if (!paper) return <span className="muted">لا يوجد ملف</span>
        return <AttachmentDownloadButton attachment={paper} />
      },
    },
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
      <div className="card" style={{ marginBottom: 12 }}>
        <div className="card__body" style={{ display: 'flex', gap: 10, alignItems: 'end', flexWrap: 'wrap' }}>
          <div style={{ width: 220 }}>
            <Field label="العام الدراسي">
              <SearchSelect
                value={academicYear}
                onChange={(value) => {
                  setAcademicYear(value)
                  setPage(1)
                }}
                loadOptions={loadAcademicYearOptions}
                placeholder="كل الأعوام"
              />
            </Field>
          </div>
          <div style={{ width: 160 }}>
            <Field label="الفصل الدراسي">
              <select
                className="input"
                value={semester}
                onChange={(event) => {
                  setSemester(event.target.value as '' | '1' | '2')
                  setPage(1)
                }}
              >
                <option value="">كل الفصول</option>
                <option value="1">الفصل الأول</option>
                <option value="2">الفصل الثاني</option>
              </select>
            </Field>
          </div>
          <div style={{ width: 220 }}>
            <Field label="المستوى الدراسي">
              <select
                className="input"
                value={gradeLevel ?? ''}
                onChange={(event) => {
                  setGradeLevel(event.target.value ? Number(event.target.value) : null)
                  setClassFilter(null)
                  setPage(1)
                }}
              >
                <option value="">كل الصفوف</option>
                {GRADE_LEVELS.map((level) => (
                  <option key={level} value={level}>{gradeLevelLabel(level)}</option>
                ))}
              </select>
            </Field>
          </div>
          <div style={{ width: 220 }}>
            <Field label="الفصل">
              <SearchSelect
                value={classFilter}
                onChange={(value) => {
                  setClassFilter(value)
                  setPage(1)
                }}
                loadOptions={(query, pickerPage) => loadClassOptions(query, pickerPage, gradeLevel ?? undefined)}
                placeholder="كل الفصول"
              />
            </Field>
          </div>
        </div>
      </div>
      <div className="page__actions" style={{ marginBottom: 12 }}>
        {canManage && (
          <button className="btn btn--primary btn--sm" onClick={() => setShowCreate(true)}>
            <Icon name="plus" width={14} height={14} />
            جدولة امتحان
          </button>
        )}
      </div>
      <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(e) => e.exam_id} isLoading={query.isLoading} emptyTitle="لا توجد امتحانات مجدولة بعد" />
      {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}

      {showCreate && <ExamFormDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && (
        <ExamFormDrawer
          exam={toEdit}
          existingPaper={papersByExam.get(toEdit.exam_id)}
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
  existingPaper,
  initialComponentLabel,
  onClose,
}: {
  exam?: Exam
  existingPaper?: Attachment
  initialComponentLabel?: string
  onClose: () => void
}) {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const isEdit = Boolean(exam)
  const canUploadPaper = isAdmin || can('attachments.manage')
  const [component, setComponent] = useState<SearchOption | null>(
    exam ? { value: exam.grade_id, label: initialComponentLabel ?? `#${exam.grade_id}` } : null,
  )
  const [year, setYear] = useState<SearchOption | null>(
    exam ? { value: exam.academic_year_id, label: `#${exam.academic_year_id}` } : null,
  )
  const [semester, setSemester] = useState<1 | 2>(exam?.semester ?? 1)
  const [date, setDate] = useState(exam?.date ?? todayIso())
  const [paper, setPaper] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: async () => {
      if (isEdit) {
        await ExamsApi.update(exam!.exam_id, { date, semester })
        if (!paper) return false

        await AttachmentsApi.upload('exams', exam!.exam_id, paper)
        if (existingPaper) {
          try {
            await AttachmentsApi.remove(existingPaper.attachment_id)
          } catch {
            return true
          }
        }
        return false
      }

      const createdExam = await ExamsApi.create({
        grade_id: component!.value,
        academic_year_id: year!.value,
        semester,
        date,
      })
      if (!paper) return false

      try {
        await AttachmentsApi.upload('exams', createdExam.exam_id, paper)
      } catch (uploadError) {
        try {
          await ExamsApi.remove(createdExam.exam_id)
        } catch {
          throw new Error('تم إنشاء الامتحان، لكن تعذّر رفع ورقته أو التراجع عن إنشائه. يرجى مراجعة سجل الامتحانات.')
        }
        throw uploadError
      }
      return false
    },
    onSuccess: (paperCleanupFailed) => {
      queryClient.invalidateQueries({ queryKey: ['exams'] })
      queryClient.invalidateQueries({ queryKey: ['exam-attachments'] })
      push(isEdit ? 'تم تحديث موعد الامتحان' : 'تمت جدولة الامتحان بنجاح', 'success')
      if (paperCleanupFailed) {
        push('تم رفع الورقة الجديدة، لكن تعذّر حذف النسخة السابقة.')
      }
      onClose()
    },
    onError: (err) => {
      queryClient.invalidateQueries({ queryKey: ['exams'] })
      queryClient.invalidateQueries({ queryKey: ['exam-attachments'] })
      const apiError = extractApiError(err)
      setError(apiError.statusCode === 0 && err instanceof Error ? err.message : apiError.message)
    },
  })

  const canSubmit = Boolean(component && year && date)

  return (
    <Drawer
      title={isEdit ? 'تعديل موعد امتحان' : 'جدولة امتحان'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" disabled={!canSubmit || mutation.isPending} onClick={() => mutation.mutate()}>
            {mutation.isPending ? (paper ? 'جارٍ الحفظ والرفع...' : 'جارٍ الحفظ...') : 'حفظ'}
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
      {canUploadPaper && (
        <Field
          label={isEdit ? (existingPaper ? 'استبدال ورقة الامتحان (اختياري)' : 'إضافة ورقة امتحان (اختياري)') : 'ورقة الامتحان (اختيارية)'}
          hint={
            existingPaper
              ? `الملف الحالي: ${existingPaper.original_name}`
              : 'PDF أو صورة بصيغة JPG أو PNG أو GIF أو WEBP'
          }
        >
          <input
            className="input"
            type="file"
            accept=".pdf,.jpg,.jpeg,.png,.gif,.webp"
            onChange={(event) => setPaper(event.target.files?.[0] ?? null)}
          />
        </Field>
      )}
    </Drawer>
  )
}
