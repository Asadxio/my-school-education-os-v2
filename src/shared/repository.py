from typing import TypeVar, Generic, Type, List, Optional, Any, Dict, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select, func, asc, desc
from src.shared.events.outbox import BaseEntity

T = TypeVar('T', bound=BaseEntity)

class BaseRepository(Generic[T]):
    def __init__(self, session: Session, model: Type[T]):
        self.session = session
        self.model = model
        
    def get_by_id(self, id: str) -> Optional[T]:
        return self.session.execute(
            select(self.model).filter(self.model.id == id)
        ).scalar_one_or_none()
        
    def get_all(self, skip: int = 0, limit: int = 100, options: Optional[List[Any]] = None) -> List[T]:
        stmt = select(self.model).offset(skip).limit(limit)
        if options:
            stmt = stmt.options(*options)
        return self.session.execute(stmt).scalars().all()

    def search(
        self,
        filters: Optional[Dict[str, Any]] = None,
        search_text: Optional[str] = None,
        search_fields: Optional[List[str]] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "asc",
        skip: int = 0,
        limit: int = 100,
        options: Optional[List[Any]] = None,
    ) -> Tuple[List[T], int]:
        """
        Search with optional field filters, full-text search across specified columns,
        sorting, and offset/limit pagination.
        Returns (items, total_count).
        """
        stmt = select(self.model)

        # Exact-match field filters
        if filters:
            for field, value in filters.items():
                col = getattr(self.model, field, None)
                if col is not None and value is not None:
                    stmt = stmt.where(col == value)

        # Full-text search across string fields
        if search_text and search_fields:
            from sqlalchemy import or_
            search_clauses = []
            for field in search_fields:
                col = getattr(self.model, field, None)
                if col is not None:
                    search_clauses.append(col.ilike(f"%{search_text}%"))
            if search_clauses:
                stmt = stmt.where(or_(*search_clauses))

        # Count before pagination
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self.session.execute(count_stmt).scalar_one()

        # Sorting
        if sort_by:
            col = getattr(self.model, sort_by, None)
            if col is not None:
                stmt = stmt.order_by(desc(col) if sort_order.lower() == "desc" else asc(col))

        stmt = stmt.offset(skip).limit(limit)
        if options:
            stmt = stmt.options(*options)
        items = self.session.execute(stmt).scalars().all()
        return items, total

    def add(self, entity: T) -> T:
        self.session.add(entity)
        return entity
        
    def update(self, entity: T) -> T:
        return self.session.merge(entity)
        
    def delete(self, id: str) -> bool:
        entity = self.get_by_id(id)
        if entity:
            self.session.delete(entity)
            return True
        return False
