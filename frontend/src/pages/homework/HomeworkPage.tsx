import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { AttachmentsApi, HomeworkApi, StudentHomeworkApi } from '@/api/endpoints'
import type { Attachment, Homework, StudentHomework } from '@/api/types'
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
import { loadClassSubjectOptions } from '@/lib/pickers'
import { useDirectory } from '@/lib/useDirectory'

export function HomeworkPage() {
  const { can, isAdmin } = useAuth()
  const [page, setPage] = useState(1)
  const [showCreate, setShowCreate] = useState(false)
  const [toEdit, setToEdit] = useState<Homework | null>(null)
  const [expanded, setExpanded] = useState<number | null>(null)
  const canManage = isAdmin || can('homework.manage')
  const canReadAttachments = isAdmin || can('attachments.read')
  const query = useQuery({
    queryKey: ['homework', page],
    queryFn: () => HomeworkApi.list({ page, page_size: 25 }),
  })
  const attachmentsQuery = useQuery({
    queryKey: ['homework-attachments'],
    queryFn: () => AttachmentsApi.list('homeworks'),
    enabled: canReadAttachments,
  })
  const attachmentsByHomework = new Map(
    [...(attachmentsQuery.data ?? [])]
      .reverse()
      .map((attachment) => [attachment.foreign_key_id, attachment]),
  )

  const columns: Column<Homework>[] = [
    { key: 'details', header: 'الواجب', render: (h) => <strong>{h.details}</strong> },
    { key: 'date', header: 'تاريخ التسليم', render: (h) => <span className="mono-num">{formatDate(h.date)}</span> },
    { key: 'semester', header: 'الفصل الدراسي', render: (h) => <Badge tone="neutral">الفصل {h.semester}</Badge> },
    {
      key: 'attachment',
      header: 'ملف الواجب',
      render: (h) => {
        const attachment = attachmentsByHomework.get(h.homework_id)
        if (!canReadAttachments) return <span className="muted">—</span>
        if (attachmentsQuery.isLoading) return <span className="spinner" />
        if (attachmentsQuery.isError) return <span className="text-danger">تعذّر تحميل الملف</span>
        return attachment ? <AttachmentDownloadButton attachment={attachment} /> : <span className="muted">لا يوجد ملف</span>
      },
    },
    {
      key: 'actions',
      header: '',
      width: '85px',
      render: (h) => (
        <div style={{ display: 'flex', gap: 4, justifyContent: 'flex-end' }}>
          {canManage && (
            <button className="icon-btn" onClick={(e) => { e.stopPropagation(); setToEdit(h) }}>
              <Icon name="edit" width={14} height={14} />
            </button>
          )}
          <button className="icon-btn" onClick={(e) => { e.stopPropagation(); setExpanded(expanded === h.homework_id ? null : h.homework_id) }}>
            <Icon name="chevron-down" width={14} height={14} style={{ transform: expanded === h.homework_id ? 'rotate(180deg)' : undefined }} />
          </button>
        </div>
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
      {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}

      {expanded !== null && <HomeworkCompletion homeworkId={expanded} onClose={() => setExpanded(null)} />}

      {showCreate && <HomeworkFormDrawer onClose={() => setShowCreate(false)} />}
      {toEdit && (
        <HomeworkFormDrawer
          homework={toEdit}
          existingAttachment={attachmentsByHomework.get(toEdit.homework_id)}
          onClose={() => setToEdit(null)}
        />
      )}
    </div>
  )
}

function HomeworkCompletion({ homeworkId, onClose }: { homeworkId: number; onClose: () => void }) {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const { studentName } = useDirectory()
  const [page, setPage] = useState(1)
  const [uploadingId, setUploadingId] = useState<number | null>(null)
  const canManage = isAdmin || can('homework.manage')
  const canManageAttachments = isAdmin || can('attachments.manage')
  const canReadAttachments = isAdmin || can('attachments.read')
  const query = useQuery({
    queryKey: ['homework-students', homeworkId, page],
    queryFn: () => HomeworkApi.students(homeworkId, { page, page_size: 20 }),
  })
  const attachmentsQuery = useQuery({
    queryKey: ['student-homework-attachments', homeworkId],
    queryFn: () => AttachmentsApi.list('student_homeworks'),
    enabled: canReadAttachments,
  })
  const attachmentsBySubmission = new Map(
    [...(attachmentsQuery.data ?? [])]
      .reverse()
      .map((attachment) => [attachment.foreign_key_id, attachment]),
  )

  const toggleMutation = useMutation({
    mutationFn: ({ studentId, done }: { studentId: number; done: boolean }) =>
      StudentHomeworkApi.setCompleted(homeworkId, studentId, done),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['homework-students', homeworkId] }),
  })

  async function uploadSubmission(
    submission: StudentHomework,
    file: File,
  ) {
    setUploadingId(submission.student_homework_id)
    const previous = attachmentsBySubmission.get(submission.student_homework_id)
    try {
      await AttachmentsApi.upload(
        'student_homeworks',
        submission.student_homework_id,
        file,
      )
      let cleanupFailed = false
      if (previous) {
        try {
          await AttachmentsApi.remove(previous.attachment_id)
        } catch {
          cleanupFailed = true
        }
      }
      queryClient.invalidateQueries({
        queryKey: ['student-homework-attachments', homeworkId],
      })
      push(previous ? 'تم استبدال ملف تسليم الطالب' : 'تم رفع ملف تسليم الطالب', 'success')
      if (cleanupFailed) push('تعذّر حذف النسخة السابقة من الملف.')
    } catch (error) {
      push(extractApiError(error).message, 'danger')
    } finally {
      setUploadingId(null)
    }
  }

  return (
    <Drawer title="حالة الإنجاز" onClose={onClose} footer={<button className="btn btn--secondary" onClick={onClose}>إغلاق</button>}>
      {query.data?.items.length === 0 && <p className="muted">لا يوجد طلاب مرتبطون بهذا الواجب.</p>}
      <ul className="stack-sm">
        {query.data?.items.map((sh) => {
          const attachment = attachmentsBySubmission.get(sh.student_homework_id)
          return (
          <li key={sh.student_id} className="flex-between" style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
            <span>{studentName(sh.student_id)}</span>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              {attachment && canReadAttachments && (
                <AttachmentDownloadButton attachment={attachment} />
              )}
              {canManageAttachments && canManage && (
                <label className="btn btn--ghost btn--sm" style={{ cursor: 'pointer' }}>
                  <Icon name="upload" width={14} height={14} />
                  {uploadingId === sh.student_homework_id
                    ? 'جارٍ الرفع...'
                    : attachment
                      ? 'استبدال الملف'
                      : 'رفع ملف'}
                  <input
                    type="file"
                    accept=".pdf,.jpg,.jpeg,.png,.gif,.webp"
                    hidden
                    disabled={uploadingId !== null}
                    onChange={(event) => {
                      const file = event.target.files?.[0]
                      if (file) uploadSubmission(sh, file)
                      event.target.value = ''
                    }}
                  />
                </label>
              )}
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
            </div>
          </li>
          )
        })}
      </ul>
      {query.data && <Pager meta={query.data.meta} onPageChange={setPage} />}
    </Drawer>
  )
}

