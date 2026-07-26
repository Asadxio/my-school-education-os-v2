import os
import sys
import uuid
import datetime

# Ensure src is in the path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.shared.unit_of_work import UnitOfWork
from src.domain.admissions.infrastructure.models import (
    ApplicantDB
)
from src.domain.students.infrastructure.models import (
    StudentDB,
    GuardianDB,
    AcademicYearDB,
    AcademicSessionDB,
    CampusDB,
    AcademicClassDB,
    AcademicSectionDB,
    SubjectDB,
    FeeCategoryDB,
    FeePlanDB
)
from src.shared.domain.enums import (
    AdmissionStatus,
    StudentStatus,
    Gender,
    BloodGroup,
    GuardianRelationship
)

def seed_database():
    database_url = os.environ.get("DATABASE_URL", "sqlite:///./platform_phase2.db")
    engine = create_engine(database_url)
    SessionFactory = sessionmaker(bind=engine)
    
    with UnitOfWork(SessionFactory) as uow:
        tenant_id = "default"
        
        print("Seeding Campuses...")
        main_campus = CampusDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name="Main Campus",
            code="MC"
        )
        uow.session.add(main_campus)

        print("Seeding Academic Years & Sessions...")
        ay = AcademicYearDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            start_date=datetime.date(2025, 4, 1),
            end_date=datetime.date(2026, 3, 31),
            is_active=True
        )
        uow.session.add(ay)
        
        session = AcademicSessionDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name="2025-2026",
            academic_year_id=ay.id
        )
        uow.session.add(session)

        print("Seeding Classes & Sections...")
        cls = AcademicClassDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name="Grade 1",
            campus_id=main_campus.id,
            session_id=session.id,
            capacity=40
        )
        uow.session.add(cls)

        sec = AcademicSectionDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name="A",
            class_id=cls.id
        )
        uow.session.add(sec)

        print("Seeding Fee Categories & Plans...")
        tuition = FeeCategoryDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name="Tuition Fee",
            category_type="TUITION"
        )
        uow.session.add(tuition)

        plan = FeePlanDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name="Standard Grade 1 Plan",
            total_amount=15000.00
        )
        uow.session.add(plan)

        print("Seeding Admission Applicant...")
        applicant = ApplicantDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            first_name="John",
            last_name="Doe",
            date_of_birth=datetime.date(2018, 5, 12),
            email="john.doe@example.com",
            phone="+1234567890",
            target_grade="Grade 1",
            status=AdmissionStatus.SUBMITTED.value
        )
        uow.session.add(applicant)

        uow.commit()
        print("Seeding completed successfully.")

if __name__ == "__main__":
    seed_database()
