import { useLocale } from '@/i18n/LocaleContext'

export function ConfirmDialog({
  title,
  message,
  confirmLabel = 'تأكيد',
  danger = false,
  busy = false,
  onConfirm,
  onCancel,
}: {
  title: string
  message: string
  confirmLabel?: string
  danger?: boolean
  busy?: boolean
  onConfirm: () => void
  onCancel: () => void
}) {
  const { t } = useLocale()
  return (
    <div className="overlay overlay--center" onMouseDown={(e) => e.target === e.currentTarget && onCancel()}>
      <div className="modal">
        <h2 style={{ fontSize: 16, fontWeight: 800, marginBottom: 8 }}>{t(title)}</h2>
        <p style={{ color: 'var(--ink-soft)', fontSize: 13.5, lineHeight: 1.7 }}>{t(message)}</p>
        <div style={{ display: 'flex', justifyContent: 'flex-start', gap: 8, marginTop: 20 }}>
          <button className="btn btn--secondary" onClick={onCancel} disabled={busy}>
            {t('إلغاء')}
          </button>
          <button className={`btn ${danger ? 'btn--danger' : 'btn--primary'}`} onClick={onConfirm} disabled={busy}>
            {busy ? t('جارٍ التنفيذ...') : t(confirmLabel)}
          </button>
        </div>
      </div>
    </div>
  )
}
