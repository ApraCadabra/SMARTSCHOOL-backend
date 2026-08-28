import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { extractApiError } from '@/api/client'
import { ImportsApi } from '@/api/endpoints'
import { JobStatusBadge } from '@/components/ui/Badge'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { SearchSelect, type SearchOption } from '@/components/ui/SearchSelect'
import { useToast } from '@/components/ui/Toast'
import { Icon } from '@/icons/Icon'
import { loadAcademicYearOptions } from '@/lib/pickers'

export function ImportsPage() {
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [year, setYear] = useState<SearchOption | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [jobId, setJobId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const jobQuery = useQuery({
    queryKey: ['import-job', jobId],
    queryFn: () => ImportsApi.status(jobId!),
    enabled: !!jobId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'QUEUED' || status === 'RUNNING' ? 1200 : false
    },
  })

  const submitMutation = useMutation({
    mutationFn: () => ImportsApi.submit(file!, year!.value, true),
    onSuccess: (res) => {
      setJobId(res.job_id)
      setError(null)
    },
    onError: (err) => setError(extractApiError(err).message),
  })

  const commitMutation = useMutation({
    mutationFn: () => ImportsApi.commit(jobId!),
    onSuccess: () => {
      push('تم تأكيد استيراد الطلاب بنجاح', 'success')
      queryClient.invalidateQueries({ queryKey: ['import-job', jobId] })
    },
    onError: (err) => push(extractApiError(err).message, 'danger'),
  })

  const job = jobQuery.data

  return (
    <div>
      <PageHeader
        title="استيراد الطلاب من ملف"
        subtitle="ترحيل سجلات الطلاب من ملفات إكسل القديمة إلى قاعدة البيانات — سيتم وضع علامة «بانتظار التوثيق» على السجلات المستوردة"
      />

      <div className="card" style={{ maxWidth: 560 }}>
        <div className="card__body stack-sm">
          {error && <div className="banner banner--danger">{error}</div>}
          <div className="banner banner--info">
            <Icon name="info" width={16} height={16} style={{ flexShrink: 0, marginTop: 2 }} />
            <span>
              الأعمدة المطلوبة: <code>guardian_id, name, gender, date_of_birth</code> — والاختيارية:{' '}
              <code>address, class_id</code>. يجب أن يكون الملف بترميز UTF-8.
            </span>
          </div>

          <Field label="العام الدراسي">
            <SearchSelect value={year} onChange={setYear} loadOptions={loadAcademicYearOptions} placeholder="اختر العام الدراسي" />
          </Field>

          <Field label="ملف CSV">
            <input
              className="input"
              type="file"
              accept=".csv"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </Field>

          <button
            className="btn btn--primary"
            style={{ alignSelf: 'flex-start' }}
            disabled={!file || !year || submitMutation.isPending}
            onClick={() => submitMutation.mutate()}
          >
            <Icon name="upload" width={15} height={15} />
            {submitMutation.isPending ? 'جارٍ الرفع...' : 'رفع وتحقق (دون حفظ)'}
          </button>
        </div>
      </div>

      {job && (
        <div className="card" style={{ maxWidth: 560, marginTop: 20 }}>
          <div className="card__header">
            <h2>حالة عملية الاستيراد</h2>
            <JobStatusBadge status={job.status} />
          </div>
          <div className="card__body stack-sm">
            {typeof job.progress_percent === 'number' && (
              <div style={{ height: 6, borderRadius: 4, background: 'var(--surface-sunken)', overflow: 'hidden' }}>
                <div style={{ height: '100%', width: `${job.progress_percent}%`, background: 'var(--primary)' }} />
              </div>
            )}

            {job.summary && (
              <pre style={{ fontSize: 12, background: 'var(--surface-sunken)', padding: 10, borderRadius: 8, overflowX: 'auto' }}>
                {JSON.stringify(job.summary, null, 2)}
              </pre>
            )}

            {job.errors && job.errors.length > 0 && (
              <div className="banner banner--danger" style={{ flexDirection: 'column', alignItems: 'stretch', gap: 4 }}>
                {job.errors.map((e, i) => (
                  <span key={i}>{e}</span>
                ))}
              </div>
            )}

            {job.status === 'VALIDATED' && (
              <button className="btn btn--primary" style={{ alignSelf: 'flex-start' }} onClick={() => commitMutation.mutate()} disabled={commitMutation.isPending}>
                <Icon name="check" width={15} height={15} />
                {commitMutation.isPending ? 'جارٍ الحفظ...' : 'تأكيد الاستيراد وحفظ السجلات'}
              </button>
            )}

            {job.status === 'COMPLETED' && (
              <div className="banner banner--info">تم استيراد السجلات بنجاح، وهي بانتظار توثيق الإدارة.</div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
