from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from src.shared.auth.dependencies import require_auth
from src.shared.unit_of_work import UnitOfWork
from src.domain.admissions.application.schemas import (
    ApplicantCreate, ApplicantUpdate, ApplicantResponse, 
    ApplicantDocumentCreate, ApplicantDocumentUpdate, ApplicantDocumentResponse,
    ApproveApplicationDTO, RejectApplicationDTO, WaitlistApplicationDTO, VerifyDocumentsDTO
)
from src.domain.admissions.application.services import ApplicantService, ApplicantDocumentService

from src.shared.auth.tenant import TenantContext

router = APIRouter(prefix="/api/v1/admissions", tags=["admissions"])

def get_uow():
    return UnitOfWork()

def get_tenant_context(claims: dict = Depends(require_auth)):
    tenant_id = claims.get("tenant_id", "default")
    TenantContext.set_tenant_id(tenant_id)
    return claims

def get_applicant_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> ApplicantService:
    return ApplicantService(uow)

@router.post("/applicants", response_model=ApplicantResponse, status_code=status.HTTP_201_CREATED)
def create_applicant(
    dto: ApplicantCreate, 
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    return service.create(dto)

@router.get("/applicants", response_model=List[ApplicantResponse])
def list_applicants(
    skip: int = 0, limit: int = 100,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/applicants/search", response_model=dict)
def search_applicants(
    q: Optional[str] = None,
    status: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    skip: int = 0,
    limit: int = 100,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth),
):
    items, total = service.search(
        q=q, status=status, sort_by=sort_by,
        sort_order=sort_order, skip=skip, limit=limit
    )
    return {"items": items, "total": total, "skip": skip, "limit": limit, "has_more": (skip + limit) < total}

@router.get("/applicants/{id}", response_model=ApplicantResponse)
def get_applicant(
    id: str,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/applicants/{id}", response_model=ApplicantResponse)
def update_applicant(
    id: str,
    dto: ApplicantUpdate,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/applicants/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_applicant(
    id: str,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")

@router.post("/applicants/{id}/submit", response_model=ApplicantResponse)
def submit_application(
    id: str,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    return service.submit_application(id)

@router.post("/applicants/{id}/verify", response_model=ApplicantResponse)
def verify_documents(
    id: str,
    dto: VerifyDocumentsDTO,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    return service.verify_documents(id, dto)

@router.post("/applicants/{id}/approve", response_model=ApplicantResponse)
def approve_application(
    id: str,
    dto: ApproveApplicationDTO,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    return service.approve_application(id, dto)

@router.post("/applicants/{id}/reject", response_model=ApplicantResponse)
def reject_application(
    id: str,
    dto: RejectApplicationDTO,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    return service.reject_application(id, dto)

@router.post("/applicants/{id}/waitlist", response_model=ApplicantResponse)
def waitlist_application(
    id: str,
    dto: WaitlistApplicationDTO,
    service: ApplicantService = Depends(get_applicant_service),
    claims: dict = Depends(require_auth)
):
    return service.waitlist_application(id, dto)


def get_applicantdocument_service(uow: UnitOfWork = Depends(get_uow)) -> ApplicantDocumentService:
    return ApplicantDocumentService(uow)

@router.post("/applicantdocuments", response_model=ApplicantDocumentResponse, status_code=status.HTTP_201_CREATED)
def create_applicantdocument(
    dto: ApplicantDocumentCreate, 
    service: ApplicantDocumentService = Depends(get_applicantdocument_service),
    claims: dict = Depends(require_auth)
):
    return service.create(dto)

@router.get("/applicantdocuments", response_model=List[ApplicantDocumentResponse])
def list_applicantdocuments(
    skip: int = 0, limit: int = 100,
    service: ApplicantDocumentService = Depends(get_applicantdocument_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/applicantdocuments/{id}", response_model=ApplicantDocumentResponse)
def get_applicantdocument(
    id: str,
    service: ApplicantDocumentService = Depends(get_applicantdocument_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/applicantdocuments/{id}", response_model=ApplicantDocumentResponse)
def update_applicantdocument(
    id: str,
    dto: ApplicantDocumentUpdate,
    service: ApplicantDocumentService = Depends(get_applicantdocument_service),
    claims: dict = Depends(require_auth)
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/applicantdocuments/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_applicantdocument(
    id: str,
    service: ApplicantDocumentService = Depends(get_applicantdocument_service),
    claims: dict = Depends(require_auth)
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")

