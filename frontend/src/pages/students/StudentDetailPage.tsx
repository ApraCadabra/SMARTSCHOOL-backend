import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useParams } from 'react-router-dom'

import { extractApiError } from '@/api/client'
import { AttachmentsApi, EnrollmentsApi, GuardiansApi, StudentsApi } from '@/api/endpoints'
import type { Gender } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { AttendanceBadge, VerifiedBadge } from '@/components/ui/Badge'
import { ConfirmDialog } from '@/components/ui/ConfirmDialog'
import { Drawer } from '@/components/ui/Drawer'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { formatBytes, formatDate } from '@/lib/format'
import { loadAcademicYearOptions, loadClassOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'

const GENDER_LABEL: Record<string, string> = { MALE: 'ذكر', FEMALE: 'أنثى' }
type Tab = 'overview' | 'enrollment' | 'attendance' | 'attachments' | 'report'

export function StudentDetailPage() {
  const { studentId } = useParams()
  const id = Number(studentId)
  const navigate = useNavigate()
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [tab, setTab] = useState<Tab>('overview')
  const [showEdit, setShowEdit] = useState(false)

  const studentQuery = useQuery({ queryKey: ['student', id], queryFn: () => StudentsApi.get(id) })
  const guardianQuery = useQuery({
    queryKey: ['guardian', studentQuery.data?.guardian_id],
    queryFn: () => GuardiansApi.get(studentQuery.data!.guardian_id),
    enabled: !!studentQuery.data,
  })

  const verifyMutation = useMutation({
    mutationFn: () => StudentsApi.verify(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      push('تم توثيق سجل الطالب', 'success')
    },
  })

  if (studentQuery.isLoading) {
    return (
      <div className="loading-row">
        <span className="spinner" />
      </div>
    )
  }

  const student = studentQuery.data
  if (!student) return null

  return (
    <div>
      <button className="btn btn--ghost btn--sm" onClick={() => navigate('/students')} style={{ marginBottom: 12 }}>
        <Icon name="chevron-start" width={14} height={14} />
        رجوع لقائمة الطلاب
      </button>

      <PageHeader
        title={student.name}
        subtitle={`${GENDER_LABEL[student.gender] ?? student.gender} · مولود في ${formatDate(student.date_of_birth)}`}
        actions={
          <>
            <VerifiedBadge verified={student.is_verified} />
            {(isAdmin || can('students.manage')) && (
              <button className="btn btn--secondary btn--sm" onClick={() => setShowEdit(true)}>
                <Icon name="edit" width={14} height={14} />
                تعديل البيانات
              </button>
            )}
            {!student.is_verified && (isAdmin || can('students.verify')) && (
              <button className="btn btn--secondary btn--sm" onClick={() => verifyMutation.mutate()} disabled={verifyMutation.isPending}>
                <Icon name="check" width={14} height={14} />
                توثيق السجل
              </button>
            )}
          </>
        }
      />

      <div className="tabs">
        <button className={`tab${tab === 'overview' ? ' active' : ''}`} onClick={() => setTab('overview')}>
          نظرة عامة
        </button>
        <button className={`tab${tab === 'enrollment' ? ' active' : ''}`} onClick={() => setTab('enrollment')}>
          التسجيل في الفصول
        </button>
        <button className={`tab${tab === 'attendance' ? ' active' : ''}`} onClick={() => setTab('attendance')}>
          سجل الحضور
        </button>
        <button className={`tab${tab === 'attachments' ? ' active' : ''}`} onClick={() => setTab('attachments')}>
          المرفقات
        </button>
        <button className={`tab${tab === 'report' ? ' active' : ''}`} onClick={() => setTab('report')}>
          كشف الدرجات
        </button>
      </div>

      {tab === 'overview' && (
        <div className="card" style={{ maxWidth: 560 }}>
          <div className="card__body stack-sm">
            <div className="flex-between">
              <span className="muted">الاسم الكامل</span>
              <strong>{student.name}</strong>
            </div>
            <div className="flex-between">
              <span className="muted">الجنس</span>
              <strong>{GENDER_LABEL[student.gender]}</strong>
            </div>
            <div className="flex-between">
              <span className="muted">تاريخ الميلاد</span>
              <strong className="mono-num">{formatDate(student.date_of_birth)}</strong>
            </div>
            <div className="flex-between">
              <span className="muted">العنوان</span>
              <strong>{student.address || '—'}</strong>
            </div>
            <div className="divider" />
            <div className="flex-between">
              <span className="muted">ولي الأمر</span>
              <strong>{guardianQuery.data?.user?.name ?? '...'}</strong>
            </div>
            <div className="flex-between">
              <span className="muted">هاتف ولي الأمر</span>
              <strong className="mono-num">{guardianQuery.data?.user?.phone_number ?? '—'}</strong>
            </div>
            <div className="flex-between">
              <span className="muted">بريد ولي الأمر</span>
              <strong>{guardianQuery.data?.user?.email ?? '—'}</strong>
            </div>
          </div>
        </div>
      )}

      {tab === 'enrollment' && <EnrollmentTab studentId={id} />}
      {tab === 'attendance' && <AttendanceTab studentId={id} />}
      {tab === 'attachments' && <AttachmentsTab studentId={id} />}
      {tab === 'report' && <ReportCardTab studentId={id} studentName={student.name} />}

      {showEdit && <StudentEditDrawer student={student} onClose={() => setShowEdit(false)} />}
    </div>
  )
}

function StudentEditDrawer({
  student,
  onClose,
}: {
  student: { student_id: number; name: string; gender: Gender; date_of_birth: string; address: string | null }
  onClose: () => void
}) {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [name, setName] = useState(student.name)
  const [gender, setGender] = useState<Gender>(student.gender)
  const [dob, setDob] = useState(student.date_of_birth)
  const [address, setAddress] = useState(student.address ?? '')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () =>
      StudentsApi.update(student.student_id, { name, gender, date_of_birth: dob, address: address || null }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['student', student.student_id] })
      queryClient.invalidateQueries({ queryKey: ['students'] })
      push('تم تحديث بيانات الطالب', 'success')
      onClose()
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  return (
    <Drawer
      title="تعديل بيانات الطالب"
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button className="btn btn--primary" disabled={!name.trim() || !dob || mutation.isPending} onClick={() => mutation.mutate()}>
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      <Field label="الاسم الكامل">
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <div className="form-grid">
        <Field label="الجنس">
          <select className="input" value={gender} onChange={(e) => setGender(e.target.value as Gender)}>
            <option value="MALE">ذكر</option>
            <option value="FEMALE">أنثى</option>
          </select>
        </Field>
        <Field label="تاريخ الميلاد">
          <input className="input" type="date" value={dob} onChange={(e) => setDob(e.target.value)} />
        </Field>
      </div>
      <Field label="العنوان" hint="اختياري">
        <input className="input" value={address} onChange={(e) => setAddress(e.target.value)} />
      </Field>
    </Drawer>
  )
}

