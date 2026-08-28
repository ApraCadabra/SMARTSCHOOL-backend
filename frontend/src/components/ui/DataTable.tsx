import type { ReactNode } from 'react'

import type { PaginationMeta } from '@/api/types'

import { EmptyState, LoadingRow } from './EmptyState'
import { Icon } from '@/icons/Icon'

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
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key} style={{ width: c.width }}>
                {c.header}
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
  if (meta.total_pages <= 1) {
    return (
      <div className="table-footer">
        <span>{meta.total_items} نتيجة</span>
      </div>
    )
  }
  return (
    <div className="table-footer">
      <span>
        {meta.total_items} نتيجة &middot; صفحة {meta.page} من {meta.total_pages}
      </span>
      <div className="pager">
        <button
          className="icon-btn"
          disabled={meta.page <= 1}
          onClick={() => onPageChange(meta.page - 1)}
          aria-label="السابق"
        >
          <Icon name="chevron-start" width={16} height={16} style={{ transform: 'rotate(180deg)' }} />
        </button>
        <button
          className="icon-btn"
          disabled={meta.page >= meta.total_pages}
          onClick={() => onPageChange(meta.page + 1)}
          aria-label="التالي"
        >
          <Icon name="chevron-start" width={16} height={16} />
        </button>
      </div>
    </div>
  )
}
