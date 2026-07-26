from typing import List, Optional
import uuid
from datetime import datetime
from src.shared.caching.redis import cache_response, evict_cache_by_pattern
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext
from src.domain.finance.application.schemas import (
    FeeCategoryCreate, FeeCategoryUpdate, FeeCategoryResponse, 
    FeePlanCreate, FeePlanUpdate, FeePlanResponse, 
    FeePlanItemCreate, FeePlanItemUpdate, FeePlanItemResponse,
    AssignFeePlanRequest, StudentFeePlanResponse
)
from src.domain.finance.infrastructure.models import (
    FeeCategoryDB, FeePlanDB, FeePlanItemDB, StudentFeePlanDB
)
from src.shared.repository import BaseRepository

class FeeCategoryService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: FeeCategoryCreate) -> FeeCategoryResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeeCategoryDB)
            data = dto.model_dump()
            data['id'] = str(uuid.uuid4())
            data['created_at'] = datetime.utcnow()
            data['updated_at'] = datetime.utcnow()
            if not data.get('tenant_id'):
                data['tenant_id'] = TenantContext.get_tenant_id()
            entity = FeeCategoryDB(**data)
            repo.add(entity)
            self.uow.commit()
            return FeeCategoryResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[FeeCategoryResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeeCategoryDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return FeeCategoryResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[FeeCategoryResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeeCategoryDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [FeeCategoryResponse.model_validate(e) for e in entities]

    def search(
        self,
        q: Optional[str] = None,
        sort_by: str = "name",
        sort_order: str = "asc",
        skip: int = 0,
        limit: int = 100,
    ):
        with self.uow:
            repo = BaseRepository(self.uow.session, FeeCategoryDB)
            items, total = repo.search(
                search_text=q,
                search_fields=["name", "description"],
                sort_by=sort_by,
                sort_order=sort_order,
                skip=skip,
                limit=limit,
            )
            return [FeeCategoryResponse.model_validate(e) for e in items], total

    def update(self, id: str, dto: FeeCategoryUpdate) -> Optional[FeeCategoryResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeeCategoryDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            entity.updated_at = datetime.utcnow()
            repo.update(entity)
            self.uow.commit()
            return FeeCategoryResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeeCategoryDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

class FeePlanService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: FeePlanCreate) -> FeePlanResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanDB)
            data = dto.model_dump(exclude_unset=True)
            data['id'] = str(uuid.uuid4())
            data['created_at'] = datetime.utcnow()
            data['updated_at'] = datetime.utcnow()
            entity = FeePlanDB(**data)
            repo.add(entity)
            self.uow.commit()
            
            # Invalidate cache
            tenant_id = TenantContext.get_tenant_id()
            evict_cache_by_pattern(f"{tenant_id}:get:*")
            evict_cache_by_pattern(f"{tenant_id}:list:*")
            
            return FeePlanResponse.model_validate(entity)
            
    @cache_response(ttl_seconds=3600)
    def get(self, id: str) -> Optional[FeePlanResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return FeePlanResponse.model_validate(entity)
            
    @cache_response(ttl_seconds=3600)
    def list(self, skip: int = 0, limit: int = 100) -> List[FeePlanResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [FeePlanResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: FeePlanUpdate) -> Optional[FeePlanResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            entity.updated_at = datetime.utcnow()
            repo.update(entity)
            self.uow.commit()
            
            # Invalidate cache
            tenant_id = TenantContext.get_tenant_id()
            evict_cache_by_pattern(f"{tenant_id}:get:*")
            evict_cache_by_pattern(f"{tenant_id}:list:*")
            
            return FeePlanResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            
            # Invalidate cache
            tenant_id = TenantContext.get_tenant_id()
            evict_cache_by_pattern(f"{tenant_id}:get:*")
            evict_cache_by_pattern(f"{tenant_id}:list:*")
            
            return True

    def assign_to_student(self, dto: AssignFeePlanRequest, tenant_id: str) -> StudentFeePlanResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentFeePlanDB)
            entity = StudentFeePlanDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                student_id=dto.student_id,
                fee_plan_id=dto.fee_plan_id,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            repo.add(entity)
            self.uow.commit()
            return StudentFeePlanResponse.model_validate(entity)

class FeePlanItemService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: FeePlanItemCreate) -> FeePlanItemResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanItemDB)
            data = dto.model_dump(exclude_unset=True)
            data['id'] = str(uuid.uuid4())
            data['created_at'] = datetime.utcnow()
            data['updated_at'] = datetime.utcnow()
            entity = FeePlanItemDB(**data)
            repo.add(entity)
            self.uow.commit()
            return FeePlanItemResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[FeePlanItemResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanItemDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return FeePlanItemResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[FeePlanItemResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanItemDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [FeePlanItemResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: FeePlanItemUpdate) -> Optional[FeePlanItemResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanItemDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            entity.updated_at = datetime.utcnow()
            repo.update(entity)
            self.uow.commit()
            return FeePlanItemResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, FeePlanItemDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

