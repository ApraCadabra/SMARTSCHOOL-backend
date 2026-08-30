import { type ReactNode } from 'react'

import { Icon } from '@/icons/Icon'
import { useLocale } from '@/i18n/LocaleContext'

export function Drawer({
  title,
  onClose,
  children,
  footer,
}: {
  title: string
  onClose: () => void
  children: ReactNode
  footer?: ReactNode
}) {
  const { t } = useLocale()
  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="drawer">
        <div className="drawer__header">
          <h2>{t(title)}</h2>
          <button className="icon-btn" onClick={onClose} aria-label={t('إغلاق')}>
            <Icon name="x" width={18} height={18} />
          </button>
        </div>
        <div className="drawer__body">{children}</div>
        {footer && <div className="drawer__footer">{footer}</div>}
      </div>
    </div>
  )
}
