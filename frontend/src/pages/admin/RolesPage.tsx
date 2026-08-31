import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { PermissionsApi, RolesApi } from '@/api/endpoints'
import type { Role } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon, type IconName } from '@/icons/Icon'
import { PERMISSION_GROUPS, roleDisplayName } from '@/lib/permissionLabels'

const DEFAULT_ROLE_COLOR = '#2E7D32'

export function RolesPage() {
  const { me, refreshMe } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [showCreate, setShowCreate] = useState(false)
  const [toRename, setToRename] = useState<Role | null>(null)
  const [toDelete, setToDelete] = useState<Role | null>(null)
  const [selectedRole, setSelectedRole] = useState<Role | null>(null)
  const [checked, setChecked] = useState<Set<number>>(new Set())

  const rolesQuery = useQuery({ queryKey: ['roles'], queryFn: () => RolesApi.list({ page_size: 50 }) })
  const permissionsQuery = useQuery({ queryKey: ['permissions'], queryFn: () => PermissionsApi.list({ page_size: 100 }) })
  const rolePermsQuery = useQuery({
    queryKey: ['role-permissions', selectedRole?.role_id],
    queryFn: () => RolesApi.permissions(selectedRole!.role_id),
    enabled: !!selectedRole,
  })

  const permissionIdByName = useMemo(() => {
    const map = new Map<string, number>()
    for (const p of permissionsQuery.data?.items ?? []) map.set(p.name, p.permission_id)
    return map
  }, [permissionsQuery.data])

  const savedIds = useMemo(
    () => new Set((rolePermsQuery.data ?? []).map((p) => p.permission_id)),
    [rolePermsQuery.data],
  )

  useEffect(() => {
    setChecked(new Set(savedIds))
  }, [savedIds])

  const isDirty = checked.size !== savedIds.size || [...checked].some((id) => !savedIds.has(id))
  const selectedRoleIsCurrentUsersRole = selectedRole?.role_id === me?.role.role_id

  const saveMutation = useMutation({
    mutationFn: () => RolesApi.replacePermissions(selectedRole!.role_id, Array.from(checked)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['role-permissions', selectedRole?.role_id] })
      push('تم تحديث صلاحيات الدور بنجاح', 'success')
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  function toggle(id: number) {
    if (selectedRoleIsCurrentUsersRole) return
    setChecked((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  function toggleGroup(groupIds: number[], enable: boolean) {
    if (selectedRoleIsCurrentUsersRole) return
    setChecked((prev) => {
      const next = new Set(prev)
      for (const id of groupIds) {
        if (enable) next.add(id)
        else next.delete(id)
      }
      return next
    })
  }

  const removeMutation = useMutation({
    mutationFn: (id: number) => RolesApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['roles'] })
      push('تم حذف الدور', 'success')
      setToDelete(null)
      setSelectedRole((prev) => (prev?.role_id === toDelete?.role_id ? null : prev))
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  return (
    <div>
      <PageHeader
        title="الأدوار والصلاحيات"
        subtitle="تحديد ما يستطيع كل دور وظيفي الوصول إليه داخل النظام"
        actions={
          <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
            <Icon name="plus" />
            إضافة دور جديد
          </button>
        }
      />

      <div className="form-grid" style={{ gridTemplateColumns: '260px 1fr', alignItems: 'flex-start' }}>
        <div className="card">
          <div className="card__header">
            <h2>الأدوار الوظيفية</h2>
          </div>
          <ul style={{ padding: 6 }}>
            {(rolesQuery.data?.items ?? []).map((role) => (
              <li key={role.role_id} style={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <button
                  className="sidebar__link"
                  style={{
                    color: selectedRole?.role_id === role.role_id ? role.color : 'var(--ink)',
                    background: selectedRole?.role_id === role.role_id ? `${role.color}1F` : 'transparent',
                    flex: 1,
                    minWidth: 0,
                    fontWeight: 600,
                    justifyContent: 'space-between',
                  }}
                  onClick={() => setSelectedRole(role)}
                >
                  <span style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Icon name="roles" style={{ color: role.color }} />
                    <span>
                      <span style={{ display: 'block' }}>{roleDisplayName(role.name)}</span>
                      <span style={{ display: 'block', fontSize: 11, opacity: 0.7, fontWeight: 500 }}>{role.name}</span>
                    </span>
                  </span>
                </button>
                <button className="icon-btn" title="تعديل الدور" onClick={() => setToRename(role)}>
                  <Icon name="edit" width={13} height={13} />
                </button>
                <button className="icon-btn" title="حذف الدور" onClick={() => setToDelete(role)}>
                  <Icon name="trash" width={13} height={13} className="text-danger" />
                </button>
              </li>
            ))}
          </ul>
        </div>

        {!selectedRole && (
          <div className="empty-state" style={{ paddingTop: 60 }}>
            <Icon name="roles" />
            <strong>اختر دوراً من القائمة</strong>
            <span>لعرض صلاحياته وتعديلها</span>
          </div>
        )}

        {selectedRole && (
          <div className="stack-sm">
            <div className="card__header" style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '14px 18px' }}>
              <div>
                <h2 style={{ fontSize: 16, color: selectedRole.color }}>
                  صلاحيات دور «{roleDisplayName(selectedRole.name)}»
                </h2>
                <p className="muted" style={{ fontSize: 12, marginTop: 3 }}>
                  {checked.size} من {permissionsQuery.data?.items.length ?? 37} صلاحية مُفعّلة
                  {isDirty && <span style={{ color: 'var(--accent)', fontWeight: 700 }}> · تغييرات غير محفوظة</span>}
                </p>
              </div>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                <button className="btn btn--ghost btn--sm" onClick={() => setToRename(selectedRole)}>
                  <span
                    aria-hidden="true"
                    style={{ width: 12, height: 12, borderRadius: '50%', background: selectedRole.color }}
                  />
                  تعديل اللون
                </button>
                <button className="btn btn--primary btn--sm" onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending || !isDirty || selectedRoleIsCurrentUsersRole}>
                  <Icon name="check" width={14} height={14} />
                  {saveMutation.isPending ? 'جارٍ الحفظ...' : 'حفظ الصلاحيات'}
                </button>
              </div>
            </div>

            {PERMISSION_GROUPS.map((group) => {
              const groupIds = group.items.map((i) => permissionIdByName.get(i.name)).filter((x): x is number => !!x)
              const enabledCount = groupIds.filter((id) => checked.has(id)).length
              const allEnabled = groupIds.length > 0 && enabledCount === groupIds.length
              return (
                <div className="card" key={group.label}>
                  <div className="card__header">
                    <h2 style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13.5 }}>
                      <Icon name={group.icon as IconName} width={16} height={16} style={{ color: 'var(--primary)' }} />
                      {group.label}
                      <span className="badge badge--neutral">
                        {enabledCount}/{groupIds.length}
                      </span>
                    </h2>
                    <button className="btn btn--ghost btn--sm" onClick={() => toggleGroup(groupIds, !allEnabled)} disabled={selectedRoleIsCurrentUsersRole}>
                      {allEnabled ? 'إلغاء تحديد الكل' : 'تحديد الكل'}
                    </button>
                  </div>
                  <div
                    className="card__body"
                    style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: '10px 16px' }}
                  >
                    {group.items.map((item) => {
                      const id = permissionIdByName.get(item.name)
                      if (!id) return null
                      return (
                        <label key={item.name} className="checkbox-row" style={{ alignItems: 'flex-start' }}>
                          <input type="checkbox" checked={checked.has(id)} onChange={() => toggle(id)} disabled={selectedRoleIsCurrentUsersRole} style={{ marginTop: 3 }} />
                          <span>
                            <span style={{ display: 'block', fontWeight: 600 }}>{item.label}</span>
                            {item.hint && (
                              <span className="muted" style={{ display: 'block', fontSize: 11.5 }}>
                                {item.hint}
                              </span>
                            )}
                          </span>
                        </label>
                      )
                    })}
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {showCreate && <RoleFormDrawer onClose={() => setShowCreate(false)} />}
      {toRename && (
        <RoleFormDrawer
          role={toRename}
          onUpdated={(role) => {
            setSelectedRole((current) => (current?.role_id === role.role_id ? role : current))
            if (role.role_id === me?.role.role_id) void refreshMe()
          }}
          onClose={() => setToRename(null)}
        />
      )}

      {toDelete && (
        <ConfirmDialog
          title="حذف الدور"
          message={`سيتم حذف دور «${roleDisplayName(toDelete.name)}» نهائياً. لن يكون هذا ممكناً إذا كان هناك مستخدمون مرتبطون بهذا الدور حالياً.`}
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toDelete.role_id)}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}

function RoleFormDrawer({
  role,
  onUpdated,
  onClose,
}: {
  role?: Role
  onUpdated?: (role: Role) => void
  onClose: () => void
}) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const isEdit = Boolean(role)
  const [name, setName] = useState(role?.name ?? '')
  const [color, setColor] = useState(role?.color ?? DEFAULT_ROLE_COLOR)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => (isEdit ? RolesApi.update(role!.role_id, { name, color }) : RolesApi.create({ name, color })),
    onSuccess: (updatedRole) => {
      queryClient.invalidateQueries({ queryKey: ['roles'] })
      onUpdated?.(updatedRole)
      push(isEdit ? 'تم تحديث الدور بنجاح' : 'تمت إضافة الدور بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title={isEdit ? 'تعديل الدور' : 'إضافة دور وظيفي'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" disabled={!name.trim() || mutation.isPending} onClick={() => mutation.mutate()}>
            حفظ
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="اسم الدور" hint="اسم تعريفي بالإنجليزية يُستخدم داخلياً، مثال: Librarian">
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field label="لون الدور" hint="يظهر هذا اللون بجانب حسابات المستخدمين التي تملك هذا الدور.">
        <input className="input" type="color" value={color} onChange={(e) => setColor(e.target.value)} style={{ height: 42, padding: 4 }} />
      </Field>
    </Drawer>
  )
}
