import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'

import { StudentsApi } from '@/api/endpoints'
import type { Student } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { VerifiedBadge } from '@/components/ui/Badge'
import { DataTable, Pager, type Column } from '@/components/ui/DataTable'
import { PageHeader } from '@/components/ui/PageHeader'
import { Icon } from '@/icons/Icon'
import { formatDate } from '@/lib/format'

import { StudentFormDrawer } from './StudentFormDrawer'

const GENDER_LABEL: Record<string, string> = { MALE: 'ذكر', FEMALE: 'أنثى' }

export function StudentsListPage() {
  const { can, isAdmin } = useAuth()
  const navigate = useNavigate()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [showCreate, setShowCreate] = useState(false)

  const { data, isLoading } = useQuery({
    queryKey: ['students', page, search],
    queryFn: () => StudentsApi.list({ page, page_size: 20, search: search || undefined }),
  })

  const columns: Column<Student>[] = [
    {
      key: 'name',
      header: 'اسم الطالب',
      render: (s) => <strong>{s.name}</strong>,
    },
    { key: 'gender', header: 'الجنس', render: (s) => GENDER_LABEL[s.gender] ?? s.gender },
    { key: 'dob', header: 'تاريخ الميلاد', render: (s) => <span className="mono-num">{formatDate(s.date_of_birth)}</span> },
    { key: 'address', header: 'العنوان', render: (s) => s.address || <span className="muted">—</span> },
    { key: 'status', header: 'الحالة', render: (s) => <VerifiedBadge verified={s.is_verified} /> },
  ]

  return (
    <div>
      <PageHeader
        title="الطلاب"
        subtitle="السجل الرقمي الموحّد لبيانات الطلاب"
        actions={
          (isAdmin || can('students.manage')) && (
            <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" />
              تسجيل طالب جديد
            </button>
          )
        }
      />

      <div className="card">
        <div className="table-toolbar">
          <input
            className="input"
            placeholder="ابحث بالاسم..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
          />
        </div>

        <DataTable
          columns={columns}
          rows={data?.items ?? []}
          rowKey={(s) => s.student_id}
          isLoading={isLoading}
          emptyTitle="لا يوجد طلاب مسجّلون بعد"
          emptyHint="ابدأ بتسجيل أول طالب أو استورد سجلات من ملف إكسل"
          onRowClick={(s) => navigate(`/students/${s.student_id}`)}
        />

        {data && <Pager meta={data.meta} onPageChange={setPage} />}
      </div>

      {showCreate && <StudentFormDrawer onClose={() => setShowCreate(false)} />}
    </div>
  )
}
