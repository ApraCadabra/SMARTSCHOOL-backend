import { useState, type FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { extractApiError } from '@/api/client'

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await login(email, password)
      const from = (location.state as { from?: string } | null)?.from ?? '/'
      navigate(from, { replace: true })
    } catch (err) {
      const apiError = extractApiError(err)
      setError(
        apiError.code === 'LOGIN_RATE_LIMITED'
          ? 'محاولات كثيرة، الرجاء الانتظار قليلاً قبل إعادة المحاولة.'
          : 'البريد الإلكتروني أو كلمة المرور غير صحيحة.',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth-screen">
      <div className="auth-screen__panel">
        <div className="auth-screen__brand">
          <div className="sidebar__brand-mark">ر</div>
          <h1>نظام سمارت سكول لإدارة المدرسة</h1>
          <p>
            منصة موحّدة لمعهد رشد التعليمي تربط الإدارة والمعلمين بسجل الطلاب، الحضور،
            الدرجات والجدول الدراسي — تعمل بالكامل على شبكة المدرسة المحلية دون الحاجة لإنترنت خارجي.
          </p>
        </div>
      </div>
      <div className="auth-screen__panel">
        <div className="auth-card">
          <h2>تسجيل الدخول</h2>
          <p className="sub">أدخل بيانات حسابك الوظيفي للمتابعة</p>

          {error && <div className="banner banner--danger">{error}</div>}

          <form onSubmit={onSubmit}>
            <div className="field">
              <label htmlFor="email">البريد الإلكتروني</label>
              <input
                id="email"
                className="input"
                type="email"
                autoComplete="username"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@rushd.edu"
              />
            </div>
            <div className="field">
              <label htmlFor="password">كلمة المرور</label>
              <input
                id="password"
                className="input"
                type="password"
                autoComplete="current-password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
            <button className="btn btn--primary" type="submit" disabled={busy}>
              {busy ? 'جارٍ الدخول...' : 'دخول'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
