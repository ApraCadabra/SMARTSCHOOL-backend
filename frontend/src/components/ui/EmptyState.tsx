import { Icon, type IconName } from '@/icons/Icon'
import { useLocale } from '@/i18n/LocaleContext'

export function EmptyState({
  icon = 'file',
  title,
  hint,
}: {
  icon?: IconName
  title: string
  hint?: string
}) {
  const { t } = useLocale()
  return (
    <div className="empty-state">
      <Icon name={icon} />
      <strong>{t(title)}</strong>
      {hint && <span>{t(hint)}</span>}
    </div>
  )
}

export function LoadingRow() {
  const { t } = useLocale()
  return (
    <div className="loading-row">
      <span className="spinner" />
      {t('جارٍ التحميل...')}
    </div>
  )
}
