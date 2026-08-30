import type { ReactNode } from 'react'

import type { PaginationMeta } from '@/api/types'

import { EmptyState, LoadingRow } from './EmptyState'
import { Icon } from '@/icons/Icon'
import { useLocale } from '@/i18n/LocaleContext'

export interface Column<T> {
  key: string
  header: string
  render: (row: T) => ReactNode
  width?: string
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  isLoading,
  emptyTitle,
  emptyHint,
  onRowClick,
}: {
  columns: Column<T>[]
  rows: T[]
  rowKey: (row: T) => string | number
  isLoading?: boolean
  emptyTitle: string
  emptyHint?: string
  onRowClick?: (row: T) => void
}) {
  const { t } = useLocale()
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key} style={{ width: c.width }}>
                {t(c.header)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {!isLoading &&
            rows.map((row) => (
              <tr key={rowKey(row)} className={onRowClick ? 'clickable' : ''} onClick={() => onRowClick?.(row)}>
                {columns.map((c) => (
                  <td key={c.key}>{c.render(row)}</td>
                ))}
              </tr>
            ))}
        </tbody>
      </table>
      {isLoading && <LoadingRow />}
      {!isLoading && rows.length === 0 && <EmptyState title={emptyTitle} hint={emptyHint} />}
    </div>
  )
}

export function Pager({ meta, onPageChange }: { meta: PaginationMeta; onPageChange: (page: number) => void }) {
  const { isRtl, t } = useLocale()
  if (meta.total_pages <= 1) {
    return (
      <div className="table-footer">
        <span>{meta.total_items} {t('نتيجة')}</span>
      </div>
    )
  }
  return (
    <div className="table-footer">
      <span>
        {meta.total_items} {t('نتيجة')} &middot; {t('صفحة {{page}} من {{total}}', { page: meta.page, total: meta.total_pages })}
      </span>
      <div className="pager">
        <button
          className="icon-btn"
          disabled={meta.page <= 1}
          onClick={() => onPageChange(meta.page - 1)}
          aria-label={t('السابق')}
        >
          <Icon name="chevron-start" width={16} height={16} style={isRtl ? { transform: 'rotate(180deg)' } : undefined} />
        </button>
        <button
          className="icon-btn"
          disabled={meta.page >= meta.total_pages}
          onClick={() => onPageChange(meta.page + 1)}
          aria-label={t('التالي')}
        >
          <Icon name="chevron-start" width={16} height={16} style={isRtl ? undefined : { transform: 'rotate(180deg)' }} />
        </button>
      </div>
    </div>
  )
}
