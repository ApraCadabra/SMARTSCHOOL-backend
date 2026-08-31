import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { SubjectsApi } from '@/api/endpoints'
import type { Subject } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { DataTable, Pager, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { gradeLevelLabel } from '@/lib/format'

const GRADE_LEVELS = Array.from({ length: 12 }, (_, index) => index + 1)

export function SubjectsPage() {
  const { can, isAdmin } = useAuth()
  const [showCreate, setShowCreate] = useState(false)
  const [page, setPage] = useState(1)
  const [gradeLevel, setGradeLevel] = useState<number | null>(null)
  const [toEdit, setToEdit] = useState<Subject | null>(null)
  const [toDelete, setToDelete] = useState<Subject | null>(null)
  const { push } = useToast()
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: ['subjects', page, gradeLevel],
    queryFn: () => SubjectsApi.list({ page, page_size: 25, grade_level: gradeLevel ?? undefined }),
  })

  const removeMutation = useMutation({
    mutationFn: (id: number) => SubjectsApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
      push('تم حذف المادة الدراسية', 'success')
      setToDelete(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const columns: Column<Subject>[] = [
    { key: 'name', header: 'المادة', render: (s) => <strong>{s.name}</strong> },
    { key: 'grade', header: 'الصف', render: (s) => gradeLevelLabel(s.grade_level) },
    { key: 'total', header: 'الدرجة الكلية', render: (s) => <span className="mono-num">{s.total_grade}</span> },
    { key: 'sessions', header: 'عدد الحصص أسبوعياً', render: (s) => s.number_of_sessions },
    {
      key: 'actions',
      header: '',
      width: '80px',
      render: (s) =>
        (isAdmin || can('subjects.manage')) && (
          <div style={{ display: 'flex', gap: 4 }}>
            <button className="icon-btn" onClick={() => setToEdit(s)}>
              <Icon name="edit" width={14} height={14} />
            </button>
            <button className="icon-btn" onClick={() => setToDelete(s)}>
              <Icon name="trash" width={14} height={14} className="text-danger" />
            </button>
          </div>
        ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="المواد الدراسية"
        subtitle="تعريف المواد ودرجاتها الكلية لكل مستوى دراسي"
        actions={
          (isAdmin || can('subjects.manage')) && (
            <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" />
              إضافة مادة
            </button>
          )
        }
      />

      <div className="card">
        <div className="table-toolbar">
          <select
            className="input"
            value={gradeLevel ?? ''}
            onChange={(event) => {
              setGradeLevel(event.target.value ? Number(event.target.value) : null)
              setPage(1)
            }}
          >
            <option value="">كل الصفوف</option>
            {GRADE_LEVELS.map((level) => (
              <option key={level} value={level}>{gradeLevelLabel(level)}</option>
            ))}
          </select>
        </div>
        <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(s) => s.subject_id} isLoading={query.isLoading} emptyTitle="لا توجد مواد دراسية بعد" />
        {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}
      </div>

      {showCreate && <SubjectFormDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && <SubjectFormDrawer subject={toEdit} onClose={() => setToEdit(null)} />}

      {toDelete && (
        <ConfirmDialog
          title="حذف المادة"
          message={`سيتم حذف مادة "${toDelete.name}".`}
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toDelete.subject_id)}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}

function SubjectFormDrawer({ subject, onClose }: { subject?: Subject; onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const isEdit = Boolean(subject)
  const [name, setName] = useState(subject?.name ?? '')
  const [gradeLevel, setGradeLevel] = useState(subject?.grade_level ?? 1)
  const [totalGrade, setTotalGrade] = useState(subject?.total_grade ?? 100)
  const [sessions, setSessions] = useState(subject?.number_of_sessions ?? 3)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => {
      const payload = { name, grade_level: gradeLevel, total_grade: totalGrade, number_of_sessions: sessions }
      return isEdit ? SubjectsApi.update(subject!.subject_id, payload) : SubjectsApi.create(payload)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
      push(isEdit ? 'تم تحديث المادة' : 'تمت إضافة المادة بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title={isEdit ? 'تعديل مادة دراسية' : 'إضافة مادة دراسية'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" onClick={() => mutation.mutate()} disabled={mutation.isPending || !name.trim()}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="اسم المادة">
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <div className="form-grid">
        <Field label="المستوى الدراسي">
          <input className="input" type="number" min={1} value={gradeLevel} onChange={(e) => setGradeLevel(Number(e.target.value))} />
        </Field>
        <Field label="عدد الحصص أسبوعياً">
          <input className="input" type="number" min={1} value={sessions} onChange={(e) => setSessions(Number(e.target.value))} />
        </Field>
      </div>
      <Field label="الدرجة الكلية للمادة">
        <input className="input" type="number" min={1} value={totalGrade} onChange={(e) => setTotalGrade(Number(e.target.value))} />
      </Field>
    </Drawer>
  )
}