function EnrollmentTab({ studentId }: { studentId: number }) {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { className } = useDirectory()
  const [pickedClass, setPickedClass] = useState<SearchOption | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [movingId, setMovingId] = useState<number | null>(null)
  const [moveTarget, setMoveTarget] = useState<SearchOption | null>(null)
  const [toRemove, setToRemove] = useState<number | null>(null)
  const canManage = isAdmin || can('enrollments.manage')

  const query = useQuery({
    queryKey: ['student-enrollments', studentId],
    queryFn: () => StudentsApi.enrollments(studentId),
  })

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['student-enrollments', studentId] })

  const mutation = useMutation({
    mutationFn: (classId: number) => EnrollmentsApi.create({ student_id: studentId, class_id: classId }),
    onSuccess: () => {
      invalidate()
      setPickedClass(null)
      push('تم تسجيل الطالب في الفصل', 'success')
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  const moveMutation = useMutation({
    mutationFn: (data: { enrollmentId: number; classId: number }) =>
      EnrollmentsApi.update(data.enrollmentId, { class_id: data.classId }),
    onSuccess: () => {
      invalidate()
      push('تم نقل الطالب إلى الفصل الجديد', 'success')
      setMovingId(null)
      setMoveTarget(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const removeMutation = useMutation({
    mutationFn: (enrollmentId: number) => EnrollmentsApi.remove(enrollmentId),
    onSuccess: () => {
      invalidate()
      push('تم إلغاء تسجيل الطالب من الفصل', 'success')
      setToRemove(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  return (
    <div className="card">
      {canManage && (
        <div className="table-toolbar" style={{ gap: 10 }}>
          <div style={{ width: 260 }}>
            <SearchSelect value={pickedClass} onChange={setPickedClass} loadOptions={loadClassOptions} placeholder="اختر فصلاً للتسجيل" />
          </div>
          <button
            className="btn btn--primary btn--sm"
            disabled={!pickedClass || mutation.isPending}
            onClick={() => pickedClass && mutation.mutate(pickedClass.value)}
          >
            تسجيل
          </button>
          {error && <span className="error">{error}</span>}
        </div>
      )}
      <div className="card__body">
        {query.isLoading && (
          <div className="loading-row">
            <span className="spinner" />
          </div>
        )}
        {query.data?.length === 0 && <p className="muted">لا يوجد سجل تسجيل لهذا الطالب بعد.</p>}
        <ul className="stack-sm">
          {query.data?.map((e) => (
            <li key={e.enrollment_id} style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
              {movingId === e.enrollment_id ? (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <div style={{ width: 220 }}>
                    <SearchSelect value={moveTarget} onChange={setMoveTarget} loadOptions={loadClassOptions} placeholder="اختر الفصل الجديد" />
                  </div>
                  <button
                    className="btn btn--primary btn--sm"
                    disabled={!moveTarget || moveMutation.isPending}
                    onClick={() => moveTarget && moveMutation.mutate({ enrollmentId: e.enrollment_id, classId: moveTarget.value })}
                  >
                    نقل
                  </button>
                  <button className="btn btn--ghost btn--sm" onClick={() => { setMovingId(null); setMoveTarget(null) }}>
                    إلغاء
                  </button>
                </div>
              ) : (
                <div className="flex-between">
                  <span>{className(e.class_id)}</span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <span className="muted mono-num">تسجيل #{e.enrollment_id}</span>
                    {canManage && (
                      <>
                        <button className="icon-btn" title="نقل لفصل آخر" onClick={() => setMovingId(e.enrollment_id)}>
                          <Icon name="edit" width={13} height={13} />
                        </button>
                        <button className="icon-btn" title="إلغاء التسجيل" onClick={() => setToRemove(e.enrollment_id)}>
                          <Icon name="trash" width={13} height={13} className="text-danger" />
                        </button>
                      </>
                    )}
                  </div>
                </div>
              )}
            </li>
          ))}
        </ul>
      </div>

      {toRemove !== null && (
        <ConfirmDialog
          title="إلغاء تسجيل الطالب"
          message="سيتم إلغاء تسجيل الطالب من هذا الفصل."
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toRemove)}
          onCancel={() => setToRemove(null)}
        />
      )}
    </div>
  )
}

function AttendanceTab({ studentId }: { studentId: number }) {
  const query = useQuery({
    queryKey: ['student-attendance', studentId],
    queryFn: () => StudentsApi.attendance(studentId, {}),
  })

  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>التاريخ</th>
            <th>الحالة</th>
            <th>السبب</th>
            <th>وقت الوصول</th>
          </tr>
        </thead>
        <tbody>
          {query.data?.map((row) => (
            <tr key={`${row.date}-${row.student_id}`}>
              <td className="mono-num">{formatDate(row.date)}</td>
              <td>
                <AttendanceBadge status={row.status} />
              </td>
              <td>{row.reason || '—'}</td>
              <td className="mono-num">{row.arrival_time ?? '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {query.isLoading && (
        <div className="loading-row">
          <span className="spinner" />
        </div>
      )}
      {query.data?.length === 0 && <div className="empty-state">لا يوجد سجل حضور بعد</div>}
    </div>
  )
}

function AttachmentsTab({ studentId }: { studentId: number }) {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [uploading, setUploading] = useState(false)

  const query = useQuery({
    queryKey: ['student-attachments', studentId],
    queryFn: () => AttachmentsApi.list('students', studentId),
  })

  async function onUpload(file: File) {
    setUploading(true)
    try {
      await AttachmentsApi.upload('students', studentId, file)
      queryClient.invalidateQueries({ queryKey: ['student-attachments', studentId] })
      push('تم رفع المرفق بنجاح', 'success')
    } catch (err) {
      push(extractApiError(err).message, 'danger')
    } finally {
      setUploading(false)
    }
  }

  const [toDelete, setToDelete] = useState<{ attachment_id: number; original_name: string } | null>(null)

  const removeMutation = useMutation({
    mutationFn: (attachmentId: number) => AttachmentsApi.remove(attachmentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['student-attachments', studentId] })
      push('تم حذف المرفق', 'success')
      setToDelete(null)
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const [downloadingId, setDownloadingId] = useState<number | null>(null)

  async function onDownload(attachmentId: number, originalName: string) {
    setDownloadingId(attachmentId)
    try {
      const response = await AttachmentsApi.content(attachmentId)
      const url = URL.createObjectURL(response.data as Blob)
      const link = document.createElement('a')
      link.href = url
      link.download = originalName
      link.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      push(extractApiError(err).message, 'danger')
    } finally {
      setDownloadingId(null)
    }
  }

  return (
    <div className="card">
      {(isAdmin || can('attachments.manage')) && (
        <div className="table-toolbar">
          <label className="btn btn--secondary btn--sm" style={{ cursor: 'pointer' }}>
            <Icon name="upload" width={14} height={14} />
            {uploading ? 'جارٍ الرفع...' : 'رفع مستند (شهادة ميلاد، إلخ)'}
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              hidden
              disabled={uploading}
              onChange={(e) => {
                const file = e.target.files?.[0]
                if (file) onUpload(file)
                e.target.value = ''
              }}
            />
          </label>
        </div>
      )}
      <div className="card__body">
        {query.data?.length === 0 && <p className="muted">لا توجد مرفقات لهذا الطالب.</p>}
        <ul className="stack-sm">
          {query.data?.map((a) => (
            <li key={a.attachment_id} className="flex-between" style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Icon name="file" width={16} height={16} className="muted" />
                <div>
                  <div style={{ fontWeight: 600, fontSize: 13 }}>{a.original_name}</div>
                  <div className="muted" style={{ fontSize: 11.5 }}>
                    {formatBytes(a.size)}
                  </div>
                </div>
              </div>
              <div style={{ display: 'flex', gap: 6 }}>
                <button
                  className="btn btn--ghost btn--sm"
                  onClick={() => onDownload(a.attachment_id, a.original_name)}
                  disabled={downloadingId === a.attachment_id}
                >
                  <Icon name="download" width={14} height={14} />
                </button>
                {(isAdmin || can('attachments.manage')) && (
                  <button className="icon-btn" onClick={() => setToDelete(a)}>
                    <Icon name="trash" width={14} height={14} className="text-danger" />
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      </div>

      {toDelete && (
        <ConfirmDialog
          title="حذف المرفق"
          message={`سيتم حذف الملف "${toDelete.original_name}" نهائياً ولا يمكن التراجع عن ذلك.`}
          danger
          busy={removeMutation.isPending}
          onConfirm={() => removeMutation.mutate(toDelete.attachment_id)}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}

function ReportCardTab({ studentId, studentName }: { studentId: number; studentName: string }) {
  const [year, setYear] = useState<SearchOption | null>(null)
  const [semester, setSemester] = useState<1 | 2>(1)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function download() {
    if (!year) {
      setError('اختر العام الدراسي أولاً')
      return
    }
    setError(null)
    setBusy(true)
    try {
      const response = await StudentsApi.reportCard(studentId, year.value, semester)
      const url = URL.createObjectURL(response.data as Blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `كشف-درجات-${studentName}.pdf`
      link.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(extractApiError(err).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card" style={{ maxWidth: 460 }}>
      <div className="card__header">
        <h2>إصدار كشف الدرجات</h2>
      </div>
      <div className="card__body stack-sm">
        {error && <div className="banner banner--danger">{error}</div>}
        <div className="field">
          <label>العام الدراسي</label>
          <SearchSelect value={year} onChange={setYear} loadOptions={loadAcademicYearOptions} placeholder="اختر العام الدراسي" />
        </div>
        <div className="field">
          <label>الفصل الدراسي</label>
          <select className="input" value={semester} onChange={(e) => setSemester(Number(e.target.value) as 1 | 2)}>
            <option value={1}>الفصل الأول</option>
            <option value={2}>الفصل الثاني</option>
          </select>
        </div>
        <button className="btn btn--primary" onClick={download} disabled={busy} style={{ alignSelf: 'flex-start' }}>
          <Icon name="download" width={15} height={15} />
          {busy ? 'جارٍ التجهيز...' : 'تنزيل كشف الدرجات PDF'}
        </button>
      </div>
    </div>
  )
}
