import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useParams } from 'react-router-dom'

import { extractApiError } from '@/api/client'
import { DaysApi, SessionsApi, TeachersApi } from '@/api/endpoints'
import type { WeekDay } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { formatTime, weekdayLabel } from '@/lib/format'

const WEEK_ORDER: WeekDay[] = ['SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY']

const AVAILABILITY_ERROR_LABELS: Record<string, string> = {
  TEACHER_AVAILABILITY_TIMETABLE_CONFLICT:
    'لا يمكن إلغاء التوفّر عن حصة لأن المعلم مُسنَد إليها بالفعل في الجدول الدراسي الحالي — عدّل الجدول أولاً من صفحة «الجدول الدراسي»، ثم أعد المحاولة.',
}

export function TeacherDetailPage() {
  const { teacherId } = useParams()
  const id = Number(teacherId)
  const navigate = useNavigate()
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const canManage = isAdmin || can('teachers.manage')

  const teacherQuery = useQuery({ queryKey: ['teacher', id], queryFn: () => TeachersApi.get(id) })
  const daysQuery = useQuery({ queryKey: ['days'], queryFn: () => DaysApi.list() })
  const sessionsQuery = useQuery({ queryKey: ['sessions'], queryFn: () => SessionsApi.list({ page_size: 100 }) })
  const availabilityQuery = useQuery({
    queryKey: ['teacher-availability', id],
    queryFn: () => TeachersApi.availability(id),
  })

  const [selected, setSelected] = useState<Set<number>>(new Set())

  const savedIds = useMemo(
    () => new Set((availabilityQuery.data ?? []).map((a) => a.session_id)),
    [availabilityQuery.data],
  )

  useEffect(() => {
    setSelected(new Set(savedIds))
  }, [savedIds])

  const isDirty = selected.size !== savedIds.size || [...selected].some((id) => !savedIds.has(id))

  const saveMutation = useMutation({
    mutationFn: () => TeachersApi.replaceAvailability(id, Array.from(selected)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['teacher-availability', id] })
      push('تم تحديث أوقات التوفّر بنجاح', 'success')
    },
    onError: (err) => {
      const apiError = extractApiError(err)
      push((apiError.code && AVAILABILITY_ERROR_LABELS[apiError.code]) || apiError.message, 'danger')
    },
  })

  const days = daysQuery.data ?? []
  const sessions = sessionsQuery.data?.items ?? []
  const sortedDays = [...days].sort((a, b) => WEEK_ORDER.indexOf(a.day) - WEEK_ORDER.indexOf(b.day))
  const timeSlots = useMemo(() => {
    const uniq = Array.from(new Set(sessions.map((s) => `${s.start_time}-${s.end_time}`)))
    return uniq.sort()
  }, [sessions])

  function toggle(sessionId: number) {
    if (!canManage) return
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(sessionId)) next.delete(sessionId)
      else next.add(sessionId)
      return next
    })
  }

  function toggleDay(dayId: number, enable: boolean) {
    if (!canManage) return
    const daySessionIds = sessions.filter((s) => s.day_id === dayId).map((s) => s.session_id)
    setSelected((prev) => {
      const next = new Set(prev)
      for (const sid of daySessionIds) {
        if (enable) next.add(sid)
        else next.delete(sid)
      }
      return next
    })
  }

  function setAll(enable: boolean) {
    if (!canManage) return
    setSelected(enable ? new Set(sessions.map((s) => s.session_id)) : new Set())
  }

  const isLoading = teacherQuery.isLoading || daysQuery.isLoading || sessionsQuery.isLoading || availabilityQuery.isLoading

  return (
    <div>
      <button className="btn btn--ghost btn--sm" onClick={() => navigate('/teachers')} style={{ marginBottom: 12 }}>
        <Icon name="chevron-start" width={14} height={14} />
        رجوع لقائمة المعلمين
      </button>

      <PageHeader
        title={teacherQuery.data?.user?.name ?? '...'}
        subtitle={teacherQuery.data?.user?.email ?? ''}
      />

      <div className="card">
        <div className="card__header">
          <div>
            <h2>أوقات التوفّر للتدريس</h2>
            <p className="muted" style={{ fontSize: 12, marginTop: 3 }}>
              حدّد الحصص التي يمكن إسناد حصص تدريس فيها لهذا المعلم — يعتمد عليها توليد الجدول الدراسي تلقائياً
              {isDirty && <span style={{ color: 'var(--accent)', fontWeight: 700 }}> · تغييرات غير محفوظة</span>}
            </p>
          </div>
          {canManage && (
            <div style={{ display: 'flex', gap: 8 }}>
              <button className="btn btn--ghost btn--sm" onClick={() => setAll(false)}>
                إلغاء تحديد الكل
              </button>
              <button className="btn btn--ghost btn--sm" onClick={() => setAll(true)}>
                تحديد الكل
              </button>
              <button className="btn btn--primary btn--sm" onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending || !isDirty}>
                <Icon name="check" width={14} height={14} />
                {saveMutation.isPending ? 'جارٍ الحفظ...' : 'حفظ أوقات التوفّر'}
              </button>
            </div>
          )}
        </div>

        {isLoading && (
          <div className="loading-row">
            <span className="spinner" />
          </div>
        )}

        {!isLoading && sortedDays.length === 0 && (
          <div className="empty-state">
            <Icon name="timetable" />
            <strong>لم يتم إعداد أيام وحصص دراسية بعد</strong>
            <span>أضف الأيام والحصص من صفحة «الجدول الدراسي» أولاً</span>
          </div>
        )}

        {!isLoading && sortedDays.length > 0 && (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>الحصة</th>
                  {sortedDays.map((d) => (
                    <th key={d.day_id}>
                      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4 }}>
                        <span>{weekdayLabel(d.day)}</span>
                        {canManage && (
                          <div style={{ display: 'flex', gap: 4 }}>
                            <button className="btn btn--ghost btn--sm" style={{ padding: '2px 6px', fontSize: 10.5 }} onClick={() => toggleDay(d.day_id, true)}>
                              الكل
                            </button>
                            <button className="btn btn--ghost btn--sm" style={{ padding: '2px 6px', fontSize: 10.5 }} onClick={() => toggleDay(d.day_id, false)}>
                              لا شيء
                            </button>
                          </div>
                        )}
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {timeSlots.map((slot) => {
                  const [start] = slot.split('-')
                  return (
                    <tr key={slot}>
                      <td className="mono-num">{formatTime(start)}</td>
                      {sortedDays.map((d) => {
                        const session = sessions.find((s) => s.day_id === d.day_id && `${s.start_time}-${s.end_time}` === slot)
                        if (!session) return <td key={d.day_id}><span className="muted">—</span></td>
                        const isAvailable = selected.has(session.session_id)
                        return (
                          <td key={d.day_id} style={{ textAlign: 'center' }}>
                            <button
                              className="btn btn--sm"
                              disabled={!canManage}
                              onClick={() => toggle(session.session_id)}
                              style={
                                isAvailable
                                  ? { background: 'var(--success-soft)', color: 'var(--success)' }
                                  : { background: 'var(--surface-sunken)', color: 'var(--ink-soft)' }
                              }
                            >
                              {isAvailable ? 'متاح' : 'غير متاح'}
                            </button>
                          </td>
                        )
                      })}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
