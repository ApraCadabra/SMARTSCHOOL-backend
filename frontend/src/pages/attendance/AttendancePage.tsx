import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { AcademicYearsApi, ClassesApi } from '@/api/endpoints'
import type { AttendanceStatus, StudentAttendanceStatusValue } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { todayIso } from '@/lib/format'
import { loadClassOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'

interface RowState {
  status: StudentAttendanceStatusValue
  reason: string
  arrival_time: string
}

const STATUS_OPTIONS: { value: StudentAttendanceStatusValue; label: string }[] = [
  { value: 'PRESENT', label: 'حاضر' },
  { value: 'ABSENT', label: 'غائب' },
  { value: 'LATE', label: 'متأخر' },
  { value: 'EXCUSED_ABSENCE', label: 'غياب بعذر' },
]

// Clamp a date into [min, max] (inclusive), all as YYYY-MM-DD strings.
function clampDate(value: string, min: string, max: string): string {
  if (value < min) return min
  if (value > max) return max
  return value
}

export function AttendancePage() {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { studentName } = useDirectory()
  const [klass, setKlass] = useState<SearchOption | null>(null)
  const [date, setDate] = useState(todayIso())
  const [rows, setRows] = useState<Record<number, RowState>>({})

  const canMark = isAdmin || can('attendance.mark') || can('attendance.override')

  const classDetailQuery = useQuery({
    queryKey: ['class-detail', klass?.value],
    queryFn: () => ClassesApi.get(klass!.value),
    enabled: !!klass,
  })
  const yearsQuery = useQuery({ queryKey: ['academic-years'], queryFn: () => AcademicYearsApi.list({ page_size: 50 }) })
  const academicYear = yearsQuery.data?.items.find((y) => y.academic_year_id === classDetailQuery.data?.academic_year_id)

  // The date field must stay within the selected class's academic year, and
  // never past today. Re-clamp whenever the class (and therefore its
  // academic year) changes, so picking a class never leaves the date on an
  // out-of-range value the backend will reject.
  useEffect(() => {
    if (!academicYear) return
    const maxDate = academicYear.end_date < todayIso() ? academicYear.end_date : todayIso()
    setDate((prev) => clampDate(prev, academicYear.start_date, maxDate))
  }, [academicYear])

  const query = useQuery({
    queryKey: ['class-attendance', klass?.value, date],
    queryFn: () => ClassesApi.attendance(klass!.value, date),
    enabled: !!klass && !!academicYear,
  })

  useEffect(() => {
    if (!query.data) return
    const next: Record<number, RowState> = {}
    for (const s of query.data.students) {
      next[s.student_id] = {
        status: s.status,
        reason: s.reason ?? '',
        arrival_time: s.arrival_time ?? '',
      }
    }
    setRows(next)
  }, [query.data])

  const submitMutation = useMutation({
    mutationFn: () => {
      const exceptions = Object.entries(rows)
        .filter(([, row]) => row.status !== 'PRESENT')
        .map(([studentId, row]) => ({
          student_id: Number(studentId),
          status: row.status as AttendanceStatus,
          reason: row.reason || null,
          arrival_time: row.status === 'LATE' ? row.arrival_time || null : null,
        }))
      return ClassesApi.submitAttendance(klass!.value, date, exceptions)
    },
    onSuccess: () => {
      push('تم حفظ سجل الحضور، وسيتم إشعار أولياء الأمور بالغياب', 'success')
      queryClient.invalidateQueries({ queryKey: ['class-attendance', klass?.value, date] })
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const presentCount = Object.values(rows).filter((r) => r.status === 'PRESENT').length
  const absentCount = Object.values(rows).filter((r) => r.status === 'ABSENT').length

  const dateBounds = academicYear
    ? { min: academicYear.start_date, max: academicYear.end_date < todayIso() ? academicYear.end_date : todayIso() }
    : { min: undefined, max: todayIso() }

  return (
    <div>
      <PageHeader title="الحضور والغياب" subtitle="جميع الطلاب حاضرون افتراضياً — اضغط لتعديل حالة أي طالب" />

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card__body" style={{ display: 'flex', gap: 16, alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div className="field" style={{ width: 260 }}>
            <label>الفصل الدراسي</label>
            <SearchSelect value={klass} onChange={setKlass} loadOptions={loadClassOptions} placeholder="اختر الفصل" />
          </div>
          <div className="field" style={{ width: 190 }}>
            <label>التاريخ</label>
            <input
              className="input"
              type="date"
              value={date}
              min={dateBounds.min}
              max={dateBounds.max}
              onChange={(e) => setDate(e.target.value)}
            />
            {academicYear && (
              <span className="hint">ضمن العام الدراسي {academicYear.name}</span>
            )}
          </div>
          {query.data && (
            <div style={{ display: 'flex', gap: 8, marginInlineStart: 'auto' }}>
              <span className="badge badge--success">{presentCount} حاضر</span>
              <span className="badge badge--danger">{absentCount} غائب</span>
            </div>
          )}
        </div>
      </div>

      {!klass && (
        <div className="empty-state">
          <Icon name="attendance" />
          <strong>اختر فصلاً لعرض كشف الحضور</strong>
        </div>
      )}

      {klass && (query.isLoading || classDetailQuery.isLoading) && (
        <div className="loading-row">
          <span className="spinner" />
        </div>
      )}

      {klass && !query.isLoading && query.isError && (
        <div className="banner banner--danger">
          <Icon name="alert" width={16} height={16} style={{ flexShrink: 0, marginTop: 2 }} />
          <span>
            {extractApiError(query.error).code === 'ATTENDANCE_DATE_OUTSIDE_ACADEMIC_YEAR'
              ? 'هذا التاريخ خارج نطاق العام الدراسي لهذا الفصل — اختر تاريخاً آخر.'
              : extractApiError(query.error).message}
          </span>
        </div>
      )}

      {klass && query.data && (
        <>
          <div className="attendance-grid">
            {query.data.students.map((s, i) => {
              const row = rows[s.student_id]
              if (!row) return null
              return (
                <div key={s.student_id} className="attendance-row">
                  <div className="attendance-row__student">
                    <span className="attendance-row__number">{i + 1}</span>
                    {studentName(s.student_id)}
                  </div>
                  <div className="status-toggle">
                    {STATUS_OPTIONS.map((opt) => (
                      <button
                        key={opt.value}
                        disabled={!canMark}
                        className={row.status === opt.value ? `on--${opt.value === 'EXCUSED_ABSENCE' ? 'excused' : opt.value.toLowerCase()}` : ''}
                        onClick={() =>
                          setRows((prev) => ({
                            ...prev,
                            [s.student_id]: { ...prev[s.student_id]!, status: opt.value },
                          }))
                        }
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                  {row.status === 'LATE' && (
                    <input
                      className="input"
                      type="time"
                      style={{ width: 120 }}
                      value={row.arrival_time}
                      placeholder="وقت الوصول"
                      onChange={(e) =>
                        setRows((prev) => ({ ...prev, [s.student_id]: { ...prev[s.student_id]!, arrival_time: e.target.value } }))
                      }
                    />
                  )}
                  {row.status === 'EXCUSED_ABSENCE' && (
                    <input
                      className="input"
                      style={{ width: 180 }}
                      placeholder="سبب الغياب"
                      value={row.reason}
                      onChange={(e) => setRows((prev) => ({ ...prev, [s.student_id]: { ...prev[s.student_id]!, reason: e.target.value } }))}
                    />
                  )}
                </div>
              )
            })}
          </div>

          {query.data.students.length === 0 && (
            <div className="empty-state">
              <strong>لا يوجد طلاب مسجّلون في هذا الفصل</strong>
            </div>
          )}

          {canMark && query.data.students.length > 0 && (
            <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-start' }}>
              <button className="btn btn--primary" onClick={() => submitMutation.mutate()} disabled={submitMutation.isPending}>
                <Icon name="check" width={15} height={15} />
                {submitMutation.isPending ? 'جارٍ الحفظ...' : 'حفظ سجل الحضور'}
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
