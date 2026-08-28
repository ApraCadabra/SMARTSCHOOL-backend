import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { SubjectsApi } from '@/api/endpoints'
import type { Subject } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { DataTable, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'

export function SubjectsPage() {
  const { can, isAdmin } = useAuth()
  const [showCreate, setShowCreate] = useState(false)
  const [toDelete, setToDelete] = useState<Subject | null>(null)
  const { push } = useToast()
  const queryClient = useQueryClient()

  const query = useQuery({ queryKey: ['subjects'], queryFn: () => SubjectsApi.list({ page_size: 100 }) })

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
    { key: 'grade', header: 'الصف', render: (s) => s.grade_level },
    { key: 'total', header: 'الدرجة الكلية', render: (s) => <span className="mono-num">{s.total_grade}</span> },
    { key: 'sessions', header: 'عدد الحصص أسبوعياً', render: (s) => s.number_of_sessions },
    {
      key: 'actions',
      header: '',
      width: '60px',
      render: (s) =>
        (isAdmin || can('subjects.manage')) && (
          <button className="icon-btn" onClick={() => setToDelete(s)}>
            <Icon name="trash" width={14} height={14} className="text-danger" />
          </button>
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

      <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(s) => s.subject_id} isLoading={query.isLoading} emptyTitle="لا توجد مواد دراسية بعد" />

      {showCreate && <SubjectFormDrawer onClose={() => setShowCreate(false)} />}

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

function SubjectFormDrawer({ onClose }: { onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [gradeLevel, setGradeLevel] = useState(1)
  const [totalGrade, setTotalGrade] = useState(100)
  const [sessions, setSessions] = useState(3)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () =>
      SubjectsApi.create({ name, grade_level: gradeLevel, total_grade: totalGrade, number_of_sessions: sessions }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
      push('تمت إضافة المادة بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title="إضافة مادة دراسية"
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
