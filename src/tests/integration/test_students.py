import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.domain.students.infrastructure.models import Base as StudentsBase
from src.domain.students.infrastructure.repositories import StudentRepository
from src.domain.students.application.services import GradeService, StudentService
from src.shared.events.envelope import EventEnvelope, EventMetadata

engine = create_engine("sqlite:///:memory:")
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

from src.shared.events.outbox import Base as SharedBase

@pytest.fixture
def db_session():
    StudentsBase.metadata.create_all(bind=engine)
    SharedBase.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    yield session
    session.close()
    StudentsBase.metadata.drop_all(bind=engine)
    SharedBase.metadata.drop_all(bind=engine)

def test_idempotent_student_registered_consumption(db_session):
    repo = StudentRepository(db_session)
    service = StudentService(repo)
    
    event = EventEnvelope(
        topic="academics.enrollments",
        event_type="StudentRegisteredForCourse",
        metadata=EventMetadata(
            event_id="evt1",
            correlation_id="corr1",
            aggregate_id="stu1",
            version="v1",
            owner="academics_team",
            consumers=["students_team"]
        ),
        payload={"student_id": "stu1"}
    )
    
    # Consume once
    service.handle_student_registered_for_course(event)
    assert repo.is_event_processed("evt1", "students_enrollment")
    
    # Consume again - should not raise or duplicate
    service.handle_student_registered_for_course(event)
    assert repo.is_event_processed("evt1", "students_enrollment")

def test_grade_publication_and_gpa_recalculation(db_session):
    repo = StudentRepository(db_session)
    service = GradeService(repo)
    
    # 1. Publish Grade 1 (A, 3 credits)
    event1 = EventEnvelope(
        topic="students.grades",
        event_type="GradePublished",
        metadata=EventMetadata(
            event_id="evt_g1",
            correlation_id="g1",
            aggregate_id="stu1",
            version="v1",
            owner="students_team",
            consumers=[]
        ),
        payload={
            "student_id": "stu1",
            "course_id": "CS101",
            "grade_value": "B", # 3.0 points
            "credits_earned": 3
        }
    )
    
    # Since GradeService reads from DB to rebuild, we first need to actually submit/publish the grade in DB
    # The webhook just rebuilds transcript, the grade must exist in the GradeRecordDB
    service.submit_and_publish_grade("stu1", "off1", "CS101", "B", 3, 1)
    
    # Then the event is handled
    service.handle_grade_published(event1)
    
    proj = repo.get_transcript("stu1")
    assert proj.gpa == 3.0
    assert proj.total_credits_earned == 3
    assert "CS101" in proj.completed_courses

    # 2. Grade Correction (A instead of B)
    # New version, same offering
    service.submit_and_publish_grade("stu1", "off1", "CS101", "A", 3, 2)
    
    event2 = EventEnvelope(
        topic="students.grades",
        event_type="GradePublished",
        metadata=EventMetadata(event_id="evt_g2", correlation_id="g1", aggregate_id="stu1", version="v1", tenant_id="def", owner="stu", consumers=[]),
        payload={"student_id": "stu1", "course_id": "CS101", "grade_value": "A", "credits_earned": 3}
    )
    service.handle_grade_published(event2)
    
    proj2 = repo.get_transcript("stu1")
    # GPA should recalculate from version 2 (A = 4.0) instead of summing.
    assert proj2.gpa == 4.0
    assert proj2.total_credits_earned == 3 # Not 6!

def test_duplicate_grade_published_event(db_session):
    repo = StudentRepository(db_session)
    service = GradeService(repo)
    
    service.submit_and_publish_grade("stu1", "off1", "CS101", "A", 3, 1)
    event1 = EventEnvelope(
        topic="students.grades",
        event_type="GradePublished",
        metadata=EventMetadata(event_id="evt_g1", correlation_id="g1", aggregate_id="stu1", version="v1", tenant_id="def", owner="stu", consumers=[]),
        payload={"student_id": "stu1", "course_id": "CS101", "grade_value": "A", "credits_earned": 3}
    )
    
    service.handle_grade_published(event1)
    proj1 = repo.get_transcript("stu1")
    assert proj1.gpa == 4.0
    
    # Process duplicate event exactly
    service.handle_grade_published(event1)
    proj2 = repo.get_transcript("stu1")
    assert proj2.gpa == 4.0 # Should remain 4.0, not double
