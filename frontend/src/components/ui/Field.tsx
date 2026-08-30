import type { ReactNode } from 'react'

import { useLocale } from '@/i18n/LocaleContext'

export function Field({
  label,
  htmlFor,
  error,
  hint,
  children,
}: {
  label: string
  htmlFor?: string
  error?: string
  hint?: string
  children: ReactNode
}) {
  const { t } = useLocale()
  return (
    <div className="field">
      <label htmlFor={htmlFor}>{t(label)}</label>
      {children}
      {error ? <span className="error">{t(error)}</span> : hint ? <span className="hint">{t(hint)}</span> : null}
    </div>
  )
}
