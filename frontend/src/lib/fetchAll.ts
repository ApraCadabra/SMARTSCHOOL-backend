import type { Paged } from '@/api/types'

const MAX_PAGE_SIZE = 200

// The backend caps page_size at 200. Screens that need a full collection to
// render (a grid, a picker's option list) rather than a paginated table must
// walk every page instead of asking for an oversized page_size, which the
// API rejects with 422.
export async function fetchAllPages<T>(
  fetchPage: (page: number, pageSize: number) => Promise<Paged<T>>,
): Promise<T[]> {
  const first = await fetchPage(1, MAX_PAGE_SIZE)
  const items = [...first.items]
  for (let page = 2; page <= first.meta.total_pages; page++) {
    const next = await fetchPage(page, MAX_PAGE_SIZE)
    items.push(...next.items)
  }
  return items
}
