from sqlalchemy.orm import Session
from src.shared.repository import BaseRepository
from src.shared.events.audit import AuditLog

class AuditRepository(BaseRepository[AuditLog]):
    def __init__(self, session: Session):
        super().__init__(session, AuditLog)
