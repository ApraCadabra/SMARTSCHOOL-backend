import { useEffect, useState } from 'react'
import { Outlet } from 'react-router-dom'

import { Sidebar } from './Sidebar'
import { Topbar } from './Topbar'
import { useLocale } from '@/i18n/LocaleContext'

export function AppLayout() {
  const [navOpen, setNavOpen] = useState(false)
  const { t } = useLocale()

  useEffect(() => {
    document.body.classList.toggle('mobile-nav-open', navOpen)
    return () => document.body.classList.remove('mobile-nav-open')
  }, [navOpen])

  return (
    <div className="app-shell">
      <Sidebar open={navOpen} onClose={() => setNavOpen(false)} />
      {navOpen && <button className="mobile-nav-backdrop" type="button" aria-label={t('إغلاق القائمة')} onClick={() => setNavOpen(false)} />}
      <div className="app-main">
        <Topbar onMenu={() => setNavOpen(true)} />
        <main className="page">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
