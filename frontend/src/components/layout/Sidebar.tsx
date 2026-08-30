import { NavLink } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { Icon } from '@/icons/Icon'
import { useLocale } from '@/i18n/LocaleContext'

import { NAV_GROUPS } from './nav'

export function Sidebar({ open = false, onClose }: { open?: boolean; onClose?: () => void }) {
  const { can } = useAuth()
  const { t } = useLocale()

  return (
    <aside className={`sidebar${open ? ' is-open' : ''}`} aria-label={t('القائمة الرئيسية')}>
      <div className="sidebar__brand">
        <div className="sidebar__brand-mark">ر</div>
        <div className="sidebar__brand-text">
          <strong>{t('سمارت سكول')}</strong>
          <span>{t('معهد رشد التعليمي')}</span>
        </div>
      </div>

      <nav className="sidebar__nav">
        {NAV_GROUPS.map((group) => {
          const visibleItems = group.items.filter((item) => !item.permission || can(item.permission))
          if (visibleItems.length === 0) return null
          return (
            <div key={group.label}>
              <div className="sidebar__group-label">{t(group.label)}</div>
              <ul>
                {visibleItems.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      end={item.to === '/'}
                      className={({ isActive }) => `sidebar__link${isActive ? ' active' : ''}`}
                      onClick={onClose}
                    >
                      <Icon name={item.icon} />
                      {t(item.label)}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )
        })}
      </nav>

      <div className="sidebar__footer">SmartSchool SMS &middot; {t('الإصدار 1.0')}</div>
    </aside>
  )
}
