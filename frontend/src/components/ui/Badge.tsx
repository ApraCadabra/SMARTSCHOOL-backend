type Tone = 'success' | 'danger' | 'accent' | 'info' | 'neutral'

export function Badge({ tone, children }: { tone: Tone; children: React.ReactNode }) {
  return <span className={`badge badge--${tone}`}>{children}</span>
}

const ATTENDANCE_LABELS: Record<string, { label: string; tone: Tone }> = {
  PRESENT: { label: 'حاضر', tone: 'success' },
  ABSENT: { label: 'غائب', tone: 'danger' },
  LATE: { label: 'متأخر', tone: 'accent' },
  EXCUSED_ABSENCE: { label: 'غياب بعذر', tone: 'info' },
}

export function AttendanceBadge({ status }: { status: string }) {
  const meta = ATTENDANCE_LABELS[status] ?? { label: status, tone: 'neutral' as Tone }
  return <Badge tone={meta.tone}>{meta.label}</Badge>
}

export function VerifiedBadge({ verified }: { verified: boolean }) {
  return verified ? <Badge tone="success">موثّق</Badge> : <Badge tone="accent">بانتظار التوثيق</Badge>
}

export function DeletedBadge({ deletedAt }: { deletedAt: string | null }) {
  if (!deletedAt) return <Badge tone="success">نشط</Badge>
  return <Badge tone="danger">محذوف</Badge>
}

const JOB_LABELS: Record<string, { label: string; tone: Tone }> = {
  QUEUED: { label: 'قيد الانتظار', tone: 'neutral' },
  RUNNING: { label: 'قيد التنفيذ', tone: 'info' },
  VALIDATED: { label: 'تم التحقق', tone: 'accent' },
  COMPLETED: { label: 'مكتمل', tone: 'success' },
  FAILED: { label: 'فشل', tone: 'danger' },
}

export function JobStatusBadge({ status }: { status: string }) {
  const meta = JOB_LABELS[status] ?? { label: status, tone: 'neutral' as Tone }
  return <Badge tone={meta.tone}>{meta.label}</Badge>
}
