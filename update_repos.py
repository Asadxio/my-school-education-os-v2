import os

shared_repo_content = """from typing import TypeVar, Generic, Type, List, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import select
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
        
    def get_all(self, skip: int = 0, limit: int = 100) -> List[T]:
        return self.session.execute(
            select(self.model).offset(skip).limit(limit)
        ).scalars().all()
        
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
"""

student_repos_content = """from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from src.shared.repository import BaseRepository
from src.domain.students.infrastructure.models import (
    StudentDB, GuardianDB, FeePlanDB, StudentDocumentDB, StudentMedicalRecordDB, AcademicYearDB
)

class StudentRepository(BaseRepository[StudentDB]):
    def __init__(self, session: Session):
        super().__init__(session, StudentDB)
        
    def get_by_admission_number(self, admission_number: str) -> Optional[StudentDB]:
        return self.session.execute(
            select(StudentDB).filter(StudentDB.admission_number == admission_number)
        ).scalar_one_or_none()

class GuardianRepository(BaseRepository[GuardianDB]):
    def __init__(self, session: Session):
        super().__init__(session, GuardianDB)

class FeePlanRepository(BaseRepository[FeePlanDB]):
    def __init__(self, session: Session):
        super().__init__(session, FeePlanDB)

class DocumentRepository(BaseRepository[StudentDocumentDB]):
    def __init__(self, session: Session):
        super().__init__(session, StudentDocumentDB)

class MedicalRepository(BaseRepository[StudentMedicalRecordDB]):
    def __init__(self, session: Session):
        super().__init__(session, StudentMedicalRecordDB)

class AcademicRepository(BaseRepository[AcademicYearDB]):
    def __init__(self, session: Session):
        super().__init__(session, AcademicYearDB)
"""

admission_repos_content = """from sqlalchemy.orm import Session
from sqlalchemy import select
from src.shared.repository import BaseRepository
from src.domain.admissions.infrastructure.models import ApplicantDB

class AdmissionRepository(BaseRepository[ApplicantDB]):
    def __init__(self, session: Session):
        super().__init__(session, ApplicantDB)
"""

audit_repo_content = """from sqlalchemy.orm import Session
from src.shared.repository import BaseRepository
from src.shared.events.audit import AuditLog

class AuditRepository(BaseRepository[AuditLog]):
    def __init__(self, session: Session):
        super().__init__(session, AuditLog)
"""

os.makedirs("src/shared", exist_ok=True)
with open("src/shared/repository.py", "w") as f:
    f.write(shared_repo_content)

os.makedirs("src/domain/students/infrastructure", exist_ok=True)
with open("src/domain/students/infrastructure/repositories.py", "w") as f:
    f.write(student_repos_content)

os.makedirs("src/domain/admissions/infrastructure", exist_ok=True)
with open("src/domain/admissions/infrastructure/repositories.py", "w") as f:
    f.write(admission_repos_content)

os.makedirs("src/shared/events", exist_ok=True)
with open("src/shared/events/audit_repository.py", "w") as f:
    f.write(audit_repo_content)

print("Repositories generated successfully.")
