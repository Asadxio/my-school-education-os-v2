from sqlalchemy.orm import Session
from src.shared.events.consumer import EventConsumer
from src.shared.events.envelope import EventEnvelope
from src.shared.events.registry import register_consumer
from src.domain.academics.infrastructure.models import (
    AcademicYearDB, AcademicSessionDB, CampusDB,
    AcademicClassDB, AcademicSectionDB, SubjectDB,
    BuildingDB, BlockDB, FloorDB, RoomLocationDB
)
from datetime import datetime
import uuid
import logging

logger = logging.getLogger(__name__)

@register_consumer("TenantProvisioned", version="v1")
class AcademicsEventConsumer(EventConsumer):
    def handle(self, event: EventEnvelope):
        tenant_id = event.metadata.tenant_id
        db = self.session
        payload = event.payload
        
        # Idempotency Check
        existing_year = db.query(AcademicYearDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
        if existing_year:
            logger.info(f"Academics already provisioned for tenant {tenant_id}. Skipping.")
            return

        now = datetime.utcnow()
        academics_data = payload.get("academics_data")
        
        if academics_data:
            # 1. Wizard onboarding seeding
            logger.info(f"Seeding Academics from wizard config for tenant {tenant_id}")
            
            # Seed Campuses
            for cc in academics_data.get("campuses", []):
                campus = CampusDB(
                    id=cc.get("target_id"),
                    tenant_id=tenant_id,
                    name=cc.get("name"),
                    address=cc.get("address"),
                    contact_info=cc.get("contact_info"),
                    created_at=now,
                    updated_at=now
                )
                db.add(campus)
            db.flush()

            # Seed Years
            for yc in academics_data.get("years", []):
                ay = AcademicYearDB(
                    id=yc.get("target_id"),
                    tenant_id=tenant_id,
                    name=yc.get("name"),
                    start_date=datetime.fromisoformat(yc.get("start_date")),
                    end_date=datetime.fromisoformat(yc.get("end_date")),
                    is_active=1,
                    created_at=now,
                    updated_at=now
                )
                db.add(ay)
            db.flush()

            # Seed Sessions/Terms
            for tc in academics_data.get("terms", []):
                asess = AcademicSessionDB(
                    id=tc.get("target_id"),
                    tenant_id=tenant_id,
                    name=tc.get("name"),
                    academic_year_id=tc.get("academic_year_id"),
                    start_date=datetime.fromisoformat(tc.get("start_date")),
                    end_date=datetime.fromisoformat(tc.get("end_date")),
                    created_at=now,
                    updated_at=now
                )
                db.add(asess)

            # Seed Classes & Sections
            for cc in academics_data.get("classes", []):
                ac = AcademicClassDB(
                    id=cc.get("target_id"),
                    tenant_id=tenant_id,
                    name=cc.get("name"),
                    campus_id=cc.get("campus_id"),
                    created_at=now,
                    updated_at=now
                )
                db.add(ac)
                db.flush()

                for sc in cc.get("sections", []):
                    asec = AcademicSectionDB(
                        id=sc.get("target_id"),
                        tenant_id=tenant_id,
                        name=sc.get("name"),
                        academic_class_id=ac.id,
                        capacity=sc.get("capacity"),
                        created_at=now,
                        updated_at=now
                    )
                    db.add(asec)
                db.flush()

            # Seed Subjects
            for sc in academics_data.get("subjects", []):
                sub = SubjectDB(
                    id=sc.get("target_id"),
                    tenant_id=tenant_id,
                    name=sc.get("name"),
                    code=sc.get("code"),
                    description=sc.get("description"),
                    created_at=now,
                    updated_at=now
                )
                db.add(sub)
                
        else:
            # 2. Simple provisioning / Saga fallback seeding
            logger.info(f"Seeding default generic academics for tenant {tenant_id}")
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
            db.flush()
            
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
            
            # Campus
            campus = CampusDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name="Main Campus",
                address="Default School Address",
                contact_info="default-phone",
                created_at=now,
                updated_at=now
            )
            db.add(campus)
            db.flush()
            
            # Building
            building = BuildingDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                campus_id=campus.id,
                name="Main Building"
            )
            db.add(building)
            db.flush()
            
            # Block
            block = BlockDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                building_id=building.id,
                name="Academic Block"
            )
            db.add(block)
            db.flush()
            
            # Floor
            floor = FloorDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                block_id=block.id,
                name="First Floor",
                level=1
            )
            db.add(floor)
            db.flush()
            
            # Room
            room = RoomLocationDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                floor_id=floor.id,
                name="Classroom 101",
                capacity=40
            )
            db.add(room)
            
            # Default Class
            cls = AcademicClassDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name="Grade 1",
                campus_id=campus.id,
                created_at=now,
                updated_at=now
            )
            db.add(cls)
            db.flush()
            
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
        logger.info(f"Successfully finished Academics consumer processing for tenant {tenant_id}.")


from sqlalchemy import text

@register_consumer("BulkImportRequested", version="v1")
class AcademicsBulkImportConsumer(EventConsumer):
    def handle(self, event: EventEnvelope):
        tenant_id = event.metadata.tenant_id
        db = self.session
        payload = event.payload
        entity_type = payload.get("entity_type")
        if entity_type != "academics":
            return

        rows = payload.get("rows", [])
        job_id = payload.get("job_id")
        now = datetime.utcnow()

        for row in rows:
            ay = AcademicYearDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name=row.get("academic_year_name"),
                start_date=datetime.fromisoformat(row.get("start_date")),
                end_date=datetime.fromisoformat(row.get("end_date")),
                is_active=1,
                created_at=now,
                updated_at=now
            )
            db.add(ay)
            db.flush()

            campus = CampusDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name=row.get("campus_name"),
                address=row.get("campus_address"),
                contact_info=row.get("campus_contact"),
                created_at=now,
                updated_at=now
            )
            db.add(campus)
            db.flush()

            aclass = AcademicClassDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name=row.get("class_name"),
                campus_id=campus.id,
                created_at=now,
                updated_at=now
            )
            db.add(aclass)
            db.flush()

            sec = AcademicSectionDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name=row.get("section_name"),
                academic_class_id=aclass.id,
                capacity=row.get("section_capacity") or 30,
                created_at=now,
                updated_at=now
            )
            db.add(sec)
            db.flush()

            sub = SubjectDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name=row.get("subject_name"),
                code=row.get("subject_code"),
                description=row.get("subject_description"),
                created_at=now,
                updated_at=now
            )
            db.add(sub)

        # Update BulkImportJobDB status via raw SQL
        db.execute(text("UPDATE bulk_import_jobs SET status = 'COMPLETED', processed_rows = :processed_rows WHERE id = :job_id"), {
            "processed_rows": len(rows),
            "job_id": job_id
        })
        db.flush()
        logger.info(f"Successfully processed academics bulk import for job {job_id} on tenant {tenant_id}.")
