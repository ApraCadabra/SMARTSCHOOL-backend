export interface PaginationQuery {
  page?: number;
  pageSize?: number;
}

export function normalizePagination(query: PaginationQuery): { skip: number; take: number; page: number; pageSize: number } {
  const page = Math.max(1, query.page ?? 1);
  const pageSize = Math.min(100, Math.max(1, query.pageSize ?? 20));

  return { page, pageSize, skip: (page - 1) * pageSize, take: pageSize };
}

export function createPageMeta(page: number, pageSize: number, totalItems: number) {
  return {
    page,
    pageSize,
    totalItems,
    totalPages: Math.max(1, Math.ceil(totalItems / pageSize)),
  };
}
