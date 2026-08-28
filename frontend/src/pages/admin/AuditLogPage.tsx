import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import { AuditLogsApi } from '@/api/endpoints'
import type { AuditLog } from '@/api/types'
import { DataTable, Pager, type Column } from '@/components/ui/DataTable'
import { PageHeader } from '@/components/ui/PageHeader'
import { formatDateTime } from '@/lib/format'
import { auditActionLabel } from '@/lib/permissionLabels'
import { useDirectory } from '@/lib/useDirectory'

const TABLE_LABELS: Record<string, string> = {
  students: 'طالب',
  guardians: 'ولي أمر',
  teachers: 'معلم',
  users: 'مستخدم',
  roles: 'دور وظيفي',
  permissions: 'صلاحية',
  academic_years: 'عام دراسي',
  classes: 'فصل دراسي',
  subjects: 'مادة دراسية',
  class_subjects: 'ربط مادة',
  enrollments: 'تسجيل طالب',
  attendance_exceptions: 'حالة حضور',
  homework: 'واجب',
  grades: 'مكوّن تقييم',
  student_grades: 'درجة طالب',
  exams: 'امتحان',
  days: 'يوم دوام',
  sessions: 'حصة زمنية',
  timetables: 'حصة جدول',
  attachments: 'مرفق',
}

export function AuditLogPage() {
  const [page, setPage] = useState(1)
  const { userName } = useDirectory()
  const query = useQuery({ queryKey: ['audit-logs', page], queryFn: () => AuditLogsApi.list({ page, page_size: 25 }) })

  const columns: Column<AuditLog>[] = [
    { key: 'time', header: 'التوقيت', render: (l) => <span className="mono-num">{formatDateTime(l.created_at)}</span> },
    { key: 'action', header: 'الإجراء', render: (l) => <strong>{auditActionLabel(l.action)}</strong> },
    {
      key: 'table',
      header: 'العنصر',
      render: (l) =>
        l.table_name ? (
          <span>
            {TABLE_LABELS[l.table_name] ?? l.table_name} <span className="muted mono-num">#{l.foreign_key_id}</span>
          </span>
        ) : (
          '—'
        ),
    },
    { key: 'user', header: 'المستخدم', render: (l) => (l.user_id ? userName(l.user_id) : <span className="muted">النظام</span>) },
  ]

  return (
    <div>
      <PageHeader title="سجل النشاط" subtitle="سجل تدقيق كامل لجميع العمليات الحساسة ومحاولات الدخول الفاشلة" />

      <div className="card">
        <DataTable columns={columns} rows={query.data?.items ?? []} rowKey={(l) => l.audit_log_id} isLoading={query.isLoading} emptyTitle="لا توجد أحداث مسجّلة بعد" />
        {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}
      </div>
    </div>
  )
}
