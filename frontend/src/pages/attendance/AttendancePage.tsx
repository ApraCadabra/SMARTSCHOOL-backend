import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { AcademicYearsApi, AttachmentsApi, AttendanceApi, ClassesApi } from '@/api/endpoints'
import type { Attachment, AttendanceException, AttendanceStatus, StudentAttendanceStatusValue } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { AttachmentDownloadButton } from '@/components/ui/AttachmentDownloadButton'
import { Badge } from '@/components/ui/Badge'
import { DataTable, Pager, type Column } from '@/components/ui/DataTable'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { formatDate, todayIso } from '@/lib/format'
import { loadClassOptions, loadStudentOptions } from '@/lib/pickers'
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

const EXCEPTION_STATUS_LABELS: Record<AttendanceStatus, string> = {
  ABSENT: 'غائب',
  EXCUSED_ABSENCE: 'غياب بعذر',
  LATE: 'متأخر',
}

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

      <AttendanceExceptionsPanel />
    </div>
  )
}

function AttendanceExceptionsPanel() {
  const { can, isAdmin } = useAuth()
  const { studentName } = useDirectory()
  const [page, setPage] = useState(1)
  const [showCreate, setShowCreate] = useState(false)
  const [toEdit, setToEdit] = useState<AttendanceException | null>(null)
  const canManage = isAdmin || can('attendance.override')
  const canManageAttachments = isAdmin || can('attachments.manage')
  const canReadAttachments = isAdmin || can('attachments.read')

  const query = useQuery({
    queryKey: ['attendance-exceptions', page],
    queryFn: () => AttendanceApi.list({ page, page_size: 25 }),
  })
  const attachmentsQuery = useQuery({
    queryKey: ['attendance-exception-attachments'],
    queryFn: () => AttachmentsApi.list('attendance_exceptions'),
    enabled: canReadAttachments,
  })
  const attachmentsByException = new Map(
    [...(attachmentsQuery.data ?? [])]
      .reverse()
      .map((attachment) => [attachment.foreign_key_id, attachment]),
  )

  const columns: Column<AttendanceException>[] = [
    { key: 'student', header: 'الطالب', render: (row) => studentName(row.student_id) },
    { key: 'date', header: 'التاريخ', render: (row) => <span className="mono-num">{formatDate(row.date)}</span> },
    {
      key: 'status',
      header: 'الحالة',
      render: (row) => (
        <Badge tone={row.status === 'ABSENT' ? 'danger' : row.status === 'LATE' ? 'accent' : 'info'}>
          {EXCEPTION_STATUS_LABELS[row.status]}
        </Badge>
      ),
    },
    {
      key: 'details',
      header: 'التفاصيل',
      render: (row) => row.reason || row.arrival_time || <span className="muted">—</span>,
    },
    {
      key: 'attachment',
      header: 'المرفق',
      render: (row) => {
        const attachment = attachmentsByException.get(row.attendance_exception_id)
        if (!canReadAttachments) return <span className="muted">—</span>
        if (attachmentsQuery.isLoading) return <span className="spinner" />
        if (attachmentsQuery.isError) return <span className="text-danger">تعذّر تحميل الملف</span>
        return attachment ? <AttachmentDownloadButton attachment={attachment} /> : <span className="muted">لا يوجد ملف</span>
      },
    },
    {
      key: 'actions',
      header: '',
      width: '48px',
      render: (row) =>
        (canManage || canManageAttachments) && (
          <button className="icon-btn" onClick={() => setToEdit(row)}>
            <Icon name="edit" width={14} height={14} />
          </button>
        ),
    },
  ]

  return (
    <section style={{ marginTop: 28 }}>
      <div className="page__actions" style={{ marginBottom: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: 18 }}>سجل الغياب والتأخر</h2>
          <p className="muted" style={{ margin: '4px 0 0' }}>السجل التاريخي لحالات الحضور الاستثنائية ومرفقاتها</p>
        </div>
        {canManage && (
          <button className="btn btn--primary btn--sm" onClick={() => setShowCreate(true)}>
            <Icon name="plus" width={14} height={14} />
            إضافة حالة
          </button>
        )}
      </div>

      <DataTable
        columns={columns}
        rows={query.data?.items ?? []}
        rowKey={(row) => row.attendance_exception_id}
        isLoading={query.isLoading}
        emptyTitle="لا توجد حالات غياب أو تأخر مسجّلة"
      />
      {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}

      {showCreate && <AttendanceExceptionDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && (
        <AttendanceExceptionDrawer
          exception={toEdit}
          existingAttachment={attachmentsByException.get(toEdit.attendance_exception_id)}
          onClose={() => setToEdit(null)}
        />
      )}
    </section>
  )
}

