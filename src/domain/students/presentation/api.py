from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext
from src.shared.unit_of_work import UnitOfWork
from src.domain.students.application.schemas import (
    StudentCreate, StudentUpdate, StudentResponse, 
    GuardianCreate, GuardianUpdate, GuardianResponse, 
    StudentDocumentCreate, StudentDocumentUpdate, StudentDocumentResponse,
    GuardianStudentCreate, GuardianStudentResponse,
    EmergencyContactCreate, EmergencyContactResponse,
    BulkArchiveRequest, BulkRestoreRequest, BulkClassTransferRequest, BulkPromoteRequest,
    StudentAddressCreate, StudentAddressResponse, StudentTimelineResponse,
    StudentDisciplineCreate, StudentDisciplineResponse, StudentExtracurricularCreate,
    StudentExtracurricularResponse, StudentTransferCreate, StudentTransferResponse
)
from src.domain.students.application.services import StudentService, GuardianService, StudentDocumentService

router = APIRouter(prefix="/api/v1", tags=["students"])

def get_uow():
    return UnitOfWork()

def get_tenant_context(claims: dict = Depends(require_auth)):
    tenant_id = claims.get("tenant_id", "default_tenant")
    TenantContext.set_tenant_id(tenant_id)
    return claims

def get_student_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> StudentService:
    return StudentService(uow)

# ----------------- Students -----------------

