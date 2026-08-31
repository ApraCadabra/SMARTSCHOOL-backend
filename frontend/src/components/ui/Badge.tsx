import { useLocale } from '@/i18n/LocaleContext'

type Tone = 'success' | 'danger' | 'accent' | 'info' | 'neutral'

export function Badge({ tone = 'neutral', color, children }: { tone?: Tone; color?: string; children: React.ReactNode }) {
  return (
    <span
      className={`badge badge--${tone}`}
      style={color ? { color, backgroundColor: `${color}1F` } : undefined}
    >
      {children}
    </span>
  )
}

const ATTENDANCE_LABELS: Record<string, { label: string; tone: Tone }> = {
  PRESENT: { label: 'حاضر', tone: 'success' },
  ABSENT: { label: 'غائب', tone: 'danger' },
  LATE: { label: 'متأخر', tone: 'accent' },
  EXCUSED_ABSENCE: { label: 'غياب بعذر', tone: 'info' },
}

export function AttendanceBadge({ status }: { status: string }) {
  const { t } = useLocale()
  const meta = ATTENDANCE_LABELS[status] ?? { label: status, tone: 'neutral' as Tone }
  return <Badge tone={meta.tone}>{t(meta.label)}</Badge>
}

export function VerifiedBadge({ verified }: { verified: boolean }) {
  const { t } = useLocale()
  return verified ? <Badge tone="success">{t('موثّق')}</Badge> : <Badge tone="accent">{t('بانتظار التوثيق')}</Badge>
}

export function DeletedBadge({ deletedAt }: { deletedAt: string | null }) {
  const { t } = useLocale()
  if (!deletedAt) return <Badge tone="success">{t('نشط')}</Badge>
  return <Badge tone="danger">{t('محذوف')}</Badge>
}

const JOB_LABELS: Record<string, { label: string; tone: Tone }> = {
  QUEUED: { label: 'قيد الانتظار', tone: 'neutral' },
  RUNNING: { label: 'قيد التنفيذ', tone: 'info' },
  VALIDATED: { label: 'تم التحقق', tone: 'accent' },
  COMPLETED: { label: 'مكتمل', tone: 'success' },
  FAILED: { label: 'فشل', tone: 'danger' },
}

export function JobStatusBadge({ status }: { status: string }) {
  const { t } = useLocale()
  const meta = JOB_LABELS[status] ?? { label: status, tone: 'neutral' as Tone }
  return <Badge tone={meta.tone}>{t(meta.label)}</Badge>
}
