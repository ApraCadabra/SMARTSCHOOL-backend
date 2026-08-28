import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { RolesApi, UsersApi } from '@/api/endpoints'
import type { Role, User } from '@/api/types'
import { Badge, DeletedBadge } from '@/components/ui/Badge'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { DataTable, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { roleDisplayName } from '@/lib/permissionLabels'

const ROLE_BADGE_TONE: Record<string, 'success' | 'info' | 'accent' | 'neutral'> = {
  Admin: 'success',
  Secretary: 'info',
  Teacher: 'accent',
  Guardian: 'neutral',
}

export function UsersPage() {
  const [showCreate, setShowCreate] = useState(false)
  const [toDelete, setToDelete] = useState<User | null>(null)
  const [search, setSearch] = useState('')
  const { push } = useToast()
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: ['users', search],
    queryFn: () => UsersApi.list({ page_size: 100, search: search || undefined }),
  })
  const rolesQuery = useQuery({ queryKey: ['roles'], queryFn: () => RolesApi.list({ page_size: 50 }) })
  const roleOf = (id: number) => rolesQuery.data?.items?.find((r) => r.role_id === id)

  const removeMutation = useMutation({
    mutationFn: (id: number) => UsersApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      push('تم حذف المستخدم', 'success')
      setToDelete(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const columns: Column<User>[] = [
    { key: 'name', header: 'الاسم', render: (u) => <strong>{u.name}</strong> },
    { key: 'email', header: 'البريد الإلكتروني', render: (u) => u.email },
    {
      key: 'role',
      header: 'الدور الوظيفي',
      render: (u) => {
        const role = roleOf(u.role_id)
        return role ? (
          <Badge tone={ROLE_BADGE_TONE[role.name] ?? 'neutral'}>{roleDisplayName(role.name)}</Badge>
        ) : (
          <span className="muted">—</span>
        )
      },
    },
    { key: 'phone', header: 'الهاتف', render: (u) => <span className="mono-num">{u.phone_number ?? '—'}</span> },
    { key: 'status', header: 'الحالة', render: (u) => <DeletedBadge deletedAt={u.deleted_at} /> },
    {
      key: 'actions',
      header: '',
      width: '60px',
      render: (u) =>
        !u.deleted_at && (
          <button className="icon-btn" onClick={() => setToDelete(u)}>
            <Icon name="trash" width={14} height={14} className="text-danger" />
          </button>
        ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="المستخدمون"
        subtitle="حسابات الدخول لجميع الأدوار — الإدارة، السكرتارية، المعلمين وأولياء الأمور"
        actions={
          <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
            <Icon name="plus" />
            إضافة مستخدم
          </button>
        }
      />

      <div className="card">
        <div className="table-toolbar">
          <input className="input" placeholder="ابحث بالاسم أو البريد الإلكتروني..." value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <DataTable
          columns={columns}
          rows={query.data?.items ?? []}
          rowKey={(u) => u.user_id}
          isLoading={query.isLoading}
          emptyTitle="لا يوجد مستخدمون بعد"
        />
      </div>

      {showCreate && <UserFormDrawer roles={rolesQuery.data?.items ?? []} onClose={() => setShowCreate(false)} />}

      {toDelete && (
        <ConfirmDialog
          title="حذف المستخدم"
          message={`سيتم إلغاء تفعيل حساب "${toDelete.name}".`}
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toDelete.user_id)}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}

function UserFormDrawer({ roles, onClose }: { roles: Role[]; onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [phone, setPhone] = useState('')
  const [roleId, setRoleId] = useState<number | ''>('')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () =>
      UsersApi.create({ name, email, password, role_id: Number(roleId), phone_number: phone || null }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      push('تمت إضافة المستخدم بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title="إضافة مستخدم"
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button
            className="btn btn--primary"
            disabled={!name.trim() || !email.trim() || password.length < 8 || !roleId || mutation.isPending}
            onClick={() => mutation.mutate()}
          >
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="الاسم الكامل">
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field label="البريد الإلكتروني">
        <input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
      </Field>
      <Field label="كلمة المرور" hint="8 أحرف على الأقل">
        <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
      </Field>
      <Field label="الدور الوظيفي">
        <select className="input" value={roleId} onChange={(e) => setRoleId(Number(e.target.value))}>
          <option value="">اختر الدور</option>
          {roles.map((r) => (
            <option key={r.role_id} value={r.role_id}>
              {roleDisplayName(r.name)}
            </option>
          ))}
        </select>
      </Field>
      <Field label="رقم الهاتف" hint="اختياري">
        <input className="input" value={phone} onChange={(e) => setPhone(e.target.value)} />
      </Field>
    </Drawer>
  )
}
