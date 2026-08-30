import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'

import { extractApiError } from '@/api/client'
import { TeachersApi } from '@/api/endpoints'
import type { Teacher } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { DataTable, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { loadUserOptions } from '@/lib/pickers'

export function TeachersPage() {
  const { can, isAdmin } = useAuth()
  const navigate = useNavigate()
  const [showCreate, setShowCreate] = useState(false)
  const query = useQuery({ queryKey: ['teachers'], queryFn: () => TeachersApi.list({ page_size: 100 }) })

  const columns: Column<Teacher>[] = [
    { key: 'name', header: 'الاسم', render: (t) => <strong>{t.user?.name ?? `#${t.teacher_id}`}</strong> },
    { key: 'email', header: 'البريد الإلكتروني', render: (t) => t.user?.email ?? '—' },
    { key: 'phone', header: 'الهاتف', render: (t) => <span className="mono-num">{t.user?.phone_number ?? '—'}</span> },
    {
      key: 'availability',
      header: '',
      width: '140px',
      render: () => (
        <span className="btn btn--ghost btn--sm">
          <Icon name="clock" width={14} height={14} />
          أوقات التوفّر
        </span>
      ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="المعلمون"
        subtitle="ربط حسابات المستخدمين بملفات المعلمين، وتحديد أوقات توفّرهم للتدريس"
        actions={
          (isAdmin || can('teachers.manage')) && (
            <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" />
              إضافة معلم
            </button>
          )
        }
      />

      <DataTable
        columns={columns}
        rows={query.data?.items ?? []}
        rowKey={(t) => t.teacher_id}
        isLoading={query.isLoading}
        emptyTitle="لا يوجد معلمون مسجّلون بعد"
        emptyHint="أضف مستخدماً بدور المعلم من صفحة المستخدمين أولاً"
        onRowClick={(t) => navigate(`/teachers/${t.teacher_id}`)}
      />

      {showCreate && <TeacherFormDrawer onClose={() => setShowCreate(false)} />}
    </div>
  )
}

function TeacherFormDrawer({ onClose }: { onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [user, setUser] = useState<SearchOption | null>(null)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => TeachersApi.create(user!.value),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['teachers'] })
      push('تمت إضافة المعلم بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title="إضافة معلم"
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" onClick={() => user && mutation.mutate()} disabled={!user || mutation.isPending}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="المستخدم" hint="يجب أن يملك المستخدم دور «معلم» مسبقاً">
        <SearchSelect value={user} onChange={setUser} loadOptions={loadUserOptions} placeholder="ابحث عن المستخدم" />
      </Field>
    </Drawer>
  )
}
