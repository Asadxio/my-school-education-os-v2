from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from src.shared.repository import BaseRepository
from src.domain.students.infrastructure.models import (
    StudentDB, GuardianDB, StudentDocumentDB, StudentMedicalRecordDB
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

class DocumentRepository(BaseRepository[StudentDocumentDB]):
    def __init__(self, session: Session):
        super().__init__(session, StudentDocumentDB)

class MedicalRepository(BaseRepository[StudentMedicalRecordDB]):
    def __init__(self, session: Session):
        super().__init__(session, StudentMedicalRecordDB)