function AttendanceExceptionDrawer({
  exception,
  existingAttachment,
  onClose,
}: {
  exception?: AttendanceException
  existingAttachment?: Attachment
  onClose: () => void
}) {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { studentName } = useDirectory()
  const isEdit = Boolean(exception)
  const canEditDetails = isAdmin || can('attendance.override')
  const canUploadAttachment = isAdmin || can('attachments.manage')
  const [student, setStudent] = useState<SearchOption | null>(
    exception
      ? { value: exception.student_id, label: studentName(exception.student_id) }
      : null,
  )
  const [date, setDate] = useState(exception?.date ?? todayIso())
  const [status, setStatus] = useState<AttendanceStatus>(exception?.status ?? 'ABSENT')
  const [reason, setReason] = useState(exception?.reason ?? '')
  const [arrivalTime, setArrivalTime] = useState(exception?.arrival_time ?? '')
  const [attachment, setAttachment] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: async () => {
      const values = {
        status,
        reason: status === 'EXCUSED_ABSENCE' ? reason.trim() : null,
        arrival_time: status === 'LATE' ? arrivalTime || null : null,
      }
      if (isEdit) {
        if (canEditDetails) {
          await AttendanceApi.update(exception!.attendance_exception_id, values)
        }
        if (!attachment) return false
        await AttachmentsApi.upload(
          'attendance_exceptions',
          exception!.attendance_exception_id,
          attachment,
        )
        if (existingAttachment) {
          try {
            await AttachmentsApi.remove(existingAttachment.attachment_id)
          } catch {
            return true
          }
        }
        return false
      }

      const created = await AttendanceApi.create({
        student_id: student!.value,
        date,
        ...values,
      })
      if (!attachment) return false
      try {
        await AttachmentsApi.upload(
          'attendance_exceptions',
          created.attendance_exception_id,
          attachment,
        )
      } catch (uploadError) {
        try {
          await AttendanceApi.remove(created.attendance_exception_id)
        } catch {
          throw new Error('تم إنشاء حالة الحضور، لكن تعذّر رفع مرفقها أو التراجع عن إنشائها. يرجى مراجعة السجل.')
        }
        throw uploadError
      }
      return false
    },
    onSuccess: (cleanupFailed) => {
      queryClient.invalidateQueries({ queryKey: ['attendance-exceptions'] })
      queryClient.invalidateQueries({ queryKey: ['attendance-exception-attachments'] })
      push(
        isEdit
          ? canEditDetails
            ? 'تم تحديث حالة الحضور'
            : 'تم تحديث مرفق حالة الحضور'
          : 'تمت إضافة حالة الحضور',
        'success',
      )
      if (cleanupFailed) push('تم رفع المرفق الجديد، لكن تعذّر حذف النسخة السابقة.')
      onClose()
    },
    onError: (mutationError) => {
      queryClient.invalidateQueries({ queryKey: ['attendance-exceptions'] })
      queryClient.invalidateQueries({ queryKey: ['attendance-exception-attachments'] })
      const apiError = extractApiError(mutationError)
      setError(
        apiError.statusCode === 0 && mutationError instanceof Error
          ? mutationError.message
          : apiError.message,
      )
    },
  })

  const canSubmit = Boolean(
    (isEdit ? canEditDetails || attachment : student) &&
      date &&
      (status !== 'EXCUSED_ABSENCE' || reason.trim()) &&
      (status !== 'LATE' || arrivalTime),
  )

  return (
    <Drawer
      title={isEdit ? 'تعديل حالة حضور' : 'إضافة حالة حضور'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>إلغاء</button>
          <button
            className="btn btn--primary"
            disabled={!canSubmit || mutation.isPending}
            onClick={() => mutation.mutate()}
          >
            {mutation.isPending ? (attachment ? 'جارٍ الحفظ والرفع...' : 'جارٍ الحفظ...') : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="الطالب">
        {isEdit ? (
          <input className="input" value={student?.label ?? ''} disabled />
        ) : (
          <SearchSelect value={student} onChange={setStudent} loadOptions={loadStudentOptions} placeholder="اختر الطالب" />
        )}
      </Field>
      <div className="form-grid">
        <Field label="التاريخ">
          <input className="input" type="date" value={date} max={todayIso()} disabled={isEdit} onChange={(event) => setDate(event.target.value)} />
        </Field>
        <Field label="الحالة">
          <select className="input" value={status} disabled={isEdit && !canEditDetails} onChange={(event) => setStatus(event.target.value as AttendanceStatus)}>
            <option value="ABSENT">غائب</option>
            <option value="EXCUSED_ABSENCE">غياب بعذر</option>
            <option value="LATE">متأخر</option>
          </select>
        </Field>
      </div>
      {status === 'EXCUSED_ABSENCE' && (
        <Field label="سبب الغياب">
          <input className="input" value={reason} disabled={isEdit && !canEditDetails} onChange={(event) => setReason(event.target.value)} />
        </Field>
      )}
      {status === 'LATE' && (
        <Field label="وقت الوصول">
          <input className="input" type="time" value={arrivalTime} disabled={isEdit && !canEditDetails} onChange={(event) => setArrivalTime(event.target.value)} />
        </Field>
      )}
      {canUploadAttachment && (
        <Field
          label={isEdit ? (existingAttachment ? 'استبدال مرفق الحالة (اختياري)' : 'إضافة مرفق للحالة (اختياري)') : 'مرفق الحالة (اختياري)'}
          hint={existingAttachment ? `الملف الحالي: ${existingAttachment.original_name}` : 'PDF أو صورة بصيغة JPG أو PNG أو GIF أو WEBP'}
        >
          <input
            className="input"
            type="file"
            accept=".pdf,.jpg,.jpeg,.png,.gif,.webp"
            onChange={(event) => setAttachment(event.target.files?.[0] ?? null)}
          />
        </Field>
      )}
    </Drawer>
  )
}
