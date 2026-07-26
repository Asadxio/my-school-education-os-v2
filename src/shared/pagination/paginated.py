from typing import TypeVar, Generic, Sequence
from src.shared.core.base import EnterpriseBaseModel

T = TypeVar("T")

class PaginatedResult(EnterpriseBaseModel, Generic[T]):
    """Standard pagination response envelope."""
    items: Sequence[T]
    total_count: int
    page: int
    page_size: int
    has_next: bool
