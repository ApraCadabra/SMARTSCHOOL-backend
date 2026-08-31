import { useState, type FormEvent } from 'react'

import { AuthApi } from '@/api/endpoints'
import { extractApiError } from '@/api/client'
import { useAuth } from '@/auth/AuthContext'
import { Field } from '@/components/ui/Field'
import { PageHeader } from '@/components/ui/PageHeader'
import { useToast } from '@/components/ui/Toast'
import { useLocale } from '@/i18n/LocaleContext'

export function AccountPage() {
  const { me } = useAuth()
  const { t } = useLocale()
  const { push } = useToast()
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await AuthApi.changePassword(currentPassword, newPassword)
      push(t('تم تغيير كلمة المرور بنجاح'), 'success')
      setCurrentPassword('')
      setNewPassword('')
    } catch (err) {
      setError(extractApiError(err).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <PageHeader title="الحساب الشخصي" subtitle="بيانات حسابك وإعدادات الأمان" />

      <div className="card" style={{ maxWidth: 480, marginBottom: 20 }}>
        <div className="card__header">
          <h2>{t('البيانات الأساسية')}</h2>
        </div>
        <div className="card__body stack-sm">
          <div className="flex-between">
            <span className="muted">{t('الاسم')}</span>
            <strong>{me?.user.name}</strong>
          </div>
          <div className="flex-between">
            <span className="muted">{t('البريد الإلكتروني')}</span>
            <strong>{me?.user.email}</strong>
          </div>
          <div className="flex-between">
            <span className="muted">{t('الدور الوظيفي')}</span>
            <strong style={{ color: me?.role.color }}>{me?.role.name}</strong>
          </div>
        </div>
      </div>

      <div className="card" style={{ maxWidth: 480 }}>
        <div className="card__header">
          <h2>{t('تغيير كلمة المرور')}</h2>
        </div>
        <form className="card__body stack-sm" onSubmit={onSubmit}>
          {error && <div className="banner banner--danger">{error}</div>}
          <Field label="كلمة المرور الحالية">
            <input
              className="input"
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
            />
          </Field>
          <Field label="كلمة المرور الجديدة" hint="8 أحرف على الأقل">
            <input
              className="input"
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
            />
          </Field>
          <button className="btn btn--primary" type="submit" disabled={busy} style={{ alignSelf: 'flex-start' }}>
            {busy ? t('جارٍ الحفظ...') : t('حفظ التغييرات')}
          </button>
        </form>
      </div>
    </div>
  )
}
