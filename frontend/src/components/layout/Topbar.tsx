import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { Icon } from '@/icons/Icon'
import { initials } from '@/lib/format'
import { roleDisplayName } from '@/lib/permissionLabels'

const todayLabel = new Intl.DateTimeFormat('ar-EG-u-ca-gregory', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
}).format(new Date())

export function Topbar() {
  const { me, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const navigate = useNavigate()

  useEffect(() => {
    function onClick(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [])

  if (!me) return null

  return (
    <header className="topbar">
      <div>
        <div className="topbar__title">أهلاً، {me.user.name.split(' ')[0]}</div>
        <div className="topbar__meta">{todayLabel}</div>
      </div>

      <div className="topbar__user" ref={ref} style={{ position: 'relative' }}>
        <button
          className="topbar__user"
          style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 0 }}
          onClick={() => setOpen((v) => !v)}
        >
          <div className="topbar__user-info">
            <div className="topbar__user-name">{me.user.name}</div>
            <div className="topbar__user-role">{roleDisplayName(me.role.name)}</div>
          </div>
          <div className="avatar">{initials(me.user.name)}</div>
        </button>

        {open && (
          <div
            className="card"
            style={{
              position: 'absolute',
              top: 48,
              left: 0,
              width: 190,
              zIndex: 30,
              boxShadow: 'var(--shadow-md)',
            }}
          >
            <ul style={{ padding: 6 }}>
              <li>
                <button
                  className="btn btn--ghost btn--sm"
                  style={{ width: '100%', justifyContent: 'flex-start' }}
                  onClick={() => {
                    setOpen(false)
                    navigate('/account')
                  }}
                >
                  <Icon name="lock" width={14} height={14} />
                  تغيير كلمة المرور
                </button>
              </li>
              <li>
                <button
                  className="btn btn--ghost btn--sm"
                  style={{ width: '100%', justifyContent: 'flex-start', color: 'var(--danger)' }}
                  onClick={() => logout()}
                >
                  <Icon name="logout" width={14} height={14} />
                  تسجيل الخروج
                </button>
              </li>
            </ul>
          </div>
        )}
      </div>
    </header>
  )
}
