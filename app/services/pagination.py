"""Pagination helpers shared by application services."""

from math import ceil

from app.schemas.pagination import PaginationMeta


def pagination_meta(*, page: int, page_size: int, total_items: int) -> PaginationMeta:
    return PaginationMeta(
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=ceil(total_items / page_size) if total_items else 0,
    )
