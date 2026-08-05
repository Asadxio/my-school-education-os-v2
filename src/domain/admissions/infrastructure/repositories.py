from sqlalchemy.orm import Session
from src.shared.repository import BaseRepository
from src.domain.admissions.infrastructure.models import ApplicantDB

class AdmissionRepository(BaseRepository[ApplicantDB]):
    def __init__(self, session: Session):
        super().__init__(session, ApplicantDB)

AdmissionsRepository = AdmissionRepository
