import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { RolesApi, UsersApi } from '@/api/endpoints'
import type { Role, User } from '@/api/types'
import { Badge, DeletedBadge } from '@/components/ui/Badge'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { DataTable, Pager, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { roleDisplayName } from '@/lib/permissionLabels'
import { useAuth } from '@/auth/AuthContext'

const USERS_PAGE_SIZE = 25

export function UsersPage() {
  const { me } = useAuth()
  const [showCreate, setShowCreate] = useState(false)
  const [toEdit, setToEdit] = useState<User | null>(null)
  const [toDelete, setToDelete] = useState<User | null>(null)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const { push } = useToast()
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: ['users', page, search],
    queryFn: () => UsersApi.list({ page, page_size: USERS_PAGE_SIZE, search: search || undefined }),
  })
  const rolesQuery = useQuery({ queryKey: ['roles'], queryFn: () => RolesApi.list({ page_size: 50 }) })
  const roleOf = (id: number) => rolesQuery.data?.items?.find((r) => r.role_id === id)

  const removeMutation = useMutation({
    mutationFn: (id: number) => UsersApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      push('تم حذف المستخدم', 'success')
      setToDelete(null)
      if (query.data?.items.length === 1 && page > 1) setPage((current) => current - 1)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const restoreMutation = useMutation({
    mutationFn: (id: number) => UsersApi.restore(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      push('تم إعادة تفعيل المستخدم', 'success')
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
          <Badge color={role.color}>{roleDisplayName(role.name)}</Badge>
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
      width: '80px',
      render: (u) => (
        <div style={{ display: 'flex', gap: 4 }}>
          {u.deleted_at ? (
            <button
              className="icon-btn"
              title="إعادة تفعيل"
              disabled={restoreMutation.isPending}
              onClick={() => restoreMutation.mutate(u.user_id)}
            >
              <Icon name="restore" width={14} height={14} />
            </button>
          ) : (
            <>
              <button className="icon-btn" title="تعديل" onClick={() => setToEdit(u)}>
                <Icon name="edit" width={14} height={14} />
              </button>
              <button
                className="icon-btn"
                title={u.user_id === me?.user.user_id ? 'لا يمكنك حذف حسابك' : 'حذف'}
                disabled={u.user_id === me?.user.user_id}
                onClick={() => setToDelete(u)}
              >
                <Icon name="trash" width={14} height={14} className="text-danger" />
              </button>
            </>
          )}
        </div>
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
          <input
            className="input"
            placeholder="ابحث بالاسم أو البريد الإلكتروني..."
            value={search}
            onChange={(event) => {
              setSearch(event.target.value)
              setPage(1)
            }}
          />
        </div>
        <DataTable
          columns={columns}
          rows={query.data?.items ?? []}
          rowKey={(u) => u.user_id}
          isLoading={query.isLoading}
          emptyTitle="لا يوجد مستخدمون بعد"
        />
        {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}
      </div>

      {showCreate && <UserFormDrawer roles={rolesQuery.data?.items ?? []} onClose={() => setShowCreate(false)} />}

      {toEdit && (
        <UserFormDrawer
          roles={rolesQuery.data?.items ?? []}
          user={toEdit}
          onClose={() => setToEdit(null)}
        />
      )}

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

function UserFormDrawer({ roles, user, onClose }: { roles: Role[]; user?: User; onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const isEdit = Boolean(user)
  const [name, setName] = useState(user?.name ?? '')
  const [email, setEmail] = useState(user?.email ?? '')
  const [password, setPassword] = useState('')
  const [phone, setPhone] = useState(user?.phone_number ?? '')
  const [roleId, setRoleId] = useState<number | ''>(user?.role_id ?? '')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () =>
      isEdit
        ? UsersApi.update(user!.user_id, {
            name,
            email,
            role_id: Number(roleId),
            phone_number: phone || null,
          })
        : UsersApi.create({ name, email, password, role_id: Number(roleId), phone_number: phone || null }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      push(isEdit ? 'تم تحديث بيانات المستخدم' : 'تمت إضافة المستخدم بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title={isEdit ? 'تعديل مستخدم' : 'إضافة مستخدم'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button
            className="btn btn--primary"
            disabled={!name.trim() || !email.trim() || (!isEdit && password.length < 8) || !roleId || mutation.isPending}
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
      {!isEdit && (
        <Field label="كلمة المرور" hint="8 أحرف على الأقل">
          <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        </Field>
      )}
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
      {isEdit && (
        <p className="muted" style={{ fontSize: 12 }}>
          لتغيير كلمة مرور المستخدم، اطلب منه استخدام «تغيير كلمة المرور» من حسابه، أو تواصل مع الدعم الفني.
        </p>
      )}
    </Drawer>
  )
}
