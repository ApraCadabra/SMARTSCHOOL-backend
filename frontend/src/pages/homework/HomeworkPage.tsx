import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { HomeworkApi, StudentHomeworkApi } from '@/api/endpoints'
import type { Homework } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { Badge } from '@/components/ui/Badge'
import { DataTable, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { formatDate, todayIso } from '@/lib/format'
import { loadClassSubjectOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'

export function HomeworkPage() {
  const { can, isAdmin } = useAuth()
  const [showCreate, setShowCreate] = useState(false)
  const [expanded, setExpanded] = useState<number | null>(null)
  const query = useQuery({ queryKey: ['homework'], queryFn: () => HomeworkApi.list({ page_size: 50 }) })

  const columns: Column<Homework>[] = [
    { key: 'details', header: 'الواجب', render: (h) => <strong>{h.details}</strong> },
    { key: 'date', header: 'تاريخ التسليم', render: (h) => <span className="mono-num">{formatDate(h.date)}</span> },
    { key: 'semester', header: 'الفصل الدراسي', render: (h) => <Badge tone="neutral">الفصل {h.semester}</Badge> },
    {
      key: 'expand',
      header: '',
      width: '50px',
      render: (h) => (
        <button className="icon-btn" onClick={(e) => { e.stopPropagation(); setExpanded(expanded === h.homework_id ? null : h.homework_id) }}>
          <Icon name="chevron-down" width={14} height={14} style={{ transform: expanded === h.homework_id ? 'rotate(180deg)' : undefined }} />
        </button>
      ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="الواجبات المنزلية"
        subtitle="متابعة الواجبات وحالة إنجازها لكل طالب"
        actions={
          (isAdmin || can('homework.manage')) && (
            <button className="btn btn--primary" onClick={() => setShowCreate(true)}>
              <Icon name="plus" />
              إضافة واجب
            </button>
          )
        }
      />

      <DataTable
        columns={columns}
        rows={query.data?.items ?? []}
        rowKey={(h) => h.homework_id}
        isLoading={query.isLoading}
        emptyTitle="لا توجد واجبات مسجّلة بعد"
        onRowClick={(h) => setExpanded(expanded === h.homework_id ? null : h.homework_id)}
      />

      {expanded !== null && <HomeworkCompletion homeworkId={expanded} />}

      {showCreate && <HomeworkFormDrawer onClose={() => setShowCreate(false)} />}
    </div>
  )
}

function HomeworkCompletion({ homeworkId }: { homeworkId: number }) {
  const { can, isAdmin } = useAuth()
  const queryClient = useQueryClient()
  const { studentName } = useDirectory()
  const query = useQuery({ queryKey: ['homework-students', homeworkId], queryFn: () => HomeworkApi.students(homeworkId) })

  const toggleMutation = useMutation({
    mutationFn: ({ studentId, done }: { studentId: number; done: boolean }) =>
      StudentHomeworkApi.setCompleted(homeworkId, studentId, done),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['homework-students', homeworkId] }),
  })

  const canManage = isAdmin || can('homework.manage')

  return (
    <div className="card" style={{ marginTop: 12 }}>
      <div className="card__header">
        <h2>حالة الإنجاز</h2>
      </div>
      <div className="card__body">
        {query.data?.length === 0 && <p className="muted">لا يوجد طلاب مرتبطون بهذا الواجب.</p>}
        <ul className="stack-sm">
          {query.data?.map((sh) => (
            <li key={sh.student_id} className="flex-between" style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
              <span>{studentName(sh.student_id)}</span>
              <button
                className="btn btn--sm"
                disabled={!canManage || toggleMutation.isPending}
                onClick={() => toggleMutation.mutate({ studentId: sh.student_id, done: !sh.is_completed })}
                style={
                  sh.is_completed
                    ? { background: 'var(--success-soft)', color: 'var(--success)' }
                    : { background: 'var(--surface-sunken)', color: 'var(--ink-soft)' }
                }
              >
                {sh.is_completed ? 'منجَز' : 'غير منجَز'}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

function HomeworkFormDrawer({ onClose }: { onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [classSubject, setClassSubject] = useState<SearchOption | null>(null)
  const [details, setDetails] = useState('')
  const [semester, setSemester] = useState<1 | 2>(1)
  const [date, setDate] = useState(todayIso())
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () =>
      HomeworkApi.create({ class_subject_id: classSubject!.value, details, semester, date }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['homework'] })
      push('تمت إضافة الواجب بنجاح', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title="إضافة واجب"
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button
            className="btn btn--primary"
            disabled={!classSubject || !details.trim() || mutation.isPending}
            onClick={() => mutation.mutate()}
          >
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="الفصل والمادة">
        <SearchSelect value={classSubject} onChange={setClassSubject} loadOptions={loadClassSubjectOptions} placeholder="اختر الفصل والمادة" />
      </Field>
      <Field label="تفاصيل الواجب">
        <textarea className="input" value={details} onChange={(e) => setDetails(e.target.value)} rows={4} />
      </Field>
      <div className="form-grid">
        <Field label="الفصل الدراسي">
          <select className="input" value={semester} onChange={(e) => setSemester(Number(e.target.value) as 1 | 2)}>
            <option value={1}>الأول</option>
            <option value={2}>الثاني</option>
          </select>
        </Field>
        <Field label="تاريخ التسليم">
          <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </Field>
      </div>
    </Drawer>
  )
}
