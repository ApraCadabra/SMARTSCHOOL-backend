import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'

import { extractApiError } from '@/api/client'
import { AcademicYearsApi, ClassesApi, ClassSubjectsApi, EnrollmentsApi } from '@/api/endpoints'
import type { SchoolClass } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { Badge } from '@/components/ui/Badge'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { DataTable, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { gradeLevelLabel } from '@/lib/format'
import { loadAcademicYearOptions, loadTeacherOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'

export function ClassesPage() {
  const { can, isAdmin } = useAuth()
  const navigate = useNavigate()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [showCreate, setShowCreate] = useState(false)
  const [search, setSearch] = useState('')
  const [toEdit, setToEdit] = useState<SchoolClass | null>(null)
  const [toDelete, setToDelete] = useState<SchoolClass | null>(null)
  const { teacherName } = useDirectory()

  // /classes has no server-side search parameter in the contract (unlike
  // /students, /subjects, ...) — filter client-side instead. Class lists are
  // inherently small (one row per section), so this is cheap and simpler
  // than expanding the API contract for a list that never needs real
  // pagination.
  const query = useQuery({ queryKey: ['classes'], queryFn: () => ClassesApi.list({ page_size: 100 }) })
  const filteredRows = useMemo(() => {
    const items = query.data?.items ?? []
    if (!search.trim()) return items
    const term = search.trim().toLowerCase()
    return items.filter((c) => c.name.toLowerCase().includes(term))
  }, [query.data, search])
  const yearsQuery = useQuery({ queryKey: ['academic-years'], queryFn: () => AcademicYearsApi.list({ page_size: 50 }) })
  const enrollmentsQuery = useQuery({
    queryKey: ['enrollments-all'],
    queryFn: () => EnrollmentsApi.list({ page_size: 200 }),
  })
  const classSubjectsQuery = useQuery({
    queryKey: ['class-subjects-all'],
    queryFn: () => ClassSubjectsApi.list({ page_size: 200 }),
  })

  const yearNameById = useMemo(
    () => new Map((yearsQuery.data?.items ?? []).map((y) => [y.academic_year_id, y.name])),
    [yearsQuery.data],
  )
  const studentCountByClass = useMemo(() => {
    const counts = new Map<number, number>()
    for (const e of enrollmentsQuery.data?.items ?? []) counts.set(e.class_id, (counts.get(e.class_id) ?? 0) + 1)
    return counts
  }, [enrollmentsQuery.data])
  const subjectCountByClass = useMemo(() => {
    const counts = new Map<number, number>()
    for (const cs of classSubjectsQuery.data?.items ?? []) counts.set(cs.class_id, (counts.get(cs.class_id) ?? 0) + 1)
    return counts
  }, [classSubjectsQuery.data])

  const removeMutation = useMutation({
    mutationFn: (id: number) => ClassesApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['classes'] })
      push('تم حذف الفصل', 'success')
      setToDelete(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const canManage = isAdmin || can('classes.manage')

  const columns: Column<SchoolClass>[] = [
    { key: 'name', header: 'الفصل', render: (c) => <strong>{c.name}</strong> },
    { key: 'grade', header: 'المستوى الدراسي', render: (c) => gradeLevelLabel(c.grade_level) },
    { key: 'year', header: 'العام الدراسي', render: (c) => yearNameById.get(c.academic_year_id) ?? '—' },
    { key: 'supervisor', header: 'المشرف', render: (c) => teacherName(c.supervisor_id) },
    {
      key: 'students',
      header: 'الطلاب',
      render: (c) => <Badge tone="info">{studentCountByClass.get(c.class_id) ?? 0}</Badge>,
    },
    {
      key: 'subjects',
      header: 'المواد',
      render: (c) => <Badge tone="neutral">{subjectCountByClass.get(c.class_id) ?? 0}</Badge>,
    },
    {
      key: 'actions',
      header: '',
      width: '95px',
      render: (c) => (
        <div style={{ display: 'flex', gap: 4, justifyContent: 'flex-end' }}>
          {canManage && (
            <>
              <button
                className="icon-btn"
                onClick={(e) => {
                  e.stopPropagation()
                  setToEdit(c)
                }}
              >
                <Icon name="edit" width={14} height={14} />
              </button>
              <button
                className="icon-btn"
                onClick={(e) => {
                  e.stopPropagation()
                  setToDelete(c)
                }}
              >
                <Icon name="trash" width={14} height={14} className="text-danger" />
              </button>
            </>
          )}
          <Icon name="chevron-start" width={14} height={14} className="muted" style={{ transform: 'rotate(180deg)' }} />
        </div>
      ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="الفصول الدراسية"
        subtitle="إدارة الفصول، المشرفين، وربط المواد بالمعلمين"
        actions={
          canManage && (
            <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" />
              إضافة فصل
            </button>
          )
        }
      />

      <div className="card">
        <div className="table-toolbar">
          <input className="input" placeholder="ابحث باسم الفصل..." value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <DataTable
          columns={columns}
          rows={filteredRows}
          rowKey={(c) => c.class_id}
          isLoading={query.isLoading}
          emptyTitle={search.trim() ? 'لا توجد فصول مطابقة للبحث' : 'لا توجد فصول دراسية بعد'}
          emptyHint={search.trim() ? undefined : 'أضف أول فصل دراسي للبدء في تسجيل الطلاب وربط المواد'}
          onRowClick={(c) => navigate(`/classes/${c.class_id}`)}
        />
      </div>

      {showCreate && <ClassFormDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && (
        <ClassFormDrawer
          classItem={toEdit}
          initialYearLabel={yearNameById.get(toEdit.academic_year_id)}
          initialSupervisorLabel={teacherName(toEdit.supervisor_id)}
          onClose={() => setToEdit(null)}
        />
      )}

      {toDelete && (
        <ConfirmDialog
          title="حذف الفصل الدراسي"
          message={`سيتم حذف فصل "${toDelete.name}" — تأكد من عدم وجود طلاب أو مواد نشطة مرتبطة به.`}
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toDelete.class_id)}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}

function ClassFormDrawer({
  classItem,
  initialYearLabel,
  initialSupervisorLabel,
  onClose,
}: {
  classItem?: SchoolClass
  initialYearLabel?: string
  initialSupervisorLabel?: string
  onClose: () => void
}) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const isEdit = Boolean(classItem)
  const [name, setName] = useState(classItem?.name ?? '')
  const [gradeLevel, setGradeLevel] = useState(classItem?.grade_level ?? 1)
  const [year, setYear] = useState<SearchOption | null>(
    classItem ? { value: classItem.academic_year_id, label: initialYearLabel ?? `#${classItem.academic_year_id}` } : null,
  )
  const [supervisor, setSupervisor] = useState<SearchOption | null>(
    classItem ? { value: classItem.supervisor_id, label: initialSupervisorLabel ?? `#${classItem.supervisor_id}` } : null,
  )
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => {
      const payload = {
        name,
        grade_level: gradeLevel,
        academic_year_id: year!.value,
        supervisor_id: supervisor!.value,
      }
      return isEdit ? ClassesApi.update(classItem!.class_id, payload) : ClassesApi.create(payload)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['classes'] })
      push(isEdit ? 'تم تحديث الفصل' : 'تمت إضافة الفصل بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  function onSubmit() {
    if (!year || !supervisor || !name.trim()) {
      setError('يجب إدخال اسم الفصل، العام الدراسي، والمشرف')
      return
    }
    setError(null)
    mutation.mutate()
  }

  return (
    <Drawer
      title={isEdit ? 'تعديل فصل دراسي' : 'إضافة فصل دراسي'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" onClick={onSubmit} disabled={mutation.isPending}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="اسم الفصل" hint="مثال: 5أ">
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field label="المستوى الدراسي">
        <input
          className="input"
          type="number"
          min={1}
          value={gradeLevel}
          onChange={(e) => setGradeLevel(Number(e.target.value))}
        />
      </Field>
      <Field label="العام الدراسي">
        <SearchSelect value={year} onChange={setYear} loadOptions={loadAcademicYearOptions} placeholder="اختر العام الدراسي" />
      </Field>
      <Field label="مشرف الفصل">
        <SearchSelect value={supervisor} onChange={setSupervisor} loadOptions={loadTeacherOptions} placeholder="اختر المعلم المشرف" />
      </Field>
    </Drawer>
  )
}
