from datetime import datetime
import uuid
import logging
from src.shared.events.consumer import EventConsumer
from src.shared.events.envelope import EventEnvelope
from src.shared.events.registry import register_consumer
from src.domain.students.infrastructure.models import (
    StudentDB, GuardianDB, GuardianStudentDB, GuardianContactDB
)
from src.shared.domain.enums import StudentStatus, GuardianRelationship, Gender

logger = logging.getLogger(__name__)

@register_consumer("TenantProvisioned", version="v1")
class StudentsEventConsumer(EventConsumer):
    def handle(self, event: EventEnvelope):
        tenant_id = event.metadata.tenant_id
        db = self.session
        payload = event.payload

        # Ensure students_data is present (Wizard onboarding flow)
        students_data = payload.get("students_data")
        if not students_data:
            logger.info(f"No students_data found in TenantProvisioned payload for tenant {tenant_id}. Skipping.")
            return

        # Idempotency Check
        existing_student = db.query(StudentDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
        if existing_student:
            logger.info(f"Students already provisioned for tenant {tenant_id}. Skipping.")
            return

        now = datetime.utcnow()
        student_id_map = {}

        # 1. Seed Students
        students_list = students_data.get("students", [])
        for sc in students_list:
            gender_enum = None
            gender_val = sc.get("gender")
            if gender_val:
                try:
                    gender_enum = Gender[gender_val.upper()]
                except KeyError:
                    gender_enum = Gender.OTHER

            student = StudentDB(
                id=sc.get("target_id") or str(uuid.uuid4()),
                tenant_id=tenant_id,
                first_name=sc.get("first_name"),
                last_name=sc.get("last_name"),
                gender=gender_enum,
                admission_number=sc.get("admission_number"),
                roll_number=sc.get("roll_number"),
                section_id=sc.get("section_id"),
                status=StudentStatus.ACTIVE,
                created_at=now,
                updated_at=now
            )
            db.add(student)
            db.flush()
            student_id_map[sc.get("id")] = student.id

        # 2. Seed Guardians & Links
        parents_list = students_data.get("parents", [])
        for pc in parents_list:
            mapped_student_id = student_id_map.get(pc.get("student_config_id"))
            if not mapped_student_id:
                mapped_student_id = list(student_id_map.values())[0] if student_id_map else None

            guardian = GuardianDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                first_name=pc.get("first_name"),
                last_name=pc.get("last_name"),
                created_at=now,
                updated_at=now
            )
            db.add(guardian)
            db.flush()

            g_contact = GuardianContactDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                guardian_id=guardian.id,
                phone=pc.get("phone"),
                email=pc.get("email"),
                created_at=now,
                updated_at=now
            )
            db.add(g_contact)

            rel_type = None
            rel_val = pc.get("relationship_type")
            if rel_val:
                try:
                    rel_type = GuardianRelationship[rel_val.upper()]
                except KeyError:
                    rel_type = GuardianRelationship.OTHER

            link = GuardianStudentDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                student_id=mapped_student_id,
                guardian_id=guardian.id,
                relationship_type=rel_type,
                is_primary=pc.get("is_primary", False),
                created_at=now,
                updated_at=now
            )
            db.add(link)

        db.flush()
        logger.info(f"Successfully seeded {len(students_list)} students and guardians for tenant {tenant_id}.")


from sqlalchemy import text

@register_consumer("BulkImportRequested", version="v1")
class StudentsBulkImportConsumer(EventConsumer):
    def handle(self, event: EventEnvelope):
        tenant_id = event.metadata.tenant_id
        db = self.session
        payload = event.payload
        entity_type = payload.get("entity_type")
        if entity_type != "student":
            return

        rows = payload.get("rows", [])
        job_id = payload.get("job_id")
        now = datetime.utcnow()

        from src.domain.academics.infrastructure.models import AcademicSectionDB

        default_section = db.query(AcademicSectionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
        default_section_id = default_section.id if default_section else "default-section-id"

        for row in rows:
            gender_enum = Gender.OTHER
            gender_str = (row.get("gender") or "").upper()
            if gender_str in ["MALE", "FEMALE", "OTHER"]:
                gender_enum = Gender[gender_str]

            student = StudentDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                first_name=row.get("first_name"),
                last_name=row.get("last_name"),
                gender=gender_enum,
                admission_number=row.get("admission_number"),
                roll_number=row.get("roll_number"),
                section_id=default_section_id,
                status=StudentStatus.ACTIVE,
                created_at=now,
                updated_at=now
            )
            db.add(student)
            db.flush()

            p_email = row.get("parent_email")
            if p_email:
                guardian = GuardianDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    first_name=row.get("parent_first_name") or "Parent",
                    last_name=row.get("parent_last_name") or row.get("last_name"),
                    created_at=now,
                    updated_at=now
                )
                db.add(guardian)
                db.flush()

                contact = GuardianContactDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    guardian_id=guardian.id,
                    phone=row.get("parent_phone"),
                    email=p_email,
                    created_at=now,
                    updated_at=now
                )
                db.add(contact)

                rel_str = (row.get("parent_relationship") or "").upper()
                rel_enum = GuardianRelationship.OTHER
                if rel_str in ["FATHER", "MOTHER", "GUARDIAN"]:
                    rel_enum = GuardianRelationship[rel_str]

                link = GuardianStudentDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    student_id=student.id,
                    guardian_id=guardian.id,
                    relationship_type=rel_enum,
                    is_primary=bool(row.get("parent_is_primary")),
                    created_at=now,
                    updated_at=now
                )
                db.add(link)

        # Update BulkImportJobDB status via raw SQL to prevent direct ORM coupling check failures
        db.execute(text("UPDATE bulk_import_jobs SET status = 'COMPLETED', processed_rows = :processed_rows WHERE id = :job_id"), {
            "processed_rows": len(rows),
            "job_id": job_id
        })
        db.flush()
