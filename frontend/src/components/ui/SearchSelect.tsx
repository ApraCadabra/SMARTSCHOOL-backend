import { useEffect, useRef, useState } from 'react'

import { Icon } from '@/icons/Icon'
import { useLocale } from '@/i18n/LocaleContext'

export interface SearchOption {
  value: number
  label: string
  hint?: string
}

export interface SearchOptionsPage {
  items: SearchOption[]
  hasMore: boolean
}

type SearchOptionsResult = SearchOption[] | SearchOptionsPage

function normalizeOptions(result: SearchOptionsResult): SearchOptionsPage {
  return Array.isArray(result) ? { items: result, hasMore: false } : result
}

export function SearchSelect({
  value,
  onChange,
  loadOptions,
  placeholder = 'ابحث...',
  disabled,
}: {
  value: SearchOption | null
  onChange: (option: SearchOption | null) => void
  loadOptions: (query: string, page: number) => Promise<SearchOptionsResult>
  placeholder?: string
  disabled?: boolean
}) {
  const { t } = useLocale()
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [options, setOptions] = useState<SearchOption[]>([])
  const [page, setPage] = useState(1)
  const [hasMore, setHasMore] = useState(false)
  const [loading, setLoading] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const boxRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function onClick(e: MouseEvent) {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [])

  useEffect(() => {
    if (!open) return
    let cancelled = false
    const handle = setTimeout(() => {
      setLoading(true)
      loadOptions(query, 1)
        .then((result) => {
          if (cancelled) return
          const next = normalizeOptions(result)
          setOptions(next.items)
          setHasMore(next.hasMore)
        })
        .finally(() => {
          if (!cancelled) setLoading(false)
        })
    }, 220)
    return () => {
      cancelled = true
      clearTimeout(handle)
    }
  }, [query, open, loadOptions])

  const loadMore = () => {
    if (loadingMore || !hasMore) return
    const nextPage = page + 1
    setLoadingMore(true)
    loadOptions(query, nextPage)
      .then((result) => {
        const next = normalizeOptions(result)
        setOptions((current) => [...current, ...next.items.filter((item) => !current.some((existing) => existing.value === item.value))])
        setPage(nextPage)
        setHasMore(next.hasMore)
      })
      .finally(() => setLoadingMore(false))
  }

  return (
    <div ref={boxRef} style={{ position: 'relative' }}>
      <button
        type="button"
        className="input"
        disabled={disabled}
        onClick={() => {
          if (!open) {
            setPage(1)
            setHasMore(false)
            setOptions([])
          }
          setOpen(!open)
        }}
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          cursor: disabled ? 'not-allowed' : 'pointer',
          textAlign: 'start',
          color: value ? 'var(--ink)' : 'var(--ink-faint)',
        }}
      >
        <span>{value ? value.label : t(placeholder)}</span>
        <Icon name="chevron-down" width={14} height={14} />
      </button>

      {open && (
        <div
          className="card"
          style={{
            position: 'absolute',
            top: '105%',
            insetInlineStart: 0,
            insetInlineEnd: 0,
            zIndex: 50,
            maxHeight: 260,
            display: 'flex',
            flexDirection: 'column',
            boxShadow: 'var(--shadow-md)',
          }}
        >
          <div style={{ padding: 8, borderBottom: '1px solid var(--border)' }}>
            <input
              autoFocus
              className="input"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value)
                setPage(1)
                setHasMore(false)
                setOptions([])
              }}
              placeholder={t('اكتب للبحث...')}
            />
          </div>
          <div style={{ overflowY: 'auto' }}>
            {loading && (
              <div className="loading-row" style={{ padding: 14 }}>
                <span className="spinner" />
              </div>
            )}
            {!loading && options.length === 0 && (
              <div style={{ padding: 14, fontSize: 12.5, color: 'var(--ink-faint)', textAlign: 'center' }}>
                {t('لا توجد نتائج')}
              </div>
            )}
            {!loading &&
              options.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => {
                    onChange(opt)
                    setOpen(false)
                    setQuery('')
                  }}
                  style={{
                    display: 'block',
                    width: '100%',
                    textAlign: 'start',
                    padding: '8px 12px',
                    background: value?.value === opt.value ? 'var(--primary-soft)' : 'transparent',
                    border: 'none',
                    cursor: 'pointer',
                    fontSize: 13,
                  }}
                >
                  {opt.label}
                  {opt.hint && <span style={{ color: 'var(--ink-faint)', fontSize: 11.5 }}> — {opt.hint}</span>}
                </button>
              ))}
            {!loading && hasMore && (
              <div style={{ padding: 8, borderTop: '1px solid var(--border)' }}>
                <button type="button" className="btn btn--secondary btn--sm" style={{ width: '100%' }} onClick={loadMore} disabled={loadingMore}>
                  {loadingMore ? <span className="spinner" /> : t('عرض المزيد')}
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
