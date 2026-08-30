import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { AcademicYearsApi, ClassSubjectsApi, DaysApi, SessionsApi, TimetableApi } from '@/api/endpoints'
import type { Session, SchoolDay, TimetableEntry, WeekDay } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { fetchAllPages } from '@/lib/fetchAll'
import { formatTime, weekdayLabel } from '@/lib/format'
import { loadAcademicYearOptions, loadClassSubjectOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'

type Tab = 'grid' | 'sessions'

const WEEK_ORDER: WeekDay[] = ['SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY']

export function TimetablePage() {
  const [tab, setTab] = useState<Tab>('grid')

  return (
    <div>
      <PageHeader title="الجدول الدراسي" subtitle="بناء الجدول الأسبوعي وتوليده تلقائياً مع كشف التعارضات" />

      <div className="tabs">
        <button className={`tab${tab === 'grid' ? ' active' : ''}`} onClick={() => setTab('grid')}>
          الجدول الأسبوعي
        </button>
        <button className={`tab${tab === 'sessions' ? ' active' : ''}`} onClick={() => setTab('sessions')}>
          الأيام والحصص
        </button>
      </div>

      {tab === 'grid' && <GridTab />}
      {tab === 'sessions' && <SessionsTab />}
    </div>
  )
}

const GENERATE_ERROR_LABELS: Record<string, string> = {
  CURRENT_ACADEMIC_YEAR_NOT_FOUND: 'لا يوجد عام دراسي يشمل تاريخ اليوم — اختر عاماً دراسياً محدداً للتوليد.',
  ACADEMIC_YEAR_OVERLAP: 'يوجد أكثر من عام دراسي يشمل تاريخ اليوم — اختر عاماً دراسياً محدداً للتوليد.',
  ACADEMIC_YEAR_NOT_FOUND: 'العام الدراسي المحدد غير موجود.',
}

const ENTRY_ERROR_LABELS: Record<string, string> = {
  TIMETABLE_SLOT_CONFLICT: 'هذا الفصل أو هذا المعلم لديه حصة أخرى مجدولة بالفعل في نفس الموعد.',
  TEACHER_UNAVAILABLE: 'المعلم المسؤول عن هذه المادة غير متاح للتدريس في هذا الموعد — يمكن تعديل أوقات توفّره من صفحة المعلمين.',
}

function GridTab() {
  const { isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { className, subjectName } = useDirectory()
  const [conflicts, setConflicts] = useState<string[] | null>(null)
  const [year, setYear] = useState<SearchOption | null>(null)
  const [toAdd, setToAdd] = useState<Session | null>(null)
  const [toEdit, setToEdit] = useState<TimetableEntry | null>(null)
  const [toRemove, setToRemove] = useState<TimetableEntry | null>(null)
  // Timetable changes are Admin-only, regardless of the "timetable.manage" permission —
  // see require_admin on the backend for the enforced rule this UI mirrors.
  const canManage = isAdmin

  const yearsQuery = useQuery({ queryKey: ['academic-years'], queryFn: () => AcademicYearsApi.list({ page_size: 50 }) })
  // Default to the school's only (or most recently created) academic year —
  // don't rely on "today falls within some academic year", which isn't
  // reliably true (e.g. before the school year starts) and is exactly what
  // made the backend's own today-based lookup fail.
  useEffect(() => {
    if (year || !yearsQuery.data?.items.length) return
    const first = yearsQuery.data.items[0]!
    setYear({ value: first.academic_year_id, label: first.name })
  }, [yearsQuery.data, year])

  const daysQuery = useQuery({ queryKey: ['days'], queryFn: () => DaysApi.list() })
  const sessionsQuery = useQuery({ queryKey: ['sessions'], queryFn: () => SessionsApi.list({ page_size: 100 }) })
  const timetableQuery = useQuery({
    queryKey: ['timetable'],
    queryFn: () => fetchAllPages((page, page_size) => TimetableApi.list({ page, page_size })),
  })
  const classSubjectsQuery = useQuery({
    queryKey: ['class-subjects-all'],
    queryFn: () => fetchAllPages((page, page_size) => ClassSubjectsApi.list({ page, page_size })),
  })

  const generateMutation = useMutation({
    mutationFn: (commit: boolean) => TimetableApi.generate({ commit, academic_year_id: year?.value }),
    onSuccess: (result, commit) => {
      setConflicts(result.conflicts)
      if (commit && result.valid) {
        push('تم توليد الجدول الدراسي واعتماده', 'success')
        timetableQuery.refetch()
      } else if (result.valid) {
        push('لا توجد تعارضات — يمكنك الاعتماد الآن', 'success')
      } else {
        push('تم اكتشاف تعارضات في الجدول، راجع القائمة أدناه', 'danger')
      }
    },
    onError: (err) => {
      const apiError = extractApiError(err)
      push((apiError.code && GENERATE_ERROR_LABELS[apiError.code]) || apiError.message, 'danger')
    },
  })

  const removeEntryMutation = useMutation({
    mutationFn: (id: number) => TimetableApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['timetable'] })
      push('تم حذف الحصة من الجدول', 'success')
      setToRemove(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const days = daysQuery.data ?? []
  const sessions = sessionsQuery.data?.items ?? [];
  const sortedDays = [...days].sort((a, b) => WEEK_ORDER.indexOf(a.day) - WEEK_ORDER.indexOf(b.day))

  const timeSlots = useMemo(() => {
    const uniq = Array.from(new Set(sessions.map((s) => `${s.start_time}-${s.end_time}`)))
    return uniq.sort()
  }, [sessions])

  const classSubjectLabel = (id: number) => {
    const cs = classSubjectsQuery.data?.find((x) => x.class_subject_id === id)
    if (!cs) return `#${id}`
    return `${className(cs.class_id)} · ${subjectName(cs.subject_id)}`
  }

  const isLoading = daysQuery.isLoading || sessionsQuery.isLoading || timetableQuery.isLoading

  return (
    <div>
      {isAdmin && (
        <div className="card" style={{ marginBottom: 16 }}>
          <div className="card__body" style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
            <div style={{ width: 220 }}>
              <SearchSelect value={year} onChange={setYear} loadOptions={loadAcademicYearOptions} placeholder="العام الدراسي" />
            </div>
            <button
              className="btn btn--secondary btn--sm"
              onClick={() => generateMutation.mutate(false)}
              disabled={generateMutation.isPending || !year}
            >
              <Icon name="calendar" width={14} height={14} />
              معاينة توليد الجدول
            </button>
            <button
              className="btn btn--primary btn--sm"
              onClick={() => generateMutation.mutate(true)}
              disabled={generateMutation.isPending || !year}
            >
              <Icon name="check" width={14} height={14} />
              توليد واعتماد الجدول
            </button>
            {conflicts && conflicts.length > 0 && (
              <span className="badge badge--danger">{conflicts.length} تعارض</span>
            )}
          </div>
          {conflicts && conflicts.length > 0 && (
            <div className="card__body" style={{ paddingTop: 0 }}>
              <div className="banner banner--danger" style={{ flexDirection: 'column', alignItems: 'stretch', gap: 4 }}>
                {conflicts.map((c, i) => (
                  <span key={i}>{c}</span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {isLoading && (
        <div className="loading-row">
          <span className="spinner" />
        </div>
      )}

      {!isLoading && sortedDays.length === 0 && (
        <div className="empty-state">
          <Icon name="timetable" />
          <strong>لم يتم إعداد أيام وحصص دراسية بعد</strong>
          <span>ابدأ من تبويب «الأيام والحصص»</span>
        </div>
      )}

      {!isLoading && sortedDays.length > 0 && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>الحصة</th>
                {sortedDays.map((d) => (
                  <th key={d.day_id}>{weekdayLabel(d.day)}</th>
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
                      const entries = session ? (timetableQuery.data ?? []).filter((t) => t.session_id === session.session_id) : []
                      return (
                        <td key={d.day_id}>
                          {entries.length === 0 && !canManage && <span className="muted">—</span>}
                          {entries.map((e) => (
                            <div
                              key={e.timetable_id}
                              className="badge badge--info"
                              style={{ marginBottom: 4, display: 'flex', alignItems: 'center', gap: 6 }}
                            >
                              <span>{classSubjectLabel(e.class_subject_id)}</span>
                              {canManage && (
                                <span style={{ display: 'flex', gap: 2 }}>
                                  <button className="icon-btn" style={{ padding: 1 }} onClick={() => setToEdit(e)}>
                                    <Icon name="edit" width={11} height={11} />
                                  </button>
                                  <button className="icon-btn" style={{ padding: 1 }} onClick={() => setToRemove(e)}>
                                    <Icon name="trash" width={11} height={11} className="text-danger" />
                                  </button>
                                </span>
                              )}
                            </div>
                          ))}
                          {canManage && session && (
                            <button className="icon-btn" title="إضافة حصة هنا" onClick={() => setToAdd(session)}>
                              <Icon name="plus" width={12} height={12} />
                            </button>
                          )}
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

      {toAdd && (
        <TimetableEntryDrawer
          session={toAdd}
          sessions={sessions}
          days={sortedDays}
          onClose={() => setToAdd(null)}
        />
      )}

      {toEdit && (
        <TimetableEntryDrawer
          entry={toEdit}
          session={sessions.find((s) => s.session_id === toEdit.session_id) ?? null}
          initialClassSubjectLabel={classSubjectLabel(toEdit.class_subject_id)}
          sessions={sessions}
          days={sortedDays}
          onClose={() => setToEdit(null)}
        />
      )}

      {toRemove && (
        <ConfirmDialog
          title="حذف الحصة من الجدول"
          message={`سيتم حذف حصة "${classSubjectLabel(toRemove.class_subject_id)}" من الجدول الدراسي.`}
          danger
          busy={removeEntryMutation.isPending}
          onConfirm={() => removeEntryMutation.mutate(toRemove.timetable_id)}
          onCancel={() => setToRemove(null)}
        />
      )}
    </div>
  )
}

function TimetableEntryDrawer({
  entry,
  session,
  initialClassSubjectLabel,
  sessions,
  days,
  onClose,
}: {
  entry?: TimetableEntry
  session: Session | null
  initialClassSubjectLabel?: string
  sessions: Session[]
  days: SchoolDay[]
  onClose: () => void
}) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const isEdit = Boolean(entry)
  const [classSubject, setClassSubject] = useState<SearchOption | null>(
    entry ? { value: entry.class_subject_id, label: initialClassSubjectLabel ?? `#${entry.class_subject_id}` } : null,
  )
  const [sessionId, setSessionId] = useState<number | ''>(session?.session_id ?? '')
  const [error, setError] = useState<string | null>(null)

  const sessionLabel = (s: Session) => {
    const day = days.find((d) => d.day_id === s.day_id)
    return `${day ? weekdayLabel(day.day) : ''} · ${formatTime(s.start_time)}–${formatTime(s.end_time)}`
  }
  const sortedSessions = [...sessions].sort((a, b) => a.session_id - b.session_id)

  const mutation = useMutation({
    mutationFn: () =>
      isEdit
        ? TimetableApi.update(entry!.timetable_id, { session_id: Number(sessionId), class_subject_id: classSubject!.value })
        : TimetableApi.create({ session_id: Number(sessionId), class_subject_id: classSubject!.value }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['timetable'] })
      push(isEdit ? 'تم تحديث الحصة' : 'تمت إضافة الحصة إلى الجدول', 'success')
      onClose()
    },
    onError: (err) => {
      const apiError = extractApiError(err)
      setError((apiError.code && ENTRY_ERROR_LABELS[apiError.code]) || apiError.message)
    },
  })

  return (
    <Drawer
      title={isEdit ? 'تعديل حصة في الجدول' : 'إضافة حصة إلى الجدول'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" disabled={!classSubject || !sessionId || mutation.isPending} onClick={() => mutation.mutate()}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="الفصل والمادة">
        <SearchSelect value={classSubject} onChange={setClassSubject} loadOptions={loadClassSubjectOptions} placeholder="اختر الفصل والمادة" />
      </Field>
      <Field label="الموعد" hint={isEdit ? 'يمكن نقل الحصة إلى يوم أو وقت آخر' : undefined}>
        <select className="input" value={sessionId} onChange={(e) => setSessionId(Number(e.target.value))}>
          <option value="">اختر الموعد</option>
          {sortedSessions.map((s) => (
            <option key={s.session_id} value={s.session_id}>
              {sessionLabel(s)}
            </option>
          ))}
        </select>
      </Field>
    </Drawer>
  )
}

function SessionsTab() {
  const { isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [showAddDay, setShowAddDay] = useState(false)
  const [showAddSession, setShowAddSession] = useState(false)
  const [editingDayId, setEditingDayId] = useState<number | null>(null)
  const [editingSessionId, setEditingSessionId] = useState<number | null>(null)

  const daysQuery = useQuery({ queryKey: ['days'], queryFn: () => DaysApi.list() })
  const sessionsQuery = useQuery({ queryKey: ['sessions'], queryFn: () => SessionsApi.list({ page_size: 100 }) })

  // Timetable changes are Admin-only, regardless of the "timetable.manage" permission —
  // see require_admin on the backend for the enforced rule this UI mirrors.
  const canManage = isAdmin

  const updateDayMutation = useMutation({
    mutationFn: (data: { id: number; day: WeekDay }) => DaysApi.update(data.id, data.day),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['days'] })
      push('تم تحديث اليوم', 'success')
      setEditingDayId(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const removeDayMutation = useMutation({
    mutationFn: (id: number) => DaysApi.remove(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['days'] }),
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const updateSessionMutation = useMutation({
    mutationFn: (data: { id: number; day_id: number; start_time: string; end_time: string }) =>
      SessionsApi.update(data.id, { day_id: data.day_id, start_time: data.start_time, end_time: data.end_time }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions'] })
      push('تم تحديث الحصة', 'success')
      setEditingSessionId(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const removeSessionMutation = useMutation({
    mutationFn: (id: number) => SessionsApi.remove(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sessions'] }),
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  return (
    <div className="form-grid">
      <div className="card">
        <div className="card__header">
          <h2>أيام الدوام</h2>
          {canManage && (
            <button className="btn btn--secondary btn--sm" onClick={() => setShowAddDay(true)}>
              <Icon name="plus" width={14} height={14} />
              إضافة يوم
            </button>
          )}
        </div>
        <div className="card__body">
          <ul className="stack-sm">
            {(daysQuery.data ?? []).map((d) =>
              editingDayId === d.day_id ? (
                <li key={d.day_id} style={{ padding: '6px 0', display: 'flex', gap: 8, alignItems: 'center' }}>
                  <select
                    className="input"
                    defaultValue={d.day}
                    onChange={(e) => updateDayMutation.mutate({ id: d.day_id, day: e.target.value as WeekDay })}
                  >
                    {WEEK_ORDER.map((w) => (
                      <option key={w} value={w}>
                        {weekdayLabel(w)}
                      </option>
                    ))}
                  </select>
                  <button className="btn btn--ghost btn--sm" onClick={() => setEditingDayId(null)}>
                    إلغاء
                  </button>
                </li>
              ) : (
                <li key={d.day_id} className="flex-between" style={{ padding: '6px 0' }}>
                  <span>{weekdayLabel(d.day)}</span>
                  {canManage && (
                    <div style={{ display: 'flex', gap: 4 }}>
                      <button className="icon-btn" onClick={() => setEditingDayId(d.day_id)}>
                        <Icon name="edit" width={14} height={14} />
                      </button>
                      <button className="icon-btn" onClick={() => removeDayMutation.mutate(d.day_id)}>
                        <Icon name="trash" width={14} height={14} className="text-danger" />
                      </button>
                    </div>
                  )}
                </li>
              ),
            )}
            {daysQuery.data?.length === 0 && <p className="muted">لم تتم إضافة أيام بعد</p>}
          </ul>
        </div>
      </div>

      <div className="card">
        <div className="card__header">
          <h2>الحصص الزمنية</h2>
          {canManage && (
            <button className="btn btn--secondary btn--sm" onClick={() => setShowAddSession(true)}>
              <Icon name="plus" width={14} height={14} />
              إضافة حصة
            </button>
          )}
        </div>
        <div className="card__body">
          <ul className="stack-sm">
            {(sessionsQuery.data?.items ?? []).map((s) => {
              const day = daysQuery.data?.find((d) => d.day_id === s.day_id)
              if (editingSessionId === s.session_id) {
                return (
                  <SessionEditRow
                    key={s.session_id}
                    session={s}
                    days={daysQuery.data ?? []}
                    busy={updateSessionMutation.isPending}
                    onSave={(data) => updateSessionMutation.mutate({ id: s.session_id, ...data })}
                    onCancel={() => setEditingSessionId(null)}
                  />
                )
              }
              return (
                <li key={s.session_id} className="flex-between" style={{ padding: '6px 0' }}>
                  <span className="mono-num">
                    {day ? weekdayLabel(day.day) : ''} · {formatTime(s.start_time)}–{formatTime(s.end_time)}
                  </span>
                  {canManage && (
                    <div style={{ display: 'flex', gap: 4 }}>
                      <button className="icon-btn" onClick={() => setEditingSessionId(s.session_id)}>
                        <Icon name="edit" width={14} height={14} />
                      </button>
                      <button className="icon-btn" onClick={() => removeSessionMutation.mutate(s.session_id)}>
                        <Icon name="trash" width={14} height={14} className="text-danger" />
                      </button>
                    </div>
                  )}
                </li>
              )
            })}
            {sessionsQuery.data?.items?.length === 0 && <p className="muted">لم تتم إضافة حصص بعد</p>}
          </ul>
        </div>
      </div>

      {showAddDay && <AddDayDrawer onClose={() => setShowAddDay(false)} />}
      {showAddSession && <AddSessionDrawer onClose={() => setShowAddSession(false)} days={daysQuery.data ?? []} />}
    </div>
  )
}

function SessionEditRow({
  session,
  days,
  busy,
  onSave,
  onCancel,
}: {
  session: { day_id: number; start_time: string; end_time: string }
  days: { day_id: number; day: WeekDay }[]
  busy: boolean
  onSave: (data: { day_id: number; start_time: string; end_time: string }) => void
  onCancel: () => void
}) {
  const [dayId, setDayId] = useState(session.day_id)
  const [start, setStart] = useState(session.start_time.slice(0, 5))
  const [end, setEnd] = useState(session.end_time.slice(0, 5))

  return (
    <li style={{ padding: '6px 0', display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
      <select className="input" value={dayId} onChange={(e) => setDayId(Number(e.target.value))}>
        {days.map((d) => (
          <option key={d.day_id} value={d.day_id}>
            {weekdayLabel(d.day)}
          </option>
        ))}
      </select>
      <input className="input" type="time" value={start} onChange={(e) => setStart(e.target.value)} />
      <input className="input" type="time" value={end} onChange={(e) => setEnd(e.target.value)} />
      <button
        className="btn btn--primary btn--sm"
        disabled={busy}
        onClick={() => onSave({ day_id: dayId, start_time: start, end_time: end })}
      >
        حفظ
      </button>
      <button className="btn btn--ghost btn--sm" onClick={onCancel}>
        إلغاء
      </button>
    </li>
  )
}

function AddDayDrawer({ onClose }: { onClose: () => void }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [day, setDay] = useState<WeekDay>('SUNDAY')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => DaysApi.create(day),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['days'] })
      push('تمت إضافة اليوم', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title="إضافة يوم دوام"
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" onClick={() => mutation.mutate()} disabled={mutation.isPending}>
            حفظ
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="اليوم">
        <select className="input" value={day} onChange={(e) => setDay(e.target.value as WeekDay)}>
          {WEEK_ORDER.map((d) => (
            <option key={d} value={d}>
              {weekdayLabel(d)}
            </option>
          ))}
        </select>
      </Field>
    </Drawer>
  )
}

function AddSessionDrawer({ onClose, days }: { onClose: () => void; days: { day_id: number; day: WeekDay }[] }) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [dayId, setDayId] = useState<number | ''>('')
  const [start, setStart] = useState('08:00')
  const [end, setEnd] = useState('08:45')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => SessionsApi.create({ day_id: Number(dayId), start_time: start, end_time: end }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions'] })
      push('تمت إضافة الحصة', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title="إضافة حصة زمنية"
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" disabled={!dayId || mutation.isPending} onClick={() => mutation.mutate()}>
            حفظ
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="اليوم">
        <select className="input" value={dayId} onChange={(e) => setDayId(Number(e.target.value))}>
          <option value="">اختر اليوم</option>
          {days.map((d) => (
            <option key={d.day_id} value={d.day_id}>
              {weekdayLabel(d.day)}
            </option>
          ))}
        </select>
      </Field>
      <div className="form-grid">
        <Field label="وقت البداية">
          <input className="input" type="time" value={start} onChange={(e) => setStart(e.target.value)} />
        </Field>
        <Field label="وقت النهاية">
          <input className="input" type="time" value={end} onChange={(e) => setEnd(e.target.value)} />
        </Field>
      </div>
    </Drawer>
  )
}
