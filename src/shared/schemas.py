"""Shared pagination schema used across all domains."""
from typing import TypeVar, Generic, List, Any
from pydantic import BaseModel

T = TypeVar("T")

class PaginatedResponse(BaseModel, Generic[T]):
    items: List[Any]
    total: int
    skip: int
    limit: int
    has_more: bool

    @classmethod
    def create(cls, items: list, total: int, skip: int, limit: int) -> "PaginatedResponse":
        return cls(
            items=items,
            total=total,
            skip=skip,
            limit=limit,
            has_more=(skip + limit) < total,
        )
