from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from src.shared.auth.dependencies import require_auth, require_role
from src.shared.unit_of_work import UnitOfWork
from src.domain.academics.application.schemas import (
    AcademicYearCreate, AcademicYearUpdate, AcademicYearResponse,
    AcademicSessionCreate, AcademicSessionUpdate, AcademicSessionResponse,
    CampusCreate, CampusUpdate, CampusResponse,
    AcademicClassCreate, AcademicClassUpdate, AcademicClassResponse,
    AcademicSectionCreate, AcademicSectionUpdate, AcademicSectionResponse,
    SubjectCreate, SubjectUpdate, SubjectResponse,
    ClassTeacherAssignmentCreate, ClassTeacherAssignmentRelieve, ClassTeacherAssignmentResponse,
    SubjectTeacherAssignmentCreate, SubjectTeacherAssignmentRelieve, SubjectTeacherAssignmentResponse,
    TeacherWorkloadCreate, TeacherWorkloadResponse,
    TeacherAvailabilityCreate, TeacherAvailabilityResponse
)
from src.domain.academics.application.services import (
    AcademicYearService, AcademicSessionService, CampusService,
    AcademicClassService, AcademicSectionService, SubjectService,
    ClassTeacherAssignmentService, SubjectTeacherAssignmentService,
    TeacherWorkloadService, TeacherTimelineService, TeacherAssignmentSearchService,
    TeacherAvailabilityService
)

from src.shared.auth.tenant import TenantContext

router = APIRouter(prefix="/api/v1/academics", tags=["academics"])

def get_uow():
    return UnitOfWork()

def get_tenant_context(claims: dict = Depends(require_auth)):
    tenant_id = claims.get("tenant_id", "default")
    TenantContext.set_tenant_id(tenant_id)
    return claims

# Academic Year
def get_academicyear_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> AcademicYearService:
    return AcademicYearService(uow)

@router.post("/academicyears", response_model=AcademicYearResponse, status_code=status.HTTP_201_CREATED)
def create_academicyear(
    dto: AcademicYearCreate, 
    service: AcademicYearService = Depends(get_academicyear_service),
    claims: dict = Depends(require_role("admin"))
):
    return service.create(dto)

