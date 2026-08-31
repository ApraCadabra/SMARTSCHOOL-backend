import { useEffect, useState, type CSSProperties } from 'react'
import { Outlet } from 'react-router-dom'

import { Sidebar } from './Sidebar'
import { Topbar } from './Topbar'
import { useAuth } from '@/auth/AuthContext'
import { useLocale } from '@/i18n/LocaleContext'

const DEFAULT_ROLE_COLOR = '#1f5d4c'

function mixHex(color: string, target: string, amount: number): string {
  const source = color.match(/^#([0-9a-f]{6})$/i)?.[1]
  if (!source) return DEFAULT_ROLE_COLOR
  const sourceChannels = [0, 2, 4].map((index) => Number.parseInt(source.slice(index, index + 2), 16))
  const targetChannels = [1, 3, 5].map((index) => Number.parseInt(target.slice(index, index + 2), 16))
  return `#${sourceChannels
    .map((channel, index) => Math.round(channel + (targetChannels[index]! - channel) * amount).toString(16).padStart(2, '0'))
    .join('')}`
}

function roleTheme(color: string): CSSProperties {
  const primary = /^#[0-9a-f]{6}$/i.test(color) ? color : DEFAULT_ROLE_COLOR
  return {
    '--primary': primary,
    '--primary-dark': mixHex(primary, '#000000', 0.35),
    '--primary-soft': mixHex(primary, '#ffffff', 0.88),
    '--primary-soft-strong': mixHex(primary, '#ffffff', 0.76),
  } as CSSProperties
}

export function AppLayout() {
  const [navOpen, setNavOpen] = useState(false)
  const { t } = useLocale()
  const { me } = useAuth()

  useEffect(() => {
    document.body.classList.toggle('mobile-nav-open', navOpen)
    return () => document.body.classList.remove('mobile-nav-open')
  }, [navOpen])

  return (
    <div className="app-shell" style={roleTheme(me?.role.color ?? DEFAULT_ROLE_COLOR)}>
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
