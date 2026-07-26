import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.domain.academics.infrastructure.models import Base as AcademicsBase
from src.domain.academics.infrastructure.models import CourseDB, CourseOfferingDB
from src.domain.academics.infrastructure.repositories import AcademicsRepository
from src.domain.academics.application.services import CourseRegistrationService
from src.domain.academics.domain.models import RegistrationStatus

engine = create_engine("sqlite:///:memory:")
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class MockTranscriptService:
    def __init__(self, completed_courses=None):
        self.completed = completed_courses or []
    def get_completed_courses(self, student_id: str):
        return self.completed

from src.shared.events.outbox import Base as SharedBase

@pytest.fixture
def db_session():
    AcademicsBase.metadata.create_all(bind=engine)
    SharedBase.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    yield session
    session.close()
    AcademicsBase.metadata.drop_all(bind=engine)
    SharedBase.metadata.drop_all(bind=engine)

def test_registration_state_transition_and_prerequisites(db_session):
    # Setup Data
    db_course = CourseDB(id="c1", code="CS102", title="Data Structures", description="DS Course", credits=4, prerequisites=["CS101"])
    db_offering = CourseOfferingDB(id="off1", course_id="CS102", term_id="FA26", capacity=10, time_slots=["MON_10"])
    db_session.add(db_course)
    db_session.add(db_offering)
    db_session.commit()

    repo = AcademicsRepository(db_session)
    
    # 1. Prerequisite Validation Fails
    service_fail = CourseRegistrationService(repo, MockTranscriptService(completed_courses=[]))
    req1 = service_fail.register_student("stu1", "off1")
    assert req1.status == RegistrationStatus.REJECTED
    assert req1.rejection_reason == "PREREQUISITE_FAILED"

    # 2. Success Transition
    service_pass = CourseRegistrationService(repo, MockTranscriptService(completed_courses=["CS101"]))
    req2 = service_pass.register_student("stu1", "off1")
    assert req2.status == RegistrationStatus.REGISTERED
    
    # Check duplicate enrollment rejection
    req3 = service_pass.register_student("stu1", "off1")
    assert req3.status == RegistrationStatus.REJECTED
    assert req3.rejection_reason == "DUPLICATE_ENROLLMENT"

def test_timetable_conflict_and_capacity(db_session):
    db_course = CourseDB(id="c1", code="CS101", title="Intro", description="Intro course", credits=3, prerequisites=[])
    db_course2 = CourseDB(id="c2", code="MATH101", title="Math", description="Math course", credits=3, prerequisites=[])
    # Both at same time
    db_offering = CourseOfferingDB(id="off1", course_id="CS101", term_id="FA26", capacity=1, time_slots=["MON_10"])
    db_offering2 = CourseOfferingDB(id="off2", course_id="MATH101", term_id="FA26", capacity=10, time_slots=["MON_10"])
    db_session.add_all([db_course, db_course2, db_offering, db_offering2])
    db_session.commit()

    repo = AcademicsRepository(db_session)
    service = CourseRegistrationService(repo, MockTranscriptService())

    # Register first successfully
    req1 = service.register_student("stu1", "off1")
    assert req1.status == RegistrationStatus.REGISTERED

    # Try to register for conflicting time slot
    req2 = service.register_student("stu1", "off2")
    assert req2.status == RegistrationStatus.REJECTED
    assert req2.rejection_reason == "TIMETABLE_CONFLICT"

    # Try to register another student when capacity is 1
    req3 = service.register_student("stu2", "off1")
    assert req3.status == RegistrationStatus.REJECTED
    assert req3.rejection_reason == "COURSE_FULL"
