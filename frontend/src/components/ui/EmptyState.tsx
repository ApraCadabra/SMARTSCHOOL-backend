import { Icon, type IconName } from '@/icons/Icon'

export function EmptyState({
  icon = 'file',
  title,
  hint,
}: {
  icon?: IconName
  title: string
  hint?: string
}) {
  return (
    <div className="empty-state">
      <Icon name={icon} />
      <strong>{title}</strong>
      {hint && <span>{hint}</span>}
    </div>
  )
}

export function LoadingRow() {
  return (
    <div className="loading-row">
      <span className="spinner" />
      جارٍ التحميل...
    </div>
  )
}
