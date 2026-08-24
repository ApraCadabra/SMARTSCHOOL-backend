from typing import Generic, TypeVar

from pydantic import BaseModel, Field

ItemT = TypeVar("ItemT")


class PaginationMeta(BaseModel):
    page: int = Field(gt=0, description="Current page number")
    page_size: int = Field(gt=0, description="Number of items per page")
    total_items: int = Field(ge=0, description="Total number of items")
    total_pages: int = Field(ge=0, description="Total number of pages")


class PaginatedEnvelope(BaseModel, Generic[ItemT]):
    meta: PaginationMeta
    items: list[ItemT]
