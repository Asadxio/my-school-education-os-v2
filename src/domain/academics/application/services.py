import uuid
from datetime import datetime
from typing import List, Optional
from src.shared.caching.redis import cache_response, evict_cache_by_pattern
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext
from src.domain.academics.application.schemas import (
    AcademicYearCreate, AcademicYearUpdate, AcademicYearResponse,
    AcademicSessionCreate, AcademicSessionUpdate, AcademicSessionResponse,
    CampusCreate, CampusUpdate, CampusResponse,
    AcademicClassCreate, AcademicClassUpdate, AcademicClassResponse,
    AcademicSectionCreate, AcademicSectionUpdate, AcademicSectionResponse,
    SubjectCreate, SubjectUpdate, SubjectResponse
)
from src.domain.academics.infrastructure.models import (
    AcademicYearDB, AcademicSessionDB, CampusDB,
    AcademicClassDB, AcademicSectionDB, SubjectDB
)
from src.shared.repository import BaseRepository

class AcademicYearService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: AcademicYearCreate) -> AcademicYearResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicYearDB)
            tenant_id = TenantContext.get_tenant_id()
            data = dto.model_dump(exclude_unset=True)
            if 'is_active' in data:
                data['is_active'] = 1 if data['is_active'] else 0
            data['tenant_id'] = tenant_id
            data['id'] = str(uuid.uuid4())
            data['created_at'] = datetime.utcnow()
            data['updated_at'] = datetime.utcnow()
            entity = AcademicYearDB(**data)
            repo.add(entity)
            self.uow.commit()
            return AcademicYearResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[AcademicYearResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicYearDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            return AcademicYearResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[AcademicYearResponse]:
        with self.uow:
            BaseRepository(self.uow.session, AcademicYearDB)
            entities = self.uow.session.query(AcademicYearDB).filter(AcademicYearDB.tenant_id == TenantContext.get_tenant_id()).offset(skip).limit(limit).all()
            return [AcademicYearResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: AcademicYearUpdate) -> Optional[AcademicYearResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicYearDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                if key == 'is_active':
                    value = 1 if value else 0
                setattr(entity, key, value)
            entity.updated_at = datetime.utcnow()
            repo.update(entity)
            self.uow.commit()
            return AcademicYearResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicYearDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

class AcademicSessionService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: AcademicSessionCreate) -> AcademicSessionResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicSessionDB)
            tenant_id = TenantContext.get_tenant_id()
            data = dto.model_dump(exclude_unset=True)
            data['tenant_id'] = tenant_id
            data['id'] = str(uuid.uuid4())
            data['created_at'] = datetime.utcnow()
            data['updated_at'] = datetime.utcnow()
            entity = AcademicSessionDB(**data)
            repo.add(entity)
            self.uow.commit()
            
            # Invalidate cache
            evict_cache_by_pattern(f"{tenant_id}:get:*")
            evict_cache_by_pattern(f"{tenant_id}:list:*")
            
            return AcademicSessionResponse.model_validate(entity)
            
    @cache_response(ttl_seconds=3600)
    def get(self, id: str) -> Optional[AcademicSessionResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicSessionDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            return AcademicSessionResponse.model_validate(entity)
            
    @cache_response(ttl_seconds=3600)
    def list(self, skip: int = 0, limit: int = 100) -> List[AcademicSessionResponse]:
        with self.uow:
            BaseRepository(self.uow.session, AcademicSessionDB)
            entities = self.uow.session.query(AcademicSessionDB).filter(AcademicSessionDB.tenant_id == TenantContext.get_tenant_id()).offset(skip).limit(limit).all()
            return [AcademicSessionResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: AcademicSessionUpdate) -> Optional[AcademicSessionResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicSessionDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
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
            
            return AcademicSessionResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicSessionDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            
            # Invalidate cache
            tenant_id = TenantContext.get_tenant_id()
            evict_cache_by_pattern(f"{tenant_id}:get:*")
            evict_cache_by_pattern(f"{tenant_id}:list:*")
            
            return True

class CampusService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: CampusCreate) -> CampusResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, CampusDB)
            tenant_id = TenantContext.get_tenant_id()
            data = dto.model_dump(exclude_unset=True)
            data['tenant_id'] = tenant_id
            data['id'] = str(uuid.uuid4())
            data['created_at'] = datetime.utcnow()
            data['updated_at'] = datetime.utcnow()
            entity = CampusDB(**data)
            repo.add(entity)
            self.uow.commit()
            return CampusResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[CampusResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, CampusDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            return CampusResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[CampusResponse]:
        with self.uow:
            BaseRepository(self.uow.session, CampusDB)
            entities = self.uow.session.query(CampusDB).filter(CampusDB.tenant_id == TenantContext.get_tenant_id()).offset(skip).limit(limit).all()
            return [CampusResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: CampusUpdate) -> Optional[CampusResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, CampusDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            entity.updated_at = datetime.utcnow()
            repo.update(entity)
            self.uow.commit()
            return CampusResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, CampusDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

class AcademicClassService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: AcademicClassCreate) -> AcademicClassResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicClassDB)
            tenant_id = TenantContext.get_tenant_id()
            data = dto.model_dump(exclude_unset=True)
            data['tenant_id'] = tenant_id
            data['id'] = str(uuid.uuid4())
            data['created_at'] = datetime.utcnow()
            data['updated_at'] = datetime.utcnow()
            entity = AcademicClassDB(**data)
            repo.add(entity)
            self.uow.commit()
            return AcademicClassResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[AcademicClassResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicClassDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            return AcademicClassResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[AcademicClassResponse]:
        with self.uow:
            BaseRepository(self.uow.session, AcademicClassDB)
            entities = self.uow.session.query(AcademicClassDB).filter(AcademicClassDB.tenant_id == TenantContext.get_tenant_id()).offset(skip).limit(limit).all()
            return [AcademicClassResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: AcademicClassUpdate) -> Optional[AcademicClassResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicClassDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            entity.updated_at = datetime.utcnow()
            repo.update(entity)
            self.uow.commit()
            return AcademicClassResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicClassDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

class AcademicSectionService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: AcademicSectionCreate) -> AcademicSectionResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicSectionDB)
            tenant_id = TenantContext.get_tenant_id()
            data = dto.model_dump(exclude_unset=True)
            data['tenant_id'] = tenant_id
            data['id'] = str(uuid.uuid4())
            data['created_at'] = datetime.utcnow()
            data['updated_at'] = datetime.utcnow()
            entity = AcademicSectionDB(**data)
            repo.add(entity)
            self.uow.commit()
            return AcademicSectionResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[AcademicSectionResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicSectionDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            return AcademicSectionResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[AcademicSectionResponse]:
        with self.uow:
            BaseRepository(self.uow.session, AcademicSectionDB)
            entities = self.uow.session.query(AcademicSectionDB).filter(AcademicSectionDB.tenant_id == TenantContext.get_tenant_id()).offset(skip).limit(limit).all()
            return [AcademicSectionResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: AcademicSectionUpdate) -> Optional[AcademicSectionResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicSectionDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            entity.updated_at = datetime.utcnow()
            repo.update(entity)
            self.uow.commit()
            return AcademicSectionResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, AcademicSectionDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

class SubjectService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: SubjectCreate) -> SubjectResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, SubjectDB)
            tenant_id = TenantContext.get_tenant_id()
            data = dto.model_dump(exclude_unset=True)
            data['tenant_id'] = tenant_id
            data['id'] = str(uuid.uuid4())
            data['created_at'] = datetime.utcnow()
            data['updated_at'] = datetime.utcnow()
            entity = SubjectDB(**data)
            repo.add(entity)
            self.uow.commit()
            return SubjectResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[SubjectResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, SubjectDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            return SubjectResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[SubjectResponse]:
        with self.uow:
            BaseRepository(self.uow.session, SubjectDB)
            entities = self.uow.session.query(SubjectDB).filter(SubjectDB.tenant_id == TenantContext.get_tenant_id()).offset(skip).limit(limit).all()
            return [SubjectResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: SubjectUpdate) -> Optional[SubjectResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, SubjectDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            entity.updated_at = datetime.utcnow()
            repo.update(entity)
            self.uow.commit()
            return SubjectResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, SubjectDB)
            entity = repo.get_by_id(id)
            if not entity or entity.tenant_id != TenantContext.get_tenant_id():
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True