@router.post("/students", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
def create_student(
    dto: StudentCreate, 
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.create(dto)

@router.get("/students", response_model=List[StudentResponse])
def list_students(
    skip: int = 0, limit: int = 100,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/students/search", response_model=dict)
def search_students(
    q: Optional[str] = None,
    status: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    skip: int = 0,
    limit: int = 100,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_auth),
):
    items, total = service.search(
        q=q, status=status, sort_by=sort_by,
        sort_order=sort_order, skip=skip, limit=limit
    )
    return {"items": items, "total": total, "skip": skip, "limit": limit, "has_more": (skip + limit) < total}

@router.get("/students/{id}", response_model=StudentResponse)
def get_student(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

@router.patch("/students/{id}", response_model=StudentResponse)
def update_student(
    id: str,
    dto: StudentUpdate,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

@router.delete("/students/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin"]))
):
    if not service.delete(id):
        raise HTTPException(status_code=404, detail="Student not found")

# Bulk Operations

@router.post("/students/bulk/archive", response_model=List[StudentResponse])
def bulk_archive_students(
    dto: BulkArchiveRequest,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.bulk_archive(dto.student_ids)

@router.post("/students/bulk/restore", response_model=List[StudentResponse])
def bulk_restore_students(
    dto: BulkRestoreRequest,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.bulk_restore(dto.student_ids)

@router.post("/students/bulk/transfer", response_model=List[StudentResponse])
def bulk_transfer_students(
    dto: BulkClassTransferRequest,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.bulk_transfer_class(dto.student_ids, dto.target_section_id)

@router.post("/students/bulk/promote", response_model=List[StudentResponse])
def bulk_promote_students(
    dto: BulkPromoteRequest,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.bulk_promote(dto.student_ids, dto.target_section_id, academic_year=dto.academic_year)

# Student Lifecycle Operations

@router.post("/students/{id}/archive", response_model=StudentResponse)
def archive_student(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.archive(id)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

@router.post("/students/{id}/restore", response_model=StudentResponse)
def restore_student(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.restore(id)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

@router.post("/students/{id}/transfer_class", response_model=StudentResponse)
def transfer_student_class(
    id: str,
    target_section_id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.transfer_class(id, target_section_id)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

@router.post("/students/{id}/promote", response_model=StudentResponse)
def promote_student(
    id: str,
    target_section_id: str,
    academic_year: Optional[str] = None,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.promote(id, target_section_id, academic_year=academic_year)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

@router.post("/students/{id}/graduate", response_model=StudentResponse)
def graduate_student(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.graduate(id)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

@router.post("/students/{id}/suspend", response_model=StudentResponse)
def suspend_student(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.suspend(id)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

@router.post("/students/{id}/reactivate", response_model=StudentResponse)
def reactivate_student(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.reactivate(id)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

# ----------------- Student Address operations -----------------

@router.post("/students/{id}/addresses", response_model=StudentAddressResponse)
def add_student_address(
    id: str,
    dto: StudentAddressCreate,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.add_address(id, dto)

@router.get("/students/{id}/addresses", response_model=List[StudentAddressResponse])
def get_student_addresses(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_auth)
):
    return service.get_addresses(id)

# ----------------- Student Promotions and Transfers -----------------

@router.post("/students/{id}/promote/rollback", response_model=StudentResponse)
def rollback_student_promotion(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.rollback_promotion(id)
    if not result:
        raise HTTPException(status_code=400, detail="Rollback failed")
    return result

@router.post("/students/{id}/transfer", response_model=StudentTransferResponse)
def transfer_student_campus(
    id: str,
    dto: StudentTransferCreate,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    try:
        return service.transfer_student(id, dto)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

# ----------------- Student Discipline, Extracurriculars and Timeline -----------------

@router.post("/students/{id}/discipline", response_model=StudentDisciplineResponse)
def record_student_discipline(
    id: str,
    dto: StudentDisciplineCreate,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.record_discipline(id, dto)

@router.post("/students/{id}/extracurriculars", response_model=StudentExtracurricularResponse)
def add_student_extracurricular(
    id: str,
    dto: StudentExtracurricularCreate,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.add_extracurricular(id, dto)

@router.get("/students/{id}/timeline", response_model=List[StudentTimelineResponse])
def get_student_timeline(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_auth)
):
    return service.get_timeline(id)

# ----------------- Student Guardians and Contacts -----------------

@router.get("/students/{id}/guardians", response_model=List[GuardianStudentResponse])
def get_student_guardians(
    id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_auth)
):
    return service.get_guardians(id)

@router.post("/students/{id}/guardians", response_model=GuardianStudentResponse)
def add_student_guardian(
    id: str,
    dto: GuardianStudentCreate,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.add_guardian(id, dto)
    if not result:
        raise HTTPException(status_code=400, detail="Failed to add guardian")
    return result

@router.delete("/students/{id}/guardians/{guardian_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_student_guardian(
    id: str,
    guardian_id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    if not service.remove_guardian(id, guardian_id):
        raise HTTPException(status_code=404, detail="Guardian relationship not found")

@router.patch("/students/{id}/guardians/{guardian_id}/primary")
def set_primary_guardian(
    id: str,
    guardian_id: str,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    if not service.set_primary_guardian(id, guardian_id):
        raise HTTPException(status_code=404, detail="Guardian relationship not found")
    return {"message": "Primary guardian updated"}

@router.post("/students/{id}/emergency-contacts", response_model=EmergencyContactResponse)
def add_emergency_contact(
    id: str,
    dto: EmergencyContactCreate,
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.add_emergency_contact(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result

# ----------------- Guardians -----------------

def get_guardian_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> GuardianService:
    return GuardianService(uow)

@router.post("/guardians", response_model=GuardianResponse, status_code=status.HTTP_201_CREATED)
def create_guardian(
    dto: GuardianCreate, 
    service: GuardianService = Depends(get_guardian_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.create(dto)

@router.get("/guardians", response_model=List[GuardianResponse])
def list_guardians(
    skip: int = 0, limit: int = 100,
    service: GuardianService = Depends(get_guardian_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/guardians/{id}", response_model=GuardianResponse)
def get_guardian(
    id: str,
    service: GuardianService = Depends(get_guardian_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Guardian not found")
    return result

@router.patch("/guardians/{id}", response_model=GuardianResponse)
def update_guardian(
    id: str,
    dto: GuardianUpdate,
    service: GuardianService = Depends(get_guardian_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Guardian not found")
    return result

@router.delete("/guardians/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_guardian(
    id: str,
    service: GuardianService = Depends(get_guardian_service),
    claims: dict = Depends(require_role(["admin"]))
):
    if not service.delete(id):
        raise HTTPException(status_code=404, detail="Guardian not found")

# ----------------- Student Documents -----------------

def get_studentdocument_service(uow: UnitOfWork = Depends(get_uow), tenant_context: TenantContext = Depends(get_tenant_context)) -> StudentDocumentService:
    return StudentDocumentService(uow, tenant_context)

@router.post("/studentdocuments", response_model=StudentDocumentResponse, status_code=status.HTTP_201_CREATED)
def create_studentdocument(
    dto: StudentDocumentCreate, 
    service: StudentDocumentService = Depends(get_studentdocument_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.create(dto)

@router.get("/studentdocuments", response_model=List[StudentDocumentResponse])
def list_studentdocuments(
    skip: int = 0, limit: int = 100,
    service: StudentDocumentService = Depends(get_studentdocument_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/studentdocuments/{id}", response_model=StudentDocumentResponse)
def get_studentdocument(
    id: str,
    service: StudentDocumentService = Depends(get_studentdocument_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="StudentDocument not found")
    return result

@router.patch("/studentdocuments/{id}", response_model=StudentDocumentResponse)
def update_studentdocument(
    id: str,
    dto: StudentDocumentUpdate,
    service: StudentDocumentService = Depends(get_studentdocument_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="StudentDocument not found")
    return result

@router.delete("/studentdocuments/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_studentdocument(
    id: str,
    service: StudentDocumentService = Depends(get_studentdocument_service),
    claims: dict = Depends(require_role(["admin"]))
):
    if not service.delete(id):
        raise HTTPException(status_code=404, detail="StudentDocument not found")

# ----------------- Student Analytics -----------------

@router.get("/students/analytics/ratio", response_model=dict)
def get_student_ratio_analytics(
    service: StudentService = Depends(get_student_service),
    claims: dict = Depends(require_auth)
):
    return service.get_analytics()
