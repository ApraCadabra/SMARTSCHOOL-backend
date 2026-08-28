import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { AcademicYearsApi } from '@/api/endpoints'
import type { AcademicYear } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { DataTable, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { formatDate } from '@/lib/format'

export function AcademicYearsPage() {
  const { can, isAdmin } = useAuth()
  const [showCreate, setShowCreate] = useState(false)
  const [toDelete, setToDelete] = useState<AcademicYear | null>(null)
  const { push } = useToast()
  const queryClient = useQueryClient()

  const query = useQuery({ queryKey: ['academic-years'], queryFn: () => AcademicYearsApi.list({ page_size: 50 }) })

  const removeMutation = useMutation({
    mutationFn: (id: number) => AcademicYearsApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['academic-years'] })
      push('تم حذف العام الدراسي', 'success')
      setToDelete(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const columns: Column<AcademicYear>[] = [
    { key: 'name', header: 'العام الدراسي', render: (y) => <strong>{y.name}</strong> },
    { key: 'start', header: 'البداية', render: (y) => <span className="mono-num">{formatDate(y.start_date)}</span> },
    { key: 'end', header: 'النهاية', render: (y) => <span className="mono-num">{formatDate(y.end_date)}</span> },
    {
      key: 'actions',
      header: '',
      width: '60px',
      render: (y) =>
        (isAdmin || can('academic_years.manage')) && (
          <button className="icon-btn" onClick={() => setToDelete(y)}>
            <Icon name="trash" width={14} height={14} className="text-danger" />
          </button>
        ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="الأعوام الدراسية"
        subtitle="تحديد الأعوام الدراسية التي يُبنى عليها الفصول والتقييمات"
        actions={
          (isAdmin || can('academic_years.manage')) && (
            <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" />
              إضافة عام دراسي
            </button>
          )
        }
      />

      <DataTable
        columns={columns}
        rows={query.data?.items ?? []}
        rowKey={(y) => y.academic_year_id}
        isLoading={query.isLoading}
        emptyTitle="لا توجد أعوام دراسية بعد"
      />

      {showCreate && <AcademicYearFormDrawer onClose={() => setShowCreate(false)} />}

      {toDelete && (
        <ConfirmDialog
          title="حذف العام الدراسي"
          message={`سيتم حذف "${toDelete.name}" — تأكد أنه لا يرتبط بفصول نشطة.`}
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toDelete.academic_year_id)}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}

function AcademicYearFormDrawer({ onClose }: { onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => AcademicYearsApi.create({ name, start_date: start, end_date: end }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['academic-years'] })
      push('تمت إضافة العام الدراسي', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title="إضافة عام دراسي"
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" onClick={() => mutation.mutate()} disabled={mutation.isPending}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="اسم العام الدراسي" hint="مثال: 2026/2027">
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <div className="form-grid">
        <Field label="تاريخ البداية">
          <input className="input" type="date" value={start} onChange={(e) => setStart(e.target.value)} />
        </Field>
        <Field label="تاريخ النهاية">
          <input className="input" type="date" value={end} onChange={(e) => setEnd(e.target.value)} />
        </Field>
      </div>
    </Drawer>
  )
}
