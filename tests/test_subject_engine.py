import pytest
import uuid
from src.shared.unit_of_work import UnitOfWork
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.domain.academics.application.services import (
    SubjectService, SubjectGroupService, ElectiveGroupService,
    SectionSubjectService, SubjectPrerequisiteService,
    CurriculumService, CurriculumVersionService, CurriculumSubjectService,
    CampusService, AcademicClassService, AcademicSectionService, AcademicYearService
)
from src.domain.academics.application.schemas import (
    SubjectCreate, SubjectGroupCreate, ElectiveGroupCreate,
    SectionSubjectCreate, SubjectPrerequisiteCreate,
    CurriculumCreate, CurriculumVersionCreate, CurriculumVersionUpdate,
    CurriculumSubjectCreate, CampusCreate, AcademicClassCreate,
    AcademicSectionCreate, AcademicYearCreate
)

@pytest.fixture(autouse=True)
def setup_contexts():
    TenantContext.set_tenant_id("test_tenant_2")
    UserContext.set_user_id("test_user_2")
    yield
    TenantContext.set_tenant_id(None)
    UserContext.set_user_id(None)

@pytest.fixture
def uow():
    return UnitOfWork(SessionLocal)

def test_subject_uniqueness_name_and_code(uow):
    svc = SubjectService(uow)
    dto = SubjectCreate(name="Algebra", code="MTH101", description="Intro to Algebra")
    sub1 = svc.create(dto)
    assert sub1.id is not None

    # Code duplicate check
    dto_dup_code = SubjectCreate(name="Geometry", code="MTH101", description="Geometry")
    with pytest.raises(ValueError, match="Subject with code 'MTH101' already exists"):
        svc.create(dto_dup_code)

    # Name duplicate check
    dto_dup_name = SubjectCreate(name="Algebra", code="MTH102", description="Algebra II")
    with pytest.raises(ValueError, match="Subject with name 'Algebra' already exists"):
        svc.create(dto_dup_name)

def test_cyclic_prerequisites_rejected(uow):
    svc = SubjectService(uow)
    prereq_svc = SubjectPrerequisiteService(uow)

    subA = svc.create(SubjectCreate(name="Subject A", code="A01"))
    subB = svc.create(SubjectCreate(name="Subject B", code="B01"))
    subC = svc.create(SubjectCreate(name="Subject C", code="C01"))

    # B requires A
    prereq_svc.create(SubjectPrerequisiteCreate(subject_id=subB.id, prerequisite_id=subA.id))

    # C requires B
    prereq_svc.create(SubjectPrerequisiteCreate(subject_id=subC.id, prerequisite_id=subB.id))

    # A requires C (creates a cycle: A -> C -> B -> A)
    with pytest.raises(ValueError, match="Cyclic prerequisite dependency detected"):
        prereq_svc.create(SubjectPrerequisiteCreate(subject_id=subA.id, prerequisite_id=subC.id))

    # Self prerequisite check
    with pytest.raises(ValueError, match="A subject cannot be its own prerequisite"):
        prereq_svc.create(SubjectPrerequisiteCreate(subject_id=subA.id, prerequisite_id=subA.id))

def test_duplicate_subject_assignments_in_section_forbidden(uow):
    # Setup campus, class, section, and subject
    campus = CampusService(uow).create(CampusCreate(name="West Campus"))
    grade = AcademicClassService(uow).create(AcademicClassCreate(name="Grade 9", campus_id=campus.id))
    sec = AcademicSectionService(uow).create(AcademicSectionCreate(name="Section X", academic_class_id=grade.id, capacity=25))
    
    sub = SubjectService(uow).create(SubjectCreate(name="Physics", code="PHY01"))
    
    sec_sub_svc = SectionSubjectService(uow)

    # Assign
    mapping = sec_sub_svc.create(SectionSubjectCreate(section_id=sec.id, subject_id=sub.id))
    assert mapping.id is not None

    # Duplicate assignment check
    with pytest.raises(ValueError, match="Subject is already assigned to this section"):
        sec_sub_svc.create(SectionSubjectCreate(section_id=sec.id, subject_id=sub.id))

    # Check outbox event
    with uow:
        events = uow.session.query(OutboxMessage).filter_by(event_type="SectionSubjectAssigned").all()
        assert len(events) > 0
        payload = events[-1].payload["payload"]
        assert payload["section_id"] == sec.id
        assert payload["subject_id"] == sub.id

def test_curriculum_version_sequence_and_published_exclusivity(uow):
    # Setup
    campus = CampusService(uow).create(CampusCreate(name="South Campus"))
    grade = AcademicClassService(uow).create(AcademicClassCreate(name="Grade 10", campus_id=campus.id))
    year = AcademicYearService(uow).create(AcademicYearCreate(name="2026-2027", start_date="2026-01-01", end_date="2026-12-31"))

    curr_svc = CurriculumService(uow)
    curr = curr_svc.create(CurriculumCreate(name="Syllabus 2026", grade_id=grade.id, academic_year_id=year.id))
    
    ver_svc = CurriculumVersionService(uow)

    # Create first version
    v1 = ver_svc.create(CurriculumVersionCreate(curriculum_id=curr.id))
    assert v1.version_number == 1
    assert v1.status == "DRAFT"

    # Create second version
    v2 = ver_svc.create(CurriculumVersionCreate(curriculum_id=curr.id))
    assert v2.version_number == 2
    assert v2.status == "DRAFT"

    # Publish Version 1
    v1_published = ver_svc.update_status(v1.id, CurriculumVersionUpdate(status="PUBLISHED"))
    assert v1_published.status == "PUBLISHED"
    assert v1_published.published_at is not None

    # Publish Version 2 (which should archive Version 1)
    v2_published = ver_svc.update_status(v2.id, CurriculumVersionUpdate(status="PUBLISHED"))
    assert v2_published.status == "PUBLISHED"

    # Get Version 1 and verify status is updated to ARCHIVED
    v1_archived = ver_svc.get(v1.id)
    assert v1_archived.status == "ARCHIVED"

def test_elective_group_limits(uow):
    svc = ElectiveGroupService(uow)

    # Min selections cannot exceed max selections
    with pytest.raises(ValueError, match="Minimum selections cannot exceed maximum selections"):
        svc.create(ElectiveGroupCreate(name="Languages Elective", min_selections=2, max_selections=1))

    # Valid
    group = svc.create(ElectiveGroupCreate(name="Languages Elective", min_selections=1, max_selections=2))
    assert group.id is not None
