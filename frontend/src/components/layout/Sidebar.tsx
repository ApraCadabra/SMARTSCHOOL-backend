import { NavLink } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { Icon } from '@/icons/Icon'

import { NAV_GROUPS } from './nav'

export function Sidebar() {
  const { can } = useAuth()

  return (
    <aside className="sidebar">
      <div className="sidebar__brand">
        <div className="sidebar__brand-mark">ر</div>
        <div className="sidebar__brand-text">
          <strong>سمارت سكول</strong>
          <span>معهد رشد التعليمي</span>
        </div>
      </div>

      <nav className="sidebar__nav">
        {NAV_GROUPS.map((group) => {
          const visibleItems = group.items.filter((item) => !item.permission || can(item.permission))
          if (visibleItems.length === 0) return null
          return (
            <div key={group.label}>
              <div className="sidebar__group-label">{group.label}</div>
              <ul>
                {visibleItems.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      end={item.to === '/'}
                      className={({ isActive }) => `sidebar__link${isActive ? ' active' : ''}`}
                    >
                      <Icon name={item.icon} />
                      {item.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )
        })}
      </nav>

      <div className="sidebar__footer">SmartSchool SMS &middot; الإصدار 1.0</div>
    </aside>
  )
}
