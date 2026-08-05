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
    SubjectCreate, SubjectUpdate, SubjectResponse
)
from src.domain.academics.application.services import (
    AcademicYearService, AcademicSessionService, CampusService,
    AcademicClassService, AcademicSectionService, SubjectService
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
