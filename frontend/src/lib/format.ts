import { getActiveLanguage, localize } from '@/i18n/LocaleContext'

function formatter(options: Intl.DateTimeFormatOptions) {
  return new Intl.DateTimeFormat(getActiveLanguage() === 'ar' ? 'ar-EG-u-ca-gregory' : 'en-GB', options)
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return '—'
  const date = new Date(value.length === 10 ? `${value}T00:00:00` : value)
  if (Number.isNaN(date.getTime())) return value
  return formatter({ year: 'numeric', month: 'short', day: 'numeric' }).format(date)
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return formatter({ year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }).format(date)
}

export function formatTime(value: string | null | undefined): string {
  if (!value) return '—'
  const [h, m] = value.split(':')
  const date = new Date()
  date.setHours(Number(h ?? 0), Number(m ?? 0), 0, 0)
  return formatter({ hour: '2-digit', minute: '2-digit' }).format(date)
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return getActiveLanguage() === 'ar' ? `${bytes} بايت` : `${bytes} bytes`
  if (bytes < 1024 * 1024) return getActiveLanguage() === 'ar' ? `${(bytes / 1024).toFixed(1)} كيلوبايت` : `${(bytes / 1024).toFixed(1)} KB`
  return getActiveLanguage() === 'ar' ? `${(bytes / (1024 * 1024)).toFixed(1)} ميجابايت` : `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function todayIso(): string {
  const now = new Date()
  const offset = now.getTimezoneOffset()
  const local = new Date(now.getTime() - offset * 60000)
  return local.toISOString().slice(0, 10)
}

const WEEKDAY_LABELS: Record<string, string> = {
  SUNDAY: 'الأحد',
  MONDAY: 'الاثنين',
  TUESDAY: 'الثلاثاء',
  WEDNESDAY: 'الأربعاء',
  THURSDAY: 'الخميس',
  FRIDAY: 'الجمعة',
  SATURDAY: 'السبت',
}

export function weekdayLabel(day: string): string {
  return localize(WEEKDAY_LABELS[day] ?? day)
}

const GRADE_ORDINALS = [
  'الأول', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس',
  'السابع', 'الثامن', 'التاسع', 'العاشر', 'الحادي عشر', 'الثاني عشر',
]

export function gradeLevelLabel(level: number): string {
  const ordinal = GRADE_ORDINALS[level - 1]
  return ordinal ? localize('الصف {{level}}', undefined, { level: ordinal }) : localize('الصف {{level}}', undefined, { level })
}

export function initials(name: string): string {
  const parts = name.trim().split(/\s+/)
  if (parts.length === 1) return parts[0]!.slice(0, 2)
  return `${parts[0]![0]}${parts[1]![0]}`
}
