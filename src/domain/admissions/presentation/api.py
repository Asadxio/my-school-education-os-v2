from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from src.shared.auth.dependencies import require_auth, require_role
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext
from src.domain.admissions.application.schemas import (
    AdmissionCycleCreate, AdmissionCycleResponse, AdmissionRoundCreate,
    AdmissionRoundResponse, AdmissionFormCreate, AdmissionFormResponse,
    ApplicantCreate, ApplicantUpdate, ApplicantResponse,
    AdmissionApplicationResponse, DuplicateCheckRequest, DuplicateCheckResponse,
    ApproveApplicationDTO, RejectApplicationDTO, WaitlistApplicationDTO, VerifyDocumentsDTO
)
from src.domain.admissions.application.services import ApplicantService

router = APIRouter(prefix="/api/v1/admissions", tags=["admissions"])

def get_uow():
    return UnitOfWork()

def get_tenant_context(claims: dict = Depends(require_auth)):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    TenantContext.set_tenant_id(tenant_id)
    return claims

def get_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> ApplicantService:
    return ApplicantService(uow)

# 1. Cycle & Round Endpoints
@router.post("/cycles", response_model=AdmissionCycleResponse, status_code=status.HTTP_201_CREATED)
def create_cycle(
    dto: AdmissionCycleCreate,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    return service.create_cycle(dto, tenant_id=tenant_id)

@router.post("/rounds", response_model=AdmissionRoundResponse, status_code=status.HTTP_201_CREATED)
def create_round(
    dto: AdmissionRoundCreate,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    return service.create_round(dto, tenant_id=tenant_id)

# 2. Dynamic Form Builder
@router.post("/forms", response_model=AdmissionFormResponse, status_code=status.HTTP_201_CREATED)
def create_form(
    dto: AdmissionFormCreate,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    return service.create_form(dto, tenant_id=tenant_id)

# 3. Applicant CRUD Endpoints
@router.post("/applicants", response_model=ApplicantResponse, status_code=status.HTTP_201_CREATED)
def create_applicant(
    dto: ApplicantCreate,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    return service.create(dto, tenant_id=tenant_id)

@router.get("/applicants", response_model=List[ApplicantResponse])
def list_applicants(
    skip: int = 0, limit: int = 100,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip=skip, limit=limit)

@router.get("/applicants/search")
def search_applicants(
    q: Optional[str] = None,
    status: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    skip: int = 0,
    limit: int = 10,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    return service.search_applicants(
        q=q,
        status=status,
        sort_by=sort_by,
        sort_order=sort_order,
        skip=skip,
        limit=limit
    )

@router.get("/applicants/{id}", response_model=ApplicantResponse)
def get_applicant(
    id: str,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    applicant = service.get(id)
    if not applicant:
        raise HTTPException(status_code=404, detail="Not found")
    return applicant

@router.patch("/applicants/{id}", response_model=ApplicantResponse)
def update_applicant(
    id: str,
    dto: ApplicantUpdate,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    applicant = service.update(id, dto)
    if not applicant:
        raise HTTPException(status_code=404, detail="Not found")
    return applicant

@router.delete("/applicants/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_applicant(
    id: str,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")

# 4. Duplicate Engine
@router.post("/applicants/detect-duplicates", response_model=DuplicateCheckResponse)
def detect_duplicates(
    dto: DuplicateCheckRequest,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    return service.check_duplicate(dto, tenant_id=tenant_id)

# 5. Workflow Transitions
@router.post("/applicants/{id}/submit", response_model=ApplicantResponse)
def submit_application(
    id: str,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    return service.submit_application(id)

@router.post("/applicants/{id}/verify", response_model=ApplicantResponse)
def verify_documents(
    id: str,
    dto: VerifyDocumentsDTO,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    return service.verify_documents(id, dto)

@router.post("/applicants/{id}/approve", response_model=ApplicantResponse)
def approve_application(
    id: str,
    dto: ApproveApplicationDTO,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.approve_application(id, dto)

@router.post("/applicants/{id}/reject", response_model=ApplicantResponse)
def reject_application(
    id: str,
    dto: RejectApplicationDTO,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.reject_application(id, dto)

@router.post("/applicants/{id}/waitlist", response_model=ApplicantResponse)
def waitlist_application(
    id: str,
    dto: WaitlistApplicationDTO,
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_role(["admin", "registrar"]))
):
    return service.waitlist_application(id, dto)

# 6. Bulk Operations
@router.post("/applicants/bulk-import")
def bulk_import(
    payload: List[dict],
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    success, errors = service.bulk_import_applicants(payload, tenant_id=tenant_id)
    return {"status": "SUCCESS", "success_count": success, "errors": errors}

# 7. Admissions Statistics Reports
@router.get("/stats")
def get_stats(
    service: ApplicantService = Depends(get_service),
    claims: dict = Depends(require_auth)
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    return service.get_admission_stats(tenant_id=tenant_id)
