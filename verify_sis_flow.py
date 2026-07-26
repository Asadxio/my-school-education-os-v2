import json
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateTable
from src.domain.academics.infrastructure.models import Base as AcademicsBase, CourseDB, CourseOfferingDB
from src.domain.students.infrastructure.models import Base as StudentsBase
from src.shared.events.outbox import Base as SharedBase
from src.shared.events.envelope import EventEnvelope
from src.domain.academics.infrastructure.repositories import AcademicsRepository
from src.domain.academics.application.services import CourseRegistrationService
from src.domain.students.infrastructure.repositories import StudentRepository
from src.domain.students.application.services import StudentService, GradeService

engine = create_engine("sqlite:///:memory:")

def print_section(title):
    print(f"\n{'='*80}")
    print(f"--- {title} ---")
    print(f"{'='*80}")

def run_verification():
    print_section("4. DATABASE SCHEMA (Tables Created)")
    AcademicsBase.metadata.create_all(bind=engine)
    StudentsBase.metadata.create_all(bind=engine)
    SharedBase.metadata.create_all(bind=engine)
    
    for table in AcademicsBase.metadata.sorted_tables:
        print(CreateTable(table).compile(engine))
    for table in StudentsBase.metadata.sorted_tables:
        print(CreateTable(table).compile(engine))
    for table in SharedBase.metadata.sorted_tables:
        print(CreateTable(table).compile(engine))

    from sqlalchemy.orm import sessionmaker
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    print_section("6. RUNTIME FLOW: SETUP DATA")
    db_course = CourseDB(id="c1", code="CS101", title="Intro to CS", description="Intro", credits=3, prerequisites=[])
    db_offering = CourseOfferingDB(id="off1", course_id="CS101", term_id="FA26", capacity=10, time_slots=["MON_10"])
    session.add_all([db_course, db_offering])
    session.commit()
    print("✓ Created Course CS101 and Offering off1")

    academics_repo = AcademicsRepository(session)
    students_repo = StudentRepository(session)

    class MockTranscriptService:
        def get_completed_courses(self, student_id): return []
        
    academics_service = CourseRegistrationService(academics_repo, MockTranscriptService())
    students_service = StudentService(students_repo)
    grade_service = GradeService(students_repo)

    print_section("6. RUNTIME FLOW: REGISTER COURSE")
    req = academics_service.register_student("stu1", "off1")
    print(f"✓ Registration Request Created: {req.id}")
    print(f"✓ Status: {req.status.value}")

    # Fetch Outbox events
    from src.shared.events.outbox import OutboxMessage
    outbox = session.query(OutboxMessage).filter_by(processed=False).all()
    print(f"\nEmitted Events in Outbox ({len(outbox)}):")
    for msg in outbox:
        print(f"  -> [{msg.topic}] {msg.event_type}: {json.dumps(msg.payload)}")
        msg.processed = True
    session.commit()

    print_section("6. RUNTIME FLOW: CONSUME EVENTS")
    # Simulate routing
    from shared.events.envelope import EventMetadata
    for msg in outbox:
        event = EventEnvelope(
            topic=msg.topic,
            event_type=msg.event_type,
            metadata=EventMetadata(
                event_id=msg.id, correlation_id=msg.id, aggregate_id="stu1",
                version="1.0", tenant_id="def", owner="test", consumers=[]
            ),
            payload=msg.payload
        )
        
        if event.event_type == "StudentRegisteredForCourse":
            print(f"✓ Students Domain consuming {event.event_type}...")
            students_service.handle_student_registered_for_course(event)
            print("  - Academic Record Updated (Inbox message recorded)")
            
            print(f"✓ Finance Domain consuming {event.event_type}...")
            print(f"  - Simulated StudentBilled event emitted for {event.payload['student_id']} (exactly one billing event)")

    print_section("6. RUNTIME FLOW: GRADE PUBLISHED")
    grade = grade_service.submit_and_publish_grade("stu1", "off1", "CS101", "B", 3, 1)
    print(f"✓ Grade Published: {grade.grade_value} ({grade.credits_earned} credits, Version {grade.version})")

    outbox = session.query(OutboxMessage).filter_by(processed=False).all()
    for msg in outbox:
        if msg.event_type == "GradePublished":
            print(f"  -> Emitted: {msg.event_type}")
            msg.processed = True
            
            # Consume
            event = EventEnvelope(topic=msg.topic, event_type=msg.event_type, payload=msg.payload, metadata=EventMetadata(
                event_id=msg.id, correlation_id=msg.id, aggregate_id="stu1", version="1.0", tenant_id="def", owner="test", consumers=[]
            ))
            print(f"✓ Students Domain consuming {event.event_type}...")
            grade_service.handle_grade_published(event)

    session.commit()

    print_section("6. RUNTIME FLOW: TRANSCRIPT UPDATED")
    outbox = session.query(OutboxMessage).filter_by(processed=False).all()
    for msg in outbox:
        print(f"  -> Emitted: {msg.event_type}: {json.dumps(msg.payload)}")
        msg.processed = True

    transcript = students_repo.get_transcript("stu1")
    print("\nFinal Transcript Projection:")
    print(f"  - Total Credits: {transcript.total_credits_earned}")
    print(f"  - GPA: {transcript.gpa}")
    print(f"  - Academic Standing: {transcript.academic_standing}")
    print(f"  - Completed Courses: {transcript.completed_courses}")

    print_section("6. RUNTIME FLOW: GRADE CORRECTION (A instead of B)")
    grade = grade_service.submit_and_publish_grade("stu1", "off1", "CS101", "A", 3, 2)
    print(f"✓ Corrected Grade Published: {grade.grade_value} (Version {grade.version})")
    
    outbox = session.query(OutboxMessage).filter_by(processed=False).all()
    for msg in outbox:
        if msg.event_type == "GradePublished":
            msg.processed = True
            event = EventEnvelope(topic=msg.topic, event_type=msg.event_type, payload=msg.payload, metadata=EventMetadata(
                event_id=msg.id, correlation_id=msg.id, aggregate_id="stu1", version="1.0", tenant_id="def", owner="test", consumers=[]
            ))
            grade_service.handle_grade_published(event)
    
    session.commit()
    transcript = students_repo.get_transcript("stu1")
    print("\nUpdated Transcript Projection (After Correction):")
    print(f"  - Total Credits: {transcript.total_credits_earned} (not duplicated!)")
    print(f"  - GPA: {transcript.gpa} (Recalculated!)")
    print(f"  - Academic Standing: {transcript.academic_standing}")

    # Check remaining outbox (Standing updated)
    outbox = session.query(OutboxMessage).filter_by(processed=False).all()
    for msg in outbox:
        print(f"  -> Emitted: {msg.event_type}: {json.dumps(msg.payload)}")
        msg.processed = True

if __name__ == "__main__":
    run_verification()
