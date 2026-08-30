import { Link } from 'react-router-dom'

import { useLocale } from '@/i18n/LocaleContext'

export function NotFoundPage() {
  const { t } = useLocale()
  return (
    <div className="empty-state" style={{ paddingTop: 100 }}>
      <strong>{t('الصفحة غير موجودة')}</strong>
      <span>{t('تحقق من الرابط أو ارجع إلى لوحة التحكم.')}</span>
      <Link className="btn btn--primary" style={{ marginTop: 16 }} to="/">
        {t('العودة للوحة التحكم')}
      </Link>
    </div>
  )
}
