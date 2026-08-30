import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { ClassSubjectsApi, DaysApi, SessionsApi, TimetableApi } from '@/api/endpoints'
import type { TimetableConflict, TimetableEntry, WeekDay } from '@/api/types'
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
import { loadClassOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'
import { localize } from '@/i18n/LocaleContext'

type Tab = 'grid' | 'sessions'

const WEEK_ORDER: WeekDay[] = ['SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY']
const EMPTY_TIMETABLE_ENTRIES: TimetableEntry[] = []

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
  CURRENT_ACADEMIC_YEAR_NOT_FOUND: 'لا يوجد عام دراسي بعد.',
}

const ENTRY_ERROR_LABELS: Record<string, string> = {
  TIMETABLE_SLOT_CONFLICT: 'هذا الفصل أو هذا المعلم لديه حصة أخرى مجدولة بالفعل في نفس الموعد.',
  TEACHER_UNAVAILABLE: 'المعلم المسؤول عن هذه المادة غير متاح للتدريس في هذا الموعد — يمكن تعديل أوقات توفّره من صفحة المعلمين.',
}

function GridTab() {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { className, subjectName, teacherName } = useDirectory()
  const [generationConflicts, setGenerationConflicts] = useState<string[] | null>(null)
  const [commitConflicts, setCommitConflicts] = useState<TimetableConflict[] | null>(null)
  const [classFilter, setClassFilter] = useState<SearchOption | null>(null)
  const [selectedTimetableIds, setSelectedTimetableIds] = useState<number[]>([])
  const [draftSessions, setDraftSessions] = useState<Record<number, number>>({})

  const daysQuery = useQuery({ queryKey: ['days'], queryFn: () => DaysApi.list() })
  const sessionsQuery = useQuery({ queryKey: ['sessions'], queryFn: () => SessionsApi.list({ page_size: 100 }) })
  const timetableQuery = useQuery({
    queryKey: ['timetable', classFilter?.value ?? null],
    queryFn: () => fetchAllPages((page, page_size) => TimetableApi.list({ page, page_size, class_id: classFilter?.value })),
  })
  const classSubjectsQuery = useQuery({
    queryKey: ['class-subjects-all'],
    queryFn: () => fetchAllPages((page, page_size) => ClassSubjectsApi.list({ page, page_size })),
  })

  const generateMutation = useMutation({
    mutationFn: (commit: boolean) => TimetableApi.generate({ commit }),
    onSuccess: (result, commit) => {
      setGenerationConflicts(result.conflicts)
      if (commit && result.valid) {
        push('تم توليد الجدول الدراسي واعتماده', 'success')
        queryClient.invalidateQueries({ queryKey: ['timetable'] })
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

  const commitMutation = useMutation({
    mutationFn: (entries: { timetable_id: number; session_id: number }[]) =>
      TimetableApi.commit({ entries }),
    onSuccess: (result) => {
      if (!result.valid) {
        setCommitConflicts(result.conflicts)
        push('تعذر حفظ تعديلات الجدول: توجد تعارضات يجب حلها.', 'danger')
        return
      }
      setSelectedTimetableIds([])
      setDraftSessions({})
      setCommitConflicts(null)
      queryClient.invalidateQueries({ queryKey: ['timetable'] })
      push('تم حفظ تعديلات الجدول الدراسي', 'success')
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

  const timetableEntries = timetableQuery.data ?? EMPTY_TIMETABLE_ENTRIES
  const draftEntries = useMemo(
    () => timetableEntries.map((entry) => ({ ...entry, session_id: draftSessions[entry.timetable_id] ?? entry.session_id })),
    [draftSessions, timetableEntries],
  )
  const entryById = useMemo(
    () => new Map(draftEntries.map((entry) => [entry.timetable_id, entry])),
    [draftEntries],
  )
  const draftChanges = Object.entries(draftSessions).map(([timetable_id, session_id]) => ({
    timetable_id: Number(timetable_id),
    session_id,
  }))
  const canManage = isAdmin || can('timetable.manage')

  function selectForSwap(timetableId: number) {
    if (selectedTimetableIds.includes(timetableId)) {
      setSelectedTimetableIds(selectedTimetableIds.filter((id) => id !== timetableId))
      return
    }
    if (selectedTimetableIds.length === 0) {
      setSelectedTimetableIds([timetableId])
      return
    }
    const first = entryById.get(selectedTimetableIds[0]!)
    const next = entryById.get(timetableId)
    if (first?.class_subject_id === next?.class_subject_id) {
      push('اختر مادتين مختلفتين للتبديل', 'danger')
      return
    }
    if (first?.session_id === next?.session_id) {
      push('اختر حصتين من جلستين مختلفتين للتبديل', 'danger')
      return
    }
    setSelectedTimetableIds([selectedTimetableIds[0]!, timetableId])
  }

  function stageSelectedSwap() {
    const [firstId, secondId] = selectedTimetableIds
    const first = entryById.get(firstId!)
    const second = entryById.get(secondId!)
    if (!first || !second) return
    setDraftSessions((current) => ({
      ...current,
      [first.timetable_id]: second.session_id,
      [second.timetable_id]: first.session_id,
    }))
    setSelectedTimetableIds([])
    setCommitConflicts(null)
    push('تم تبديل الحصتين كمشروع تعديل غير محفوظ', 'success')
  }

  function describeConflict(conflict: TimetableConflict) {
    const subjects = conflict.class_subject_ids.map(classSubjectLabel).join('، ')
    const teachers = conflict.teacher_ids.map(teacherName).join('، ')
    const session = sessions.find((item) => item.session_id === conflict.session_id)
    const sessionLabel = session ? `${formatTime(session.start_time)}–${formatTime(session.end_time)}` : `#${conflict.session_id}`
    const typeLabels = {
      CLASS_SESSION_CONFLICT: 'تعارض فصل',
      TEACHER_SESSION_CONFLICT: 'تعارض معلم',
      TEACHER_UNAVAILABLE: 'المعلم غير متاح',
      DUPLICATE_CLASS_SUBJECT_SESSION: 'تكرار مادة في الحصة',
    } as const
    return localize('{{type}} في الحصة {{session}} — المواد: {{subjects}} — المعلمون: {{teachers}}', undefined, {
      type: localize(typeLabels[conflict.conflict_type]),
      session: sessionLabel,
      subjects,
      teachers,
    })
  }

  const isLoading = daysQuery.isLoading || sessionsQuery.isLoading || timetableQuery.isLoading

  return (
    <div>
      <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 16 }}>
        <div style={{ width: 220 }}>
          <SearchSelect
            value={classFilter}
            onChange={(value) => {
              setClassFilter(value)
              setSelectedTimetableIds([])
            }}
            loadOptions={loadClassOptions}
            placeholder="تصفية حسب الفصل"
          />
        </div>
        {classFilter && <button className="btn btn--ghost btn--sm" onClick={() => setClassFilter(null)}>كل الفصول</button>}
      </div>

      {canManage && (
        <div className="card" style={{ marginBottom: 16 }}>
          <div className="card__body" style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
            <button
              className="btn btn--secondary btn--sm"
              onClick={() => generateMutation.mutate(false)}
              disabled={generateMutation.isPending}
            >
              <Icon name="calendar" width={14} height={14} />
              معاينة توليد الجدول
            </button>
            <button
              className="btn btn--primary btn--sm"
              onClick={() => generateMutation.mutate(true)}
              disabled={generateMutation.isPending}
            >
              <Icon name="check" width={14} height={14} />
              توليد واعتماد الجدول
            </button>
            {generationConflicts && generationConflicts.length > 0 && (
              <span className="badge badge--danger">{generationConflicts.length} تعارض</span>
            )}
          </div>
          {generationConflicts && generationConflicts.length > 0 && (
            <div className="card__body" style={{ paddingTop: 0 }}>
              <div className="banner banner--danger" style={{ flexDirection: 'column', alignItems: 'stretch', gap: 4 }}>
                {generationConflicts.map((c, i) => (
                  <span key={i}>{c}</span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {canManage && timetableEntries.length > 0 && (
        <div className="banner banner--info timetable-swap-panel">
          <div>
            <strong>تعديل يدوي للجدول</strong>
            <div className="muted">
              {selectedTimetableIds.length === 0 && 'اختر مادة من حصة، ثم مادة من حصة مختلفة.'}
              {selectedTimetableIds.length === 1 && 'اختر المادة الثانية التي تريد تبديلها معها.'}
              {selectedTimetableIds.length === 2 && 'أصبح التبديل جاهزاً — أضفه كتعديل مؤقت.'}
            </div>
          </div>
          <button
            className="btn btn--secondary btn--sm"
            disabled={selectedTimetableIds.length !== 2 || commitMutation.isPending}
            onClick={stageSelectedSwap}
          >
            <Icon name="edit" width={14} height={14} />
            تبديل الحصتين المحددتين
          </button>
        </div>
      )}

      {canManage && draftChanges.length > 0 && (
        <div className="banner banner--warning timetable-swap-panel">
          <div>
            <strong>تعديلات يدوية غير محفوظة</strong>
            <div className="muted">يمكنك الاستمرار في التبديل حتى لو ظهرت تعارضات. لن يتم حفظ الجدول قبل حلها.</div>
          </div>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
            <button className="btn btn--ghost btn--sm" disabled={commitMutation.isPending} onClick={() => { setDraftSessions({}); setCommitConflicts(null) }}>
              إلغاء التعديلات
            </button>
            <button className="btn btn--primary btn--sm" disabled={commitMutation.isPending} onClick={() => commitMutation.mutate(draftChanges)}>
              <Icon name="check" width={14} height={14} />
              {commitMutation.isPending ? 'جارٍ التحقق والحفظ...' : 'حفظ التعديلات'}
            </button>
          </div>
        </div>
      )}

      {commitConflicts && commitConflicts.length > 0 && (
        <div className="banner banner--danger" style={{ flexDirection: 'column', alignItems: 'stretch', gap: 4, marginBottom: 16 }}>
          <strong>تعذر حفظ الجدول بسبب التعارضات التالية:</strong>
          {commitConflicts.map((conflict, index) => <span key={`${conflict.conflict_type}-${conflict.session_id}-${index}`}>{describeConflict(conflict)}</span>)}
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
                      const entries = session ? draftEntries.filter((t) => t.session_id === session.session_id) : []
                      return (
                        <td key={d.day_id}>
                          {entries.length === 0 && !canManage && <span className="muted">—</span>}
                          {entries.map((e) => (
                            <button
                              key={e.timetable_id}
                              type="button"
                              className={`badge badge--info timetable-entry-button${selectedTimetableIds.includes(e.timetable_id) ? ' selected' : ''}`}
                              style={{ marginBottom: 4 }}
                              disabled={!canManage || commitMutation.isPending}
                              onClick={() => selectForSwap(e.timetable_id)}
                              aria-pressed={selectedTimetableIds.includes(e.timetable_id)}
                              title={canManage ? 'انقر لاختيار هذه الحصة للتبديل' : undefined}
                            >
                              {classSubjectLabel(e.class_subject_id)}
                            </button>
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
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [showAddDay, setShowAddDay] = useState(false)
  const [showAddSession, setShowAddSession] = useState(false)
  const [editingDayId, setEditingDayId] = useState<number | null>(null)
  const [editingSessionId, setEditingSessionId] = useState<number | null>(null)

  const daysQuery = useQuery({ queryKey: ['days'], queryFn: () => DaysApi.list() })
  const sessionsQuery = useQuery({ queryKey: ['sessions'], queryFn: () => SessionsApi.list({ page_size: 100 }) })

  const canManage = isAdmin || can('timetable.manage')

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
