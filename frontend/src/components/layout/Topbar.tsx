import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { Icon } from '@/icons/Icon'
import { initials } from '@/lib/format'
import { roleDisplayName } from '@/lib/permissionLabels'
import { useLocale } from '@/i18n/LocaleContext'
import { NotificationMenu } from './NotificationMenu'

function formatToday(language: 'ar' | 'en') {
  return new Intl.DateTimeFormat(language === 'ar' ? 'ar-EG-u-ca-gregory' : 'en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  }).format(new Date())
}

export function Topbar({ onMenu }: { onMenu?: () => void }) {
  const { me, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const navigate = useNavigate()
  const { language, setLanguage, t } = useLocale()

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
      <div className="topbar__greeting">
        {onMenu && (
          <button className="topbar__menu icon-btn" type="button" onClick={onMenu} aria-label={t('القائمة الرئيسية')}>
            <Icon name="menu" width={21} height={21} />
          </button>
        )}
        <div className="topbar__title">{t('أهلاً، {{name}}', { name: me.user.name.split(' ')[0] ?? '' })}</div>
        <div className="topbar__meta">{formatToday(language)}</div>
      </div>

      <div className="topbar__actions">
        <NotificationMenu />
        <div className="topbar__user" ref={ref} style={{ position: 'relative' }}>
          <button
            className="topbar__user"
            style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 0 }}
            onClick={() => setOpen((v) => !v)}
          >
            <div className="topbar__user-info">
              <div className="topbar__user-name">{me.user.name}</div>
              <div className="topbar__user-role" style={{ color: me.role.color }}>{t(roleDisplayName(me.role.name))}</div>
            </div>
            <div className="avatar" style={{ backgroundColor: `${me.role.color}1F`, color: me.role.color }}>
              {initials(me.user.name)}
            </div>
          </button>

          {open && (
            <div
              className="card"
              style={{
                position: 'absolute',
                top: 48,
                insetInlineStart: 0,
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
                    {t('تغيير كلمة المرور')}
                  </button>
                </li>
                <li>
                  <button
                    className="btn btn--ghost btn--sm"
                    style={{ width: '100%', justifyContent: 'flex-start', color: 'var(--danger)' }}
                    onClick={() => logout()}
                  >
                    <Icon name="logout" width={14} height={14} />
                    {t('تسجيل الخروج')}
                  </button>
                </li>
              </ul>
            </div>
          )}
        </div>
        <button
          className="language-toggle"
          type="button"
          onClick={() => setLanguage(language === 'ar' ? 'en' : 'ar')}
          aria-label={language === 'ar' ? 'Switch to English' : 'التبديل إلى العربية'}
        >
          {language === 'ar' ? 'English' : 'العربية'}
        </button>
      </div>
    </header>
  )
}
