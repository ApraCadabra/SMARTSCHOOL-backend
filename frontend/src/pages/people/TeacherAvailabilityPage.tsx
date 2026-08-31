import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { DaysApi, SessionsApi, TeachersApi } from '@/api/endpoints'
import type { SchoolDay, Session, Teacher, TeacherAvailability, WeekDay } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { DataTable, Pager, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { formatTime, weekdayLabel } from '@/lib/format'

const WEEK_ORDER: WeekDay[] = ['SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY']
const EMPTY_DAYS: SchoolDay[] = []
const EMPTY_SESSIONS: Session[] = []
const EMPTY_AVAILABILITY: TeacherAvailability[] = []

interface AvailabilityOverview {
  teacher: Teacher
  availability: TeacherAvailability[]
}

export function TeacherAvailabilityPage() {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [editor, setEditor] = useState<'add' | number | null>(null)
  const [dayId, setDayId] = useState<number | null>(null)
  const [page, setPage] = useState(1)

  const daysQuery = useQuery({ queryKey: ['days'], queryFn: () => DaysApi.list() })
  const sessionsQuery = useQuery({ queryKey: ['sessions'], queryFn: () => SessionsApi.list({ page_size: 200 }) })
  const myAvailabilityQuery = useQuery({
    queryKey: ['teacher-availability', 'me'],
    queryFn: () => TeachersApi.myAvailability(),
    enabled: !isAdmin,
  })
  const allAvailabilityQuery = useQuery({
    queryKey: ['teacher-availability', 'all', page, dayId],
    enabled: isAdmin,
    queryFn: async () => {
      const teachers = await TeachersApi.list({ page, page_size: 25 })
      return Promise.all(
        teachers.items.map(async (teacher) => ({
          teacher,
          availability: await TeachersApi.availability(teacher.teacher_id, dayId ?? undefined),
        })),
      ).then((items) => ({ items, meta: teachers.meta }))
    },
  })

  const replaceMutation = useMutation({
    mutationFn: TeachersApi.replaceMyAvailability,
    onSuccess: (availability) => {
      queryClient.setQueryData<TeacherAvailability[]>(['teacher-availability', 'me'], availability)
      push('تم حفظ التوفر بنجاح', 'success')
    },
    onError: (error) => push(extractApiError(error).message, 'danger'),
  })

  const daysById = useMemo(() => new Map((daysQuery.data ?? []).map((day) => [day.day_id, day])), [daysQuery.data])
  const sessionItems = sessionsQuery.data?.items
  const sessions = sessionItems ?? EMPTY_SESSIONS
  const sessionById = useMemo(
    () => new Map((sessionItems ?? []).map((session) => [session.session_id, session])),
    [sessionItems],
  )
  const sortSessionIds = (ids: number[]) => [...ids].sort((left, right) => compareSessions(left, right, sessionById, daysById))
  const sessionLabel = (sessionId: number) => formatSession(sessionById.get(sessionId), daysById)
  const canManage = can('timetable.manage')
  const myAvailability = myAvailabilityQuery.data ?? EMPTY_AVAILABILITY
  const filteredMyAvailability = dayId === null
    ? myAvailability
    : myAvailability.filter((availability) => sessionById.get(availability.session_id)?.day_id === dayId)
  const sortedMyAvailability = [...filteredMyAvailability].sort((left, right) => compareSessions(left.session_id, right.session_id, sessionById, daysById))
  const sortedDays = [...(daysQuery.data ?? EMPTY_DAYS)].sort(
    (left, right) => WEEK_ORDER.indexOf(left.day) - WEEK_ORDER.indexOf(right.day),
  )

  const saveSlot = (sessionId: number) => {
    const existingIds = myAvailability.map((availability) => availability.session_id)
    const nextIds =
      editor === 'add'
        ? sortSessionIds([...existingIds, sessionId])
        : sortSessionIds(existingIds.map((id) => (id === editor ? sessionId : id)))
    replaceMutation.mutate(nextIds, { onSuccess: () => setEditor(null) })
  }

  const removeSlot = (sessionId: number) => {
    replaceMutation.mutate(
      myAvailability.filter((availability) => availability.session_id !== sessionId).map((availability) => availability.session_id),
    )
  }

  const myColumns: Column<TeacherAvailability>[] = [
    {
      key: 'day',
      header: 'اليوم',
      render: (availability) => weekdayLabel(daysById.get(sessionById.get(availability.session_id)?.day_id ?? 0)?.day ?? '—'),
    },
    { key: 'time', header: 'الوقت', render: (availability) => formatSessionTime(sessionById.get(availability.session_id)) },
    {
      key: 'actions',
      header: 'إجراءات',
      width: '112px',
      render: (availability) =>
        canManage ? (
          <div style={{ display: 'flex', gap: 4 }}>
            <button className="icon-btn" onClick={() => setEditor(availability.session_id)} aria-label="تعديل التوفر">
              <Icon name="edit" width={15} height={15} />
            </button>
            <button className="icon-btn" onClick={() => removeSlot(availability.session_id)} disabled={replaceMutation.isPending} aria-label="حذف التوفر">
              <Icon name="trash" width={15} height={15} className="text-danger" />
            </button>
          </div>
        ) : (
          '—'
        ),
    },
  ]

  const overviewColumns: Column<AvailabilityOverview>[] = [
    {
      key: 'teacher',
      header: 'المعلم',
      render: ({ teacher }) => <strong>{teacher.user?.name ?? `المعلم #${teacher.teacher_id}`}</strong>,
    },
    {
      key: 'availability',
      header: 'أوقات التوفر',
      render: ({ availability }) => {
        const rows = [...availability].sort((left, right) => compareSessions(left.session_id, right.session_id, sessionById, daysById))
        if (rows.length === 0) return <span className="muted">لم يحدد أوقات توفر بعد</span>
        return (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
            {rows.map((row) => (
              <span key={row.session_id} className="badge badge--info">
                {sessionLabel(row.session_id)}
              </span>
            ))}
          </div>
        )
      },
    },
    { key: 'count', header: 'عدد الحصص', width: '100px', render: ({ availability }) => availability.length },
  ]

  const commonLoading = daysQuery.isLoading || sessionsQuery.isLoading

  return (
    <div>
      <PageHeader
        title={isAdmin ? 'توفر المعلمين' : 'أوقات توفري'}
        subtitle={isAdmin ? 'عرض أوقات التوفر التي حددها جميع المعلمين' : 'حدد الحصص التي تكون متاحاً فيها لتسهيل إعداد الجدول الدراسي'}
        actions={
          !isAdmin && canManage ? (
            <button className="btn btn--primary" onClick={() => setEditor('add')} disabled={sessions.length === 0}>
              <Icon name="plus" />
              إضافة وقت توفر
            </button>
          ) : undefined
        }
      />

      <div style={{ marginBottom: 16, maxWidth: 260 }}>
        <Field label="تصفية حسب اليوم">
          <select
            className="input"
            value={dayId ?? ''}
            onChange={(event) => {
              setDayId(event.target.value === '' ? null : Number(event.target.value))
              setPage(1)
            }}
          >
            <option value="">كل الأيام</option>
            {sortedDays.map((day) => (
              <option key={day.day_id} value={day.day_id}>
                {weekdayLabel(day.day)}
              </option>
            ))}
          </select>
        </Field>
      </div>

      {!isAdmin && !canManage && (
        <div className="banner banner--info">يمكنك عرض أوقات توفرك، لكنك تحتاج إلى صلاحية إدارة الجدول لتعديلها.</div>
      )}

      {isAdmin ? (
        <>
          {allAvailabilityQuery.isError && <div className="banner banner--danger">{extractApiError(allAvailabilityQuery.error).message}</div>}
          <DataTable
            columns={overviewColumns}
            rows={allAvailabilityQuery.data?.items ?? []}
            rowKey={({ teacher }) => teacher.teacher_id}
            isLoading={commonLoading || allAvailabilityQuery.isLoading}
            emptyTitle="لا يوجد معلمون مسجّلون بعد"
            emptyHint="ستظهر أوقات التوفر هنا بعد إضافة ملفات المعلمين."
          />
          {allAvailabilityQuery.data && <Pager meta={allAvailabilityQuery.data.meta} onPageChange={setPage} />}
        </>
      ) : (
        <>
          {myAvailabilityQuery.isError && <div className="banner banner--danger">{extractApiError(myAvailabilityQuery.error).message}</div>}
          <DataTable
            columns={myColumns}
            rows={sortedMyAvailability}
            rowKey={(availability) => availability.session_id}
            isLoading={commonLoading || myAvailabilityQuery.isLoading}
            emptyTitle="لم تحدد أوقات توفر بعد"
            emptyHint={canManage ? 'أضف الحصص التي تستطيع التدريس فيها.' : undefined}
          />
        </>
      )}

      {editor !== null && (
        <AvailabilitySlotDrawer
          key={editor}
          title={editor === 'add' ? 'إضافة وقت توفر' : 'تعديل وقت التوفر'}
          sessions={sessions}
          days={daysQuery.data ?? EMPTY_DAYS}
          currentSessionId={editor === 'add' ? undefined : editor}
          unavailableSessionIds={myAvailability.map((availability) => availability.session_id)}
          onClose={() => setEditor(null)}
          onSave={saveSlot}
          isSaving={replaceMutation.isPending}
        />
      )}
    </div>
  )
}

function AvailabilitySlotDrawer({
  title,
  sessions,
  days,
  currentSessionId,
  unavailableSessionIds,
  onClose,
  onSave,
  isSaving,
}: {
  title: string
  sessions: Session[]
  days: SchoolDay[]
  currentSessionId?: number
  unavailableSessionIds: number[]
  onClose: () => void
  onSave: (sessionId: number) => void
  isSaving: boolean
}) {
  const daysById = useMemo(() => new Map(days.map((day) => [day.day_id, day])), [days])
  const options = useMemo(() => {
    const sessionsById = new Map(sessions.map((session) => [session.session_id, session]))
    return [...sessions]
      .filter((session) => session.session_id === currentSessionId || !unavailableSessionIds.includes(session.session_id))
      .sort((left, right) => compareSessions(left.session_id, right.session_id, sessionsById, daysById))
  }, [sessions, daysById, currentSessionId, unavailableSessionIds])
  const [sessionId, setSessionId] = useState<number | null>(currentSessionId ?? options[0]?.session_id ?? null)

  return (
    <Drawer
      title={title}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose} disabled={isSaving}>
            إلغاء
          </button>
          <button className="btn btn--primary" onClick={() => sessionId && onSave(sessionId)} disabled={!sessionId || isSaving}>
            {isSaving ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {options.length === 0 ? (
        <div className="banner banner--info">لقد أضفت كل الحصص المتاحة بالفعل.</div>
      ) : (
        <Field label="الحصة الزمنية">
          <select className="input" value={sessionId ?? ''} onChange={(event) => setSessionId(Number(event.target.value))}>
            {options.map((session) => (
              <option key={session.session_id} value={session.session_id}>
                {formatSession(session, daysById)}
              </option>
            ))}
          </select>
        </Field>
      )}
    </Drawer>
  )
}

function compareSessions(
  leftId: number,
  rightId: number,
  sessionsById: Map<number, Session>,
  daysById: Map<number, SchoolDay>,
) {
  const left = sessionsById.get(leftId)
  const right = sessionsById.get(rightId)
  const leftDay = left ? WEEK_ORDER.indexOf(daysById.get(left.day_id)?.day ?? 'SUNDAY') : Number.MAX_SAFE_INTEGER
  const rightDay = right ? WEEK_ORDER.indexOf(daysById.get(right.day_id)?.day ?? 'SUNDAY') : Number.MAX_SAFE_INTEGER
  return leftDay - rightDay || (left?.start_time ?? '').localeCompare(right?.start_time ?? '') || leftId - rightId
}

function formatSession(session: Session | undefined, daysById: Map<number, SchoolDay>) {
  if (!session) return 'حصة غير معروفة'
  return `${weekdayLabel(daysById.get(session.day_id)?.day ?? '—')} · ${formatSessionTime(session)}`
}

function formatSessionTime(session: Session | undefined) {
  if (!session) return '—'
  return `${formatTime(session.start_time)}–${formatTime(session.end_time)}`
}
