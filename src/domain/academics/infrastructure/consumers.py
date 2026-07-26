from sqlalchemy.orm import Session
from src.shared.events.consumer import EventConsumer
from src.shared.events.envelope import EventEnvelope
from src.shared.events.registry import register_consumer
from src.domain.academics.infrastructure.models import AcademicYearDB, AcademicSessionDB, AcademicClassDB, AcademicSectionDB, SubjectDB
from datetime import datetime
import uuid

@register_consumer("TenantProvisioned", version="v1")
class AcademicsEventConsumer(EventConsumer):
    def handle(self, event: EventEnvelope):
        tenant_id = event.payload["tenant_id"]
        db = self.session
        
        # Idempotent check
        existing = db.query(AcademicYearDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
        if existing:
            return
            
        now = datetime.utcnow()
        start_date = datetime(now.year, 1, 1)
        end_date = datetime(now.year, 12, 31)
        
        # Academic Year
        ay = AcademicYearDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name=f"Academic Year {now.year}",
            start_date=start_date,
            end_date=end_date,
            is_active=1,
            created_at=now,
            updated_at=now
        )
        db.add(ay)
        
        # Academic Session
        sess = AcademicSessionDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name=f"Session Spring {now.year}",
            academic_year_id=ay.id,
            start_date=start_date,
            end_date=end_date,
            created_at=now,
            updated_at=now
        )
        db.add(sess)
        
        # Default Class
        cls = AcademicClassDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name="Grade 1",
            campus_id="default-campus",
            created_at=now,
            updated_at=now
        )
        db.add(cls)
        
        # Default Section
        sect = AcademicSectionDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name="Section A",
            academic_class_id=cls.id,
            capacity=30,
            created_at=now,
            updated_at=now
        )
        db.add(sect)
        
        # Default Subject
        sub = SubjectDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name="Mathematics",
            code="MATH101",
            description="Foundational math concepts",
            created_at=now,
            updated_at=now
        )
        db.add(sub)
        db.flush()
