import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'

import type { ApiError, AuthTokenResponse } from './types'

const REFRESH_STORAGE_KEY = 'smartschool.refresh_token'

let accessToken: string | null = null
let refreshInFlight: Promise<string | null> | null = null
const listeners = new Set<(token: string | null) => void>()

export function getAccessToken(): string | null {
  return accessToken
}

export function getStoredRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_STORAGE_KEY)
}

export function setSession(tokens: AuthTokenResponse | null) {
  accessToken = tokens?.access_token ?? null
  if (tokens?.refresh_token) {
    localStorage.setItem(REFRESH_STORAGE_KEY, tokens.refresh_token)
  } else if (tokens === null) {
    localStorage.removeItem(REFRESH_STORAGE_KEY)
  }
  for (const listener of listeners) listener(accessToken)
}

export function onSessionChange(listener: (token: string | null) => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '/api/v1',
  timeout: 20000,
})

api.interceptors.request.use((config) => {
  if (accessToken && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }
  return config
})

async function performRefresh(): Promise<string | null> {
  const refreshToken = getStoredRefreshToken()
  if (!refreshToken) return null
  try {
    const response = await axios.post<AuthTokenResponse>(
      `${api.defaults.baseURL}/auth/refresh`,
      { refresh_token: refreshToken },
    )
    setSession(response.data)
    return response.data.access_token
  } catch {
    setSession(null)
    return null
  }
}

// Refresh tokens are single-use and rotated server-side on every call, so
// concurrent refresh attempts (StrictMode's double effect-mount, multiple
// tabs, several 401s arriving at once) must all await one shared network
// call instead of each consuming/rotating the token themselves — otherwise
// a second, redundant call fails with a stale token and wipes out the
// session the first call just established.
function refreshSession(): Promise<string | null> {
  refreshInFlight ??= performRefresh().finally(() => {
    refreshInFlight = null
  })
  return refreshInFlight
}

interface RetryableConfig extends InternalAxiosRequestConfig {
  _retried?: boolean
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<ApiError>) => {
    const config = error.config as RetryableConfig | undefined
    const isAuthEndpoint = config?.url?.includes('/auth/login') || config?.url?.includes('/auth/refresh')

    if (error.response?.status === 401 && config && !config._retried && !isAuthEndpoint) {
      config._retried = true
      const newToken = await refreshSession()
      if (newToken) {
        config.headers.Authorization = `Bearer ${newToken}`
        return api(config)
      }
    }

    return Promise.reject(error)
  },
)

export function extractApiError(error: unknown): ApiError {
  if (axios.isAxiosError<ApiError>(error) && error.response?.data) {
    return error.response.data
  }
  return { statusCode: 0, message: 'تعذّر الاتصال بالخادم، تحقق من الشبكة المحلية.' }
}

export async function bootstrapSession(): Promise<boolean> {
  const token = await refreshSession()
  return token !== null
}
