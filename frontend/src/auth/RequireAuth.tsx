import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { useAuth } from './AuthContext'
import { useLocale } from '@/i18n/LocaleContext'

export function RequireAuth() {
  const { status } = useAuth()
  const location = useLocation()
  const { t } = useLocale()

  if (status === 'loading') {
    return (
      <div className="loading-row" style={{ height: '100vh' }}>
        <span className="spinner" />
        {t('جارٍ تجهيز الجلسة...')}
      </div>
    )
  }

  if (status === 'unauthenticated') {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  return <Outlet />
}

export function RequirePermission({ permission }: { permission: string }) {
  const { can, isAdmin } = useAuth()
  const { t } = useLocale()
  if (!isAdmin && !can(permission)) {
    return (
      <div className="empty-state" style={{ paddingTop: 80 }}>
        <strong>{t('لا تملك صلاحية الوصول لهذه الصفحة')}</strong>
        <span>{t('تواصل مع مدير النظام إذا كنت تحتاج هذه الصلاحية.')}</span>
      </div>
    )
  }
  return <Outlet />
}