@router.get("/academicyears", response_model=List[AcademicYearResponse])
def list_academicyears(
    skip: int = 0, limit: int = 100,
    service: AcademicYearService = Depends(get_academicyear_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/academicyears/{id}", response_model=AcademicYearResponse)
def get_academicyear(
    id: str,
    service: AcademicYearService = Depends(get_academicyear_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/academicyears/{id}", response_model=AcademicYearResponse)
def update_academicyear(
    id: str,
    dto: AcademicYearUpdate,
    service: AcademicYearService = Depends(get_academicyear_service),
    claims: dict = Depends(require_role("admin"))
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/academicyears/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_academicyear(
    id: str,
    service: AcademicYearService = Depends(get_academicyear_service),
    claims: dict = Depends(require_role("admin"))
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")


# Academic Session
def get_academicsession_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> AcademicSessionService:
    return AcademicSessionService(uow)

@router.post("/academicsessions", response_model=AcademicSessionResponse, status_code=status.HTTP_201_CREATED)
def create_academicsession(
    dto: AcademicSessionCreate, 
    service: AcademicSessionService = Depends(get_academicsession_service),
    claims: dict = Depends(require_role("admin"))
):
    return service.create(dto)

@router.get("/academicsessions", response_model=List[AcademicSessionResponse])
def list_academicsessions(
    skip: int = 0, limit: int = 100,
    service: AcademicSessionService = Depends(get_academicsession_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/academicsessions/{id}", response_model=AcademicSessionResponse)
def get_academicsession(
    id: str,
    service: AcademicSessionService = Depends(get_academicsession_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/academicsessions/{id}", response_model=AcademicSessionResponse)
def update_academicsession(
    id: str,
    dto: AcademicSessionUpdate,
    service: AcademicSessionService = Depends(get_academicsession_service),
    claims: dict = Depends(require_role("admin"))
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/academicsessions/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_academicsession(
    id: str,
    service: AcademicSessionService = Depends(get_academicsession_service),
    claims: dict = Depends(require_role("admin"))
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")


# Campus
def get_campus_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> CampusService:
    return CampusService(uow)

@router.post("/campuses", response_model=CampusResponse, status_code=status.HTTP_201_CREATED)
def create_campus(
    dto: CampusCreate, 
    service: CampusService = Depends(get_campus_service),
    claims: dict = Depends(require_role("admin"))
):
    return service.create(dto)

@router.get("/campuses", response_model=List[CampusResponse])
def list_campuses(
    skip: int = 0, limit: int = 100,
    service: CampusService = Depends(get_campus_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/campuses/{id}", response_model=CampusResponse)
def get_campus(
    id: str,
    service: CampusService = Depends(get_campus_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/campuses/{id}", response_model=CampusResponse)
def update_campus(
    id: str,
    dto: CampusUpdate,
    service: CampusService = Depends(get_campus_service),
    claims: dict = Depends(require_role("admin"))
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/campuses/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_campus(
    id: str,
    service: CampusService = Depends(get_campus_service),
    claims: dict = Depends(require_role("admin"))
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")


# Academic Class
def get_academicclass_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> AcademicClassService:
    return AcademicClassService(uow)

@router.post("/academicclasses", response_model=AcademicClassResponse, status_code=status.HTTP_201_CREATED)
def create_academicclass(
    dto: AcademicClassCreate, 
    service: AcademicClassService = Depends(get_academicclass_service),
    claims: dict = Depends(require_role("admin"))
):
    return service.create(dto)

@router.get("/academicclasses", response_model=List[AcademicClassResponse])
def list_academicclasses(
    skip: int = 0, limit: int = 100,
    service: AcademicClassService = Depends(get_academicclass_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/academicclasses/{id}", response_model=AcademicClassResponse)
def get_academicclass(
    id: str,
    service: AcademicClassService = Depends(get_academicclass_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/academicclasses/{id}", response_model=AcademicClassResponse)
def update_academicclass(
    id: str,
    dto: AcademicClassUpdate,
    service: AcademicClassService = Depends(get_academicclass_service),
    claims: dict = Depends(require_role("admin"))
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/academicclasses/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_academicclass(
    id: str,
    service: AcademicClassService = Depends(get_academicclass_service),
    claims: dict = Depends(require_role("admin"))
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")


# Academic Section
def get_academicsection_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> AcademicSectionService:
    return AcademicSectionService(uow)

@router.post("/academicsections", response_model=AcademicSectionResponse, status_code=status.HTTP_201_CREATED)
def create_academicsection(
    dto: AcademicSectionCreate, 
    service: AcademicSectionService = Depends(get_academicsection_service),
    claims: dict = Depends(require_role("admin"))
):
    return service.create(dto)

@router.get("/academicsections", response_model=List[AcademicSectionResponse])
def list_academicsections(
    skip: int = 0, limit: int = 100,
    service: AcademicSectionService = Depends(get_academicsection_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/academicsections/{id}", response_model=AcademicSectionResponse)
def get_academicsection(
    id: str,
    service: AcademicSectionService = Depends(get_academicsection_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/academicsections/{id}", response_model=AcademicSectionResponse)
def update_academicsection(
    id: str,
    dto: AcademicSectionUpdate,
    service: AcademicSectionService = Depends(get_academicsection_service),
    claims: dict = Depends(require_role("admin"))
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/academicsections/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_academicsection(
    id: str,
    service: AcademicSectionService = Depends(get_academicsection_service),
    claims: dict = Depends(require_role("admin"))
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")


# Subject
def get_subject_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> SubjectService:
    return SubjectService(uow)

@router.post("/subjects", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
def create_subject(
    dto: SubjectCreate, 
    service: SubjectService = Depends(get_subject_service),
    claims: dict = Depends(require_role("admin"))
):
    return service.create(dto)

@router.get("/subjects", response_model=List[SubjectResponse])
def list_subjects(
    skip: int = 0, limit: int = 100,
    service: SubjectService = Depends(get_subject_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/subjects/{id}", response_model=SubjectResponse)
def get_subject(
    id: str,
    service: SubjectService = Depends(get_subject_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/subjects/{id}", response_model=SubjectResponse)
def update_subject(
    id: str,
    dto: SubjectUpdate,
    service: SubjectService = Depends(get_subject_service),
    claims: dict = Depends(require_role("admin"))
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/subjects/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(
    id: str,
    service: SubjectService = Depends(get_subject_service),
    claims: dict = Depends(require_role("admin"))
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")


# ── Teacher Assignments ──────────────────────────────────────────────────

@router.post("/class-teachers", response_model=ClassTeacherAssignmentResponse, status_code=status.HTTP_201_CREATED)
def assign_class_teacher(
    dto: ClassTeacherAssignmentCreate,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        return ClassTeacherAssignmentService(uow).assign(dto)
    except ValueError as e:
        status_code = 409 if "CONCURRENCY_ERROR" in str(e) else 400
        detail = "Concurrency conflict: record has been updated" if "CONCURRENCY_ERROR" in str(e) else str(e)
        raise HTTPException(status_code=status_code, detail=detail)

@router.get("/class-teachers/{id}", response_model=ClassTeacherAssignmentResponse)
def get_class_teacher(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        res = ClassTeacherAssignmentService(uow).get(id)
        if not res:
            raise HTTPException(status_code=404, detail="Not found")
        return res
    except ValueError as e:
        raise HTTPException(status_code=404 if "not found" in str(e).lower() else 400, detail=str(e))

@router.post("/class-teachers/relieve", response_model=ClassTeacherAssignmentResponse)
def relieve_class_teacher(
    dto: ClassTeacherAssignmentRelieve,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        return ClassTeacherAssignmentService(uow).relieve(dto)
    except ValueError as e:
        status_code = 409 if "CONCURRENCY_ERROR" in str(e) else 400
        detail = "Concurrency conflict: record has been updated" if "CONCURRENCY_ERROR" in str(e) else str(e)
        raise HTTPException(status_code=status_code, detail=detail)

@router.post("/subject-teachers", response_model=SubjectTeacherAssignmentResponse, status_code=status.HTTP_201_CREATED)
def assign_subject_teacher(
    dto: SubjectTeacherAssignmentCreate,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        return SubjectTeacherAssignmentService(uow).assign(dto)
    except ValueError as e:
        status_code = 409 if "CONCURRENCY_ERROR" in str(e) else 400
        detail = "Concurrency conflict: record has been updated" if "CONCURRENCY_ERROR" in str(e) else str(e)
        raise HTTPException(status_code=status_code, detail=detail)

@router.get("/subject-teachers/{id}", response_model=SubjectTeacherAssignmentResponse)
def get_subject_teacher(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        res = SubjectTeacherAssignmentService(uow).get(id)
        if not res:
            raise HTTPException(status_code=404, detail="Not found")
        return res
    except ValueError as e:
        raise HTTPException(status_code=404 if "not found" in str(e).lower() else 400, detail=str(e))

@router.post("/subject-teachers/relieve", response_model=SubjectTeacherAssignmentResponse)
def relieve_subject_teacher(
    dto: SubjectTeacherAssignmentRelieve,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        return SubjectTeacherAssignmentService(uow).relieve(dto)
    except ValueError as e:
        status_code = 409 if "CONCURRENCY_ERROR" in str(e) else 400
        detail = "Concurrency conflict: record has been updated" if "CONCURRENCY_ERROR" in str(e) else str(e)
        raise HTTPException(status_code=status_code, detail=detail)

@router.post("/subject-teachers/{id}/restore", response_model=SubjectTeacherAssignmentResponse)
def restore_substituted_teacher(
    id: str,
    version: int = 1,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        return SubjectTeacherAssignmentService(uow).restore_substituted_teacher(id, version=version)
    except ValueError as e:
        status_code = 409 if "CONCURRENCY_ERROR" in str(e) else 400
        detail = "Concurrency conflict: record has been updated" if "CONCURRENCY_ERROR" in str(e) else str(e)
        raise HTTPException(status_code=status_code, detail=detail)

@router.post("/teachers/workload", response_model=TeacherWorkloadResponse, status_code=status.HTTP_201_CREATED)
def set_teacher_workload(
    dto: TeacherWorkloadCreate,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        return TeacherWorkloadService(uow).initialize(dto)
    except ValueError as e:
        status_code = 409 if "CONCURRENCY_ERROR" in str(e) else 400
        detail = "Concurrency conflict: record has been updated" if "CONCURRENCY_ERROR" in str(e) else str(e)
        raise HTTPException(status_code=status_code, detail=detail)

@router.put("/teachers/workload/{teacher_id}/{academic_year_id}", response_model=TeacherWorkloadResponse)
def update_teacher_workload(
    teacher_id: str,
    academic_year_id: str,
    max_weekly_periods: int,
    version: int = 1,
    workload_category: str = "TEACHING_PERIODS",
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        return TeacherWorkloadService(uow).update_workload_cap(
            teacher_id, academic_year_id, max_weekly_periods, version, workload_category
        )
    except ValueError as e:
        status_code = 409 if "CONCURRENCY_ERROR" in str(e) else 400
        detail = "Concurrency conflict: record has been updated" if "CONCURRENCY_ERROR" in str(e) else str(e)
        raise HTTPException(status_code=status_code, detail=detail)

@router.get("/teachers/workload/{teacher_id}", response_model=TeacherWorkloadResponse)
def get_teacher_workload(
    teacher_id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        res = TeacherWorkloadService(uow).get_by_teacher(teacher_id)
        if not res:
            raise HTTPException(status_code=404, detail="Not found")
        return res
    except ValueError as e:
        raise HTTPException(status_code=404 if "not found" in str(e).lower() else 400, detail=str(e))

@router.post("/teachers/availability", response_model=TeacherAvailabilityResponse)
def set_teacher_availability(
    dto: TeacherAvailabilityCreate,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    try:
        return TeacherAvailabilityService(uow).set_availability(dto)
    except ValueError as e:
        status_code = 409 if "CONCURRENCY_ERROR" in str(e) else 400
        detail = "Concurrency conflict: record has been updated" if "CONCURRENCY_ERROR" in str(e) else str(e)
        raise HTTPException(status_code=status_code, detail=detail)


@router.get("/teachers/assignments/search")
def search_teacher_assignments(
    teacher_id: Optional[str] = None,
    section_id: Optional[str] = None,
    subject_id: Optional[str] = None,
    academic_year_id: Optional[str] = None,
    status: Optional[str] = None,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    return TeacherAssignmentSearchService(uow).search_assignments(
        teacher_id=teacher_id, section_id=section_id, subject_id=subject_id,
        academic_year_id=academic_year_id, status=status
    )

@router.get("/teachers/analytics/dashboard")
def get_teacher_analytics_dashboard(
    academic_year_id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    return TeacherAssignmentSearchService(uow).get_analytics_dashboard(academic_year_id)

@router.get("/teachers/{teacher_id}/timeline")
def get_teacher_timeline(
    teacher_id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_tenant_context)
):
    return TeacherTimelineService(uow).get_timeline(teacher_id)





