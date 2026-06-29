import { createPageMeta, normalizePagination } from './pagination';

describe('pagination utils', () => {
  it('normalizes query pagination values', () => {
    expect(normalizePagination({ page: 2, pageSize: 10 })).toEqual({ page: 2, pageSize: 10, skip: 10, take: 10 });
  });

  it('builds page metadata', () => {
    expect(createPageMeta(1, 20, 41)).toEqual({ page: 1, pageSize: 20, totalItems: 41, totalPages: 3 });
  });
});
