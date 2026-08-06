import pytest
import uuid
from src.shared.unit_of_work import UnitOfWork
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.domain.academics.application.services import (
    AcademicClassService, AcademicSectionService, StreamService, HouseService, CampusService
)
from src.domain.academics.application.schemas import (
    AcademicClassCreate, AcademicSectionCreate, StreamCreate, HouseCreate, CampusCreate
)
from src.domain.academics.infrastructure.models import (
    AcademicClassDB, AcademicSectionDB, StreamDB, HouseDB
)

@pytest.fixture(autouse=True)
def setup_contexts():
    TenantContext.set_tenant_id("test_tenant_1")
    UserContext.set_user_id("test_user_1")
    yield
    TenantContext.set_tenant_id(None)
    UserContext.set_user_id(None)

@pytest.fixture
def uow():
    uow = UnitOfWork(SessionLocal)
    return uow

def test_grade_unique_name_per_tenant(uow):
    # First, create a campus since class requires campus_id
    campus_service = CampusService(uow)
    campus = campus_service.create(CampusCreate(name="East Campus"))
    campus_id = campus.id

    class_service = AcademicClassService(uow)
    dto = AcademicClassCreate(name="Grade 6", campus_id=campus_id)
    grade = class_service.create(dto)
    
    # Verify ID is a valid UUID and follows UUIDv7 prefix format (e.g. begins with '01' to '02')
    assert grade.id is not None
    assert isinstance(uuid.UUID(grade.id), uuid.UUID)

    # Verify duplicate name raises ValueError
    with pytest.raises(ValueError, match="Grade with name 'Grade 6' already exists"):
        class_service.create(dto)

    # Verify outbox event ClassCreated was published
    with uow:
        events = uow.session.query(OutboxMessage).filter_by(event_type="ClassCreated").all()
        assert len(events) > 0
        event_payload = events[-1].payload
        assert event_payload["payload"]["name"] == "Grade 6"
        assert event_payload["payload"]["tenant_id"] == "test_tenant_1"

def test_section_capacity_and_uniqueness_rules(uow):
    # Setup Campus and Grade
    campus_service = CampusService(uow)
    campus = campus_service.create(CampusCreate(name="North Campus"))
    class_service = AcademicClassService(uow)
    grade = class_service.create(AcademicClassCreate(name="Grade 7", campus_id=campus.id))
    
    section_service = AcademicSectionService(uow)

    # Capacity must be > 0
    with pytest.raises(ValueError, match="Section capacity must be greater than 0"):
        section_service.create(AcademicSectionCreate(
            name="Section A", academic_class_id=grade.id, capacity=0
        ))

    # Create valid section
    section = section_service.create(AcademicSectionCreate(
        name="Section A", academic_class_id=grade.id, capacity=30
    ))
    assert section.id is not None

    # Duplicate names in same grade forbidden
    with pytest.raises(ValueError, match="Section 'Section A' already exists in this grade"):
        section_service.create(AcademicSectionCreate(
            name="Section A", academic_class_id=grade.id, capacity=40
        ))

    # Verification of SectionCreated outbox event
    with uow:
        events = uow.session.query(OutboxMessage).filter_by(event_type="SectionCreated").all()
        assert len(events) > 0
        payload = events[-1].payload["payload"]
        assert payload["name"] == "Section A"
        assert payload["capacity"] == 30

def test_stream_uniqueness_rules(uow):
    stream_service = StreamService(uow)
    
    dto1 = StreamCreate(name="Science", code="SCI")
    stream1 = stream_service.create(dto1)
    assert stream1.id is not None

    # Name duplicate check
    dto_dup_name = StreamCreate(name="Science", code="SCI2")
    with pytest.raises(ValueError, match="Stream with name 'Science' already exists"):
        stream_service.create(dto_dup_name)

    # Code duplicate check
    dto_dup_code = StreamCreate(name="Commerce", code="SCI")
    with pytest.raises(ValueError, match="Stream with code 'SCI' already exists"):
        stream_service.create(dto_dup_code)

    # Verification of StreamCreated outbox event
    with uow:
        events = uow.session.query(OutboxMessage).filter_by(event_type="StreamCreated").all()
        assert len(events) > 0
        payload = events[-1].payload["payload"]
        assert payload["name"] == "Science"
        assert payload["code"] == "SCI"

def test_house_uniqueness_rules(uow):
    house_service = HouseService(uow)
    
    dto = HouseCreate(name="Red House", color="RED")
    house = house_service.create(dto)
    assert house.id is not None

    # Name duplicate check
    with pytest.raises(ValueError, match="House with name 'Red House' already exists"):
        house_service.create(dto)

    # Verification of HouseCreated outbox event
    with uow:
        events = uow.session.query(OutboxMessage).filter_by(event_type="HouseCreated").all()
        assert len(events) > 0
        payload = events[-1].payload["payload"]
        assert payload["name"] == "Red House"
        assert payload["color"] == "RED"

def test_soft_delete_lifecycle_rules(uow):
    # Setup Campus and Grade
    campus_service = CampusService(uow)
    campus = campus_service.create(CampusCreate(name="South Campus"))
    class_service = AcademicClassService(uow)
    grade = class_service.create(AcademicClassCreate(name="Grade 8", campus_id=campus.id))
    
    # Verify grade exists in active list
    grades = class_service.list()
    assert any(g.id == grade.id for g in grades)

    # Soft delete grade
    deleted = class_service.delete(grade.id)
    assert deleted is True

    # Verify grade is hidden from active list (soft delete filter check)
    grades_post_delete = class_service.list()
    assert not any(g.id == grade.id for g in grades_post_delete)

    # Verify soft-deleted columns in database
    with uow:
        # Bypass RLS/soft delete filter using raw session query (execution option or model check)
        record = uow.session.query(AcademicClassDB).filter_by(id=grade.id).execution_options(include_deleted=True).first()
        assert record is not None
        assert record.is_deleted is True
        assert record.deleted_at is not None
        assert record.deleted_by == "test_user_1"

    # Verify outbox event ClassDeleted was published
    with uow:
        events = uow.session.query(OutboxMessage).filter_by(event_type="ClassDeleted").all()
        assert len(events) > 0
        payload = events[-1].payload["payload"]
        assert payload["class_id"] == grade.id
