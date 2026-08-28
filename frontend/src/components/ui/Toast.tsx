import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from 'react'

import { Icon } from '@/icons/Icon'

interface Toast {
  id: number
  message: string
  kind: 'default' | 'success' | 'danger'
}

interface ToastContextValue {
  push: (message: string, kind?: Toast['kind']) => void
}

const ToastContext = createContext<ToastContextValue | null>(null)

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const counter = useRef(0)

  const push = useCallback((message: string, kind: Toast['kind'] = 'default') => {
    const id = ++counter.current
    setToasts((prev) => [...prev, { id, message, kind }])
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id))
    }, 3800)
  }, [])

  return (
    <ToastContext.Provider value={{ push }}>
      {children}
      <div className="toast-stack">
        {toasts.map((t) => (
          <div key={t.id} className={`toast${t.kind !== 'default' ? ` toast--${t.kind}` : ''}`}>
            {t.kind === 'success' && <Icon name="check-circle" width={16} height={16} />}
            {t.kind === 'danger' && <Icon name="alert" width={16} height={16} />}
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  const ctx = useContext(ToastContext)
  if (!ctx) throw new Error('useToast must be used within ToastProvider')
  return ctx
}
