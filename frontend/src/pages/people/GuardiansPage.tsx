import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { GuardiansApi } from '@/api/endpoints'
import type { Guardian } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { DataTable, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { loadUserOptions } from '@/lib/pickers'

export function GuardiansPage() {
  const { can, isAdmin } = useAuth()
  const [showCreate, setShowCreate] = useState(false)
  const query = useQuery({ queryKey: ['guardians'], queryFn: () => GuardiansApi.list({ page_size: 100 }) })

  const columns: Column<Guardian>[] = [
    { key: 'name', header: 'الاسم', render: (g) => <strong>{g.user?.name ?? `#${g.guardian_id}`}</strong> },
    { key: 'email', header: 'البريد الإلكتروني', render: (g) => g.user?.email ?? '—' },
    { key: 'phone', header: 'الهاتف', render: (g) => <span className="mono-num">{g.user?.phone_number ?? '—'}</span> },
  ]

  return (
    <div>
      <PageHeader
        title="أولياء الأمور"
        subtitle="ربط حسابات المستخدمين بملفات أولياء الأمور"
        actions={
          (isAdmin || can('guardians.manage')) && (
            <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" />
              إضافة ولي أمر
            </button>
          )
        }
      />

      <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(g) => g.guardian_id} isLoading={query.isLoading} emptyTitle="لا يوجد أولياء أمور مسجّلون بعد" emptyHint="أضف مستخدماً بدور ولي الأمر من صفحة المستخدمين أولاً" />

      {showCreate && <GuardianFormDrawer onClose={() => setShowCreate(false)} />}
    </div>
  )
}

function GuardianFormDrawer({ onClose }: { onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [user, setUser] = useState<SearchOption | null>(null)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => GuardiansApi.create(user!.value),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['guardians'] })
      push('تمت إضافة ولي الأمر بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title="إضافة ولي أمر"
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
      <Field label="المستخدم" hint="يجب أن يملك المستخدم دور «ولي أمر» مسبقاً">
        <SearchSelect value={user} onChange={setUser} loadOptions={loadUserOptions} placeholder="ابحث عن المستخدم" />
      </Field>
    </Drawer>
  )
}