function HomeworkFormDrawer({
  homework,
  existingAttachment,
  onClose,
}: {
  homework?: Homework
  existingAttachment?: Attachment
  onClose: () => void
}) {
  const { can, isAdmin } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const isEdit = Boolean(homework)
  const canUploadAttachment = isAdmin || can('attachments.manage')
  const [classSubject, setClassSubject] = useState<SearchOption | null>(null)
  const [details, setDetails] = useState(homework?.details ?? '')
  const [semester, setSemester] = useState<1 | 2>(homework?.semester ?? 1)
  const [date, setDate] = useState(homework?.date ?? todayIso())
  const [attachment, setAttachment] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: async () => {
      if (isEdit) {
        await HomeworkApi.update(homework!.homework_id, { details, semester, date })
        if (!attachment) return false
        await AttachmentsApi.upload('homeworks', homework!.homework_id, attachment)
        if (existingAttachment) {
          try {
            await AttachmentsApi.remove(existingAttachment.attachment_id)
          } catch {
            return true
          }
        }
        return false
      }

      const created = await HomeworkApi.create({
        class_subject_id: classSubject!.value,
        details,
        semester,
        date,
      })
      if (!attachment) return false
      try {
        await AttachmentsApi.upload('homeworks', created.homework_id, attachment)
      } catch (uploadError) {
        try {
          await HomeworkApi.remove(created.homework_id)
        } catch {
          throw new Error('تم إنشاء الواجب، لكن تعذّر رفع ملفه أو التراجع عن إنشائه. يرجى مراجعة سجل الواجبات.')
        }
        throw uploadError
      }
      return false
    },
    onSuccess: (cleanupFailed) => {
      queryClient.invalidateQueries({ queryKey: ['homework'] })
      queryClient.invalidateQueries({ queryKey: ['homework-attachments'] })
      push(isEdit ? 'تم تحديث الواجب' : 'تمت إضافة الواجب بنجاح', 'success')
      if (cleanupFailed) push('تم رفع الملف الجديد، لكن تعذّر حذف النسخة السابقة.')
      onClose()
    },
    onError: (err) => {
      queryClient.invalidateQueries({ queryKey: ['homework'] })
      queryClient.invalidateQueries({ queryKey: ['homework-attachments'] })
      const apiError = extractApiError(err)
      setError(apiError.statusCode === 0 && err instanceof Error ? err.message : apiError.message)
    },
  })

  return (
    <Drawer
      title={isEdit ? 'تعديل واجب' : 'إضافة واجب'}
      onClose={onClose}
      footer={
        <>
          <button className="btn btn--secondary" onClick={onClose}>
            إلغاء
          </button>
          <button
            className="btn btn--primary"
            disabled={(!isEdit && !classSubject) || !details.trim() || mutation.isPending}
            onClick={() => mutation.mutate()}
          >
            {mutation.isPending ? 'جارٍ الحفظ...' : 'حفظ'}
          </button>
        </>
      }
    >
      {error && <div className="banner banner--danger">{error}</div>}
      {!isEdit && (
        <Field label="الفصل والمادة">
          <SearchSelect value={classSubject} onChange={setClassSubject} loadOptions={loadClassSubjectOptions} placeholder="اختر الفصل والمادة" />
        </Field>
      )}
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
      {canUploadAttachment && (
        <Field
          label={isEdit ? (existingAttachment ? 'استبدال ملف الواجب (اختياري)' : 'إضافة ملف للواجب (اختياري)') : 'ملف الواجب (اختياري)'}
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
