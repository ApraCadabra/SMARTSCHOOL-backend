import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'

import { AuthApi } from '@/api/endpoints'
import { bootstrapSession, setSession } from '@/api/client'
import type { MeResponse } from '@/api/types'

interface AuthContextValue {
  status: 'loading' | 'authenticated' | 'unauthenticated'
  me: MeResponse | null
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshMe: () => Promise<void>
  can: (permission: string) => boolean
  isAdmin: boolean
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthContextValue['status']>('loading')
  const [me, setMe] = useState<MeResponse | null>(null)

  const loadMe = useCallback(async () => {
    const response = await AuthApi.me()
    setMe(response)
    setStatus('authenticated')
  }, [])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      const restored = await bootstrapSession()
      if (cancelled) return
      if (!restored) {
        setStatus('unauthenticated')
        return
      }
      try {
        await loadMe()
      } catch {
        if (!cancelled) setStatus('unauthenticated')
      }
    })()
    return () => {
      cancelled = true
    }
  }, [loadMe])

  const login = useCallback(async (email: string, password: string) => {
    const tokens = await AuthApi.login(email, password)
    setSession(tokens)
    await loadMe()
  }, [loadMe])

  const logout = useCallback(async () => {
    try {
      await AuthApi.logout()
    } catch {
      // best-effort — clear the local session regardless
    }
    setSession(null)
    setMe(null)
    setStatus('unauthenticated')
  }, [])

  const can = useCallback(
    (permission: string) => Boolean(me?.permissions.includes(permission)),
    [me],
  )

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      me,
      login,
      logout,
      refreshMe: loadMe,
      can,
      isAdmin: me?.role.name === 'Admin',
    }),
    [status, me, login, logout, loadMe, can],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
