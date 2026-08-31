import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { TeachersApi } from '@/api/endpoints'
import type { Teacher } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { DataTable, Pager, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'

export function TeachersPage() {
  const { can, isAdmin } = useAuth()
  const [showCreate, setShowCreate] = useState(false)
  const [page, setPage] = useState(1)
  const query = useQuery({
    queryKey: ['teachers', page],
    queryFn: () => TeachersApi.list({ page, page_size: 25 }),
  })

  const columns: Column<Teacher>[] = [
    { key: 'name', header: 'الاسم', render: (t) => <strong>{t.user?.name ?? `#${t.teacher_id}`}</strong> },
    { key: 'email', header: 'البريد الإلكتروني', render: (t) => t.user?.email ?? '—' },
    { key: 'phone', header: 'الهاتف', render: (t) => <span className="mono-num">{t.user?.phone_number ?? '—'}</span> },
  ]

  return (
    <div>
      <PageHeader
        title="المعلمون"
        subtitle="إنشاء حسابات المعلمين وملفاتهم في خطوة واحدة"
        actions={
          (isAdmin || can('teachers.manage')) && (
            <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" />
              إضافة معلم
            </button>
          )
        }
      />

      <div className="card">
        <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(t) => t.teacher_id} isLoading={query.isLoading} emptyTitle="لا يوجد معلمون مسجّلون بعد" emptyHint="أضف أول معلم لإنشاء حسابه وملفه تلقائياً" />
        {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}
      </div>

      {showCreate && <TeacherFormDrawer onClose={() => setShowCreate(false)} />}
    </div>
  )
}

function TeacherFormDrawer({ onClose }: { onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [phone, setPhone] = useState('')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => TeachersApi.createUser({ name, email, password, phone_number: phone || null }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['teachers'] })
      queryClient.invalidateQueries({ queryKey: ['users'] })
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
