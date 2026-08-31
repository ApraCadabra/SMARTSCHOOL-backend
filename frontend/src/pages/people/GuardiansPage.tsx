import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { GuardiansApi } from '@/api/endpoints'
import type { Guardian } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { DataTable, Pager, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'

export function GuardiansPage() {
  const { can, isAdmin } = useAuth()
  const [showCreate, setShowCreate] = useState(false)
  const [page, setPage] = useState(1)
  const query = useQuery({
    queryKey: ['guardians', page],
    queryFn: () => GuardiansApi.list({ page, page_size: 25 }),
  })

  const columns: Column<Guardian>[] = [
    { key: 'name', header: 'الاسم', render: (g) => <strong>{g.user?.name ?? `#${g.guardian_id}`}</strong> },
    { key: 'email', header: 'البريد الإلكتروني', render: (g) => g.user?.email ?? '—' },
    { key: 'phone', header: 'الهاتف', render: (g) => <span className="mono-num">{g.user?.phone_number ?? '—'}</span> },
  ]

  return (
    <div>
      <PageHeader
        title="أولياء الأمور"
        subtitle="إنشاء حسابات أولياء الأمور وملفاتهم في خطوة واحدة"
        actions={
          (isAdmin || can('guardians.manage')) && (
            <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" />
              إضافة ولي أمر
            </button>
          )
        }
      />

      <div className="card">
        <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(g) => g.guardian_id} isLoading={query.isLoading} emptyTitle="لا يوجد أولياء أمور مسجّلون بعد" emptyHint="أضف أول ولي أمر لإنشاء حسابه وملفه تلقائياً" />
        {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}
      </div>

      {showCreate && <GuardianFormDrawer onClose={() => setShowCreate(false)} />}
    </div>
  )
}

function GuardianFormDrawer({ onClose }: { onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [phone, setPhone] = useState('')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => GuardiansApi.createUser({ name, email, password, phone_number: phone || null }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['guardians'] })
      queryClient.invalidateQueries({ queryKey: ['users'] })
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
          <button className="btn btn--primary" onClick={() => mutation.mutate()} disabled={!name.trim() || !email.trim() || password.length < 8 || mutation.isPending}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="الاسم الكامل">
        <input className="input" value={name} onChange={(event) => setName(event.target.value)} />
      </Field>
      <Field label="البريد الإلكتروني">
        <input className="input" type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
      </Field>
      <Field label="كلمة المرور" hint="8 أحرف على الأقل">
        <input className="input" type="password" value={password} onChange={(event) => setPassword(event.target.value)} />
      </Field>
      <Field label="رقم الهاتف" hint="اختياري">
        <input className="input" value={phone} onChange={(event) => setPhone(event.target.value)} />
      </Field>
    </Drawer>
  )
}
