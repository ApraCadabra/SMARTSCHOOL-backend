import type { ReactNode } from 'react'

import { useLocale } from '@/i18n/LocaleContext'

export function PageHeader({
  title,
  subtitle,
  actions,
}: {
  title: string
  subtitle?: string
  actions?: ReactNode
}) {
  const { t } = useLocale()
  return (
    <div className="page__header">
      <div className="page__heading">
        <h1>{t(title)}</h1>
        {subtitle && <p>{t(subtitle)}</p>}
      </div>
      {actions && <div className="page__actions">{actions}</div>}
    </div>
  )
}
