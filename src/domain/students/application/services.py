from typing import List, Optional
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext
from src.domain.students.application.schemas import (
    StudentCreate, StudentUpdate, StudentResponse, 
    GuardianCreate, GuardianUpdate, GuardianResponse, 
    StudentDocumentCreate, StudentDocumentUpdate, StudentDocumentResponse,
    GuardianStudentCreate, GuardianStudentResponse,
    EmergencyContactCreate, EmergencyContactResponse
)
from src.domain.students.infrastructure.models import (
    StudentDB, GuardianDB, StudentDocumentDB, GuardianStudentDB, StudentEmergencyContactDB
)
from src.shared.repository import BaseRepository
from src.shared.domain.enums import StudentStatus

class StudentService:
    def __init__(self, uow: UnitOfWork, tenant_context=None):
        self.uow = uow
        
    def _get_tenant_id(self) -> str:
        return TenantContext.get_tenant_id()

    def create(self, dto: StudentCreate) -> StudentResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            data = dto.model_dump(exclude_unset=True)
            if 'tenant_id' not in data or not data['tenant_id']:
                data['tenant_id'] = self._get_tenant_id()
            entity = StudentDB(**data)
            repo.add(entity)
            self.uow.commit()
            return StudentResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[StudentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return StudentResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[StudentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [StudentResponse.model_validate(e) for e in entities]

    def search(
        self,
        q: Optional[str] = None,
        status: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        skip: int = 0,
        limit: int = 100,
    ):
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            filters = {}
            if status:
                filters["status"] = status
            items, total = repo.search(
                filters=filters or None,
                search_text=q,
                search_fields=["first_name", "last_name"],
                sort_by=sort_by,
                sort_order=sort_order,
                skip=skip,
                limit=limit,
            )
            return [StudentResponse.model_validate(e) for e in items], total
            
    def update(self, id: str, dto: StudentUpdate) -> Optional[StudentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            repo.update(entity)
            self.uow.commit()
            return StudentResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

    def archive(self, id: str) -> Optional[StudentResponse]:
        return self.update(id, StudentUpdate(status=StudentStatus.INACTIVE))

    def restore(self, id: str) -> Optional[StudentResponse]:
        return self.update(id, StudentUpdate(status=StudentStatus.ACTIVE))

    def transfer_class(self, id: str, target_section_id: str) -> Optional[StudentResponse]:
        return self.update(id, StudentUpdate(section_id=target_section_id))

    def promote(self, id: str, target_section_id: str) -> Optional[StudentResponse]:
        # Promotion logic could involve historical tracking, but for now just updates section
        return self.update(id, StudentUpdate(section_id=target_section_id))

    def graduate(self, id: str) -> Optional[StudentResponse]:
        return self.update(id, StudentUpdate(status=StudentStatus.GRADUATED))

    def suspend(self, id: str) -> Optional[StudentResponse]:
        return self.update(id, StudentUpdate(status=StudentStatus.SUSPENDED))

    def reactivate(self, id: str) -> Optional[StudentResponse]:
        return self.update(id, StudentUpdate(status=StudentStatus.ACTIVE))

    # Bulk Operations
    def bulk_archive(self, student_ids: List[str]) -> List[StudentResponse]:
        updated = []
        for sid in student_ids:
            res = self.archive(sid)
            if res: updated.append(res)
        return updated

    def bulk_restore(self, student_ids: List[str]) -> List[StudentResponse]:
        updated = []
        for sid in student_ids:
            res = self.restore(sid)
            if res: updated.append(res)
        return updated

    def bulk_transfer_class(self, student_ids: List[str], target_section_id: str) -> List[StudentResponse]:
        updated = []
        for sid in student_ids:
            res = self.transfer_class(sid, target_section_id)
            if res: updated.append(res)
        return updated

    def bulk_promote(self, student_ids: List[str], target_section_id: str) -> List[StudentResponse]:
        updated = []
        for sid in student_ids:
            res = self.promote(sid, target_section_id)
            if res: updated.append(res)
        return updated

    # Guardian Management
    def add_guardian(self, student_id: str, dto: GuardianStudentCreate) -> Optional[GuardianStudentResponse]:
        with self.uow:
            student_repo = BaseRepository(self.uow.session, StudentDB)
            student = student_repo.get_by_id(student_id)
            if not student:
                return None
                
            guardian_repo = BaseRepository(self.uow.session, GuardianDB)
            guardian = guardian_repo.get_by_id(dto.guardian_id)
            if not guardian:
                return None

            repo = BaseRepository(self.uow.session, GuardianStudentDB)
            entity = GuardianStudentDB(
                student_id=student_id,
                guardian_id=dto.guardian_id,
                relationship_type=dto.relationship_type,
                is_primary=dto.is_primary,
                tenant_id=self._get_tenant_id()
            )
            repo.add(entity)
            self.uow.commit()
            return GuardianStudentResponse.model_validate(entity)

    def remove_guardian(self, student_id: str, guardian_id: str) -> bool:
        with self.uow:
            BaseRepository(self.uow.session, GuardianStudentDB)
            # Find the relationship
            entity = self.uow.session.query(GuardianStudentDB).filter_by(student_id=student_id, guardian_id=guardian_id).first()
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

    def set_primary_guardian(self, student_id: str, guardian_id: str) -> bool:
        with self.uow:
            relationships = self.uow.session.query(GuardianStudentDB).filter_by(student_id=student_id).all()
            if not any(r.guardian_id == guardian_id for r in relationships):
                return False
                
            for r in relationships:
                if r.guardian_id == guardian_id:
                    r.is_primary = True
                else:
                    r.is_primary = False
            self.uow.commit()
            return True

    def get_guardians(self, student_id: str) -> List[GuardianStudentResponse]:
        with self.uow:
            relationships = self.uow.session.query(GuardianStudentDB).filter_by(student_id=student_id).all()
            return [GuardianStudentResponse.model_validate(r) for r in relationships]

    # Emergency Contact
    def add_emergency_contact(self, student_id: str, dto: EmergencyContactCreate) -> Optional[EmergencyContactResponse]:
        with self.uow:
            student_repo = BaseRepository(self.uow.session, StudentDB)
            student = student_repo.get_by_id(student_id)
            if not student:
                return None
                
            repo = BaseRepository(self.uow.session, StudentEmergencyContactDB)
            entity = StudentEmergencyContactDB(
                student_id=student_id,
                name=dto.name,
                relationship_type=dto.relationship_type,
                phone=dto.phone,
                tenant_id=self._get_tenant_id()
            )
            repo.add(entity)
            self.uow.commit()
            return EmergencyContactResponse.model_validate(entity)

class GuardianService:
    def __init__(self, uow: UnitOfWork, tenant_context=None):
        self.uow = uow
        
    def _get_tenant_id(self) -> str:
        return TenantContext.get_tenant_id()

    def create(self, dto: GuardianCreate) -> GuardianResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            data = dto.model_dump(exclude_unset=True)
            if 'tenant_id' not in data or not data['tenant_id']:
                data['tenant_id'] = self._get_tenant_id()
            entity = GuardianDB(**data)
            repo.add(entity)
            self.uow.commit()
            return GuardianResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[GuardianResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return GuardianResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[GuardianResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [GuardianResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: GuardianUpdate) -> Optional[GuardianResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            repo.update(entity)
            self.uow.commit()
            return GuardianResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, GuardianDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

class StudentDocumentService:
    def __init__(self, uow: UnitOfWork, tenant_context=None):
        self.uow = uow
        
    def _get_tenant_id(self) -> str:
        return TenantContext.get_tenant_id()

    def create(self, dto: StudentDocumentCreate) -> StudentDocumentResponse:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            data = dto.model_dump(exclude_unset=True)
            if 'tenant_id' not in data or not data['tenant_id']:
                data['tenant_id'] = self._get_tenant_id()
            entity = StudentDocumentDB(**data)
            repo.add(entity)
            self.uow.commit()
            return StudentDocumentResponse.model_validate(entity)
            
    def get(self, id: str) -> Optional[StudentDocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return StudentDocumentResponse.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[StudentDocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [StudentDocumentResponse.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: StudentDocumentUpdate) -> Optional[StudentDocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            repo.update(entity)
            self.uow.commit()
            return StudentDocumentResponse.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, StudentDocumentDB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True
