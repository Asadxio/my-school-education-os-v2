from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from src.shared.auth.dependencies import require_auth
from src.shared.unit_of_work import UnitOfWork
from src.domain.finance.application.schemas import (
    FeeCategoryCreate, FeeCategoryUpdate, FeeCategoryResponse, 
    FeePlanCreate, FeePlanUpdate, FeePlanResponse, 
    FeePlanItemCreate, FeePlanItemUpdate, FeePlanItemResponse,
    AssignFeePlanRequest, StudentFeePlanResponse
)
from src.domain.finance.application.services import FeeCategoryService, FeePlanService, FeePlanItemService

from src.shared.auth.tenant import TenantContext

router = APIRouter(prefix="/api/v1/finance", tags=["finance"])

def get_uow():
    return UnitOfWork()

def get_tenant_context(claims: dict = Depends(require_auth)):
    tenant_id = claims.get("tenant_id", "default")
    TenantContext.set_tenant_id(tenant_id)
    return claims

def get_feecategory_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> FeeCategoryService:
    return FeeCategoryService(uow)

@router.post("/feecategorys", response_model=FeeCategoryResponse, status_code=status.HTTP_201_CREATED)
def create_feecategory(
    dto: FeeCategoryCreate, 
    service: FeeCategoryService = Depends(get_feecategory_service),
    claims: dict = Depends(require_auth)
):
    dto.tenant_id = claims.get("tenant_id")
    return service.create(dto)

@router.get("/feecategorys", response_model=List[FeeCategoryResponse])
def list_feecategorys(
    skip: int = 0, limit: int = 100,
    service: FeeCategoryService = Depends(get_feecategory_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/feecategorys/search", response_model=dict)
def search_feecategorys(
    q: Optional[str] = None,
    sort_by: str = "name",
    sort_order: str = "asc",
    skip: int = 0,
    limit: int = 100,
    service: FeeCategoryService = Depends(get_feecategory_service),
    claims: dict = Depends(require_auth),
):
    items, total = service.search(
        q=q, sort_by=sort_by, sort_order=sort_order, skip=skip, limit=limit
    )
    return {"items": items, "total": total, "skip": skip, "limit": limit, "has_more": (skip + limit) < total}


@router.get("/feecategorys/{id}", response_model=FeeCategoryResponse)
def get_feecategory(
    id: str,
    service: FeeCategoryService = Depends(get_feecategory_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/feecategorys/{id}", response_model=FeeCategoryResponse)
def update_feecategory(
    id: str,
    dto: FeeCategoryUpdate,
    service: FeeCategoryService = Depends(get_feecategory_service),
    claims: dict = Depends(require_auth)
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/feecategorys/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_feecategory(
    id: str,
    service: FeeCategoryService = Depends(get_feecategory_service),
    claims: dict = Depends(require_auth)
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")

def get_feeplan_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> FeePlanService:
    return FeePlanService(uow)

@router.post("/feeplans", response_model=FeePlanResponse, status_code=status.HTTP_201_CREATED)
def create_feeplan(
    dto: FeePlanCreate, 
    service: FeePlanService = Depends(get_feeplan_service),
    claims: dict = Depends(require_auth)
):
    dto.tenant_id = claims.get("tenant_id")
    return service.create(dto)

@router.get("/feeplans", response_model=List[FeePlanResponse])
def list_feeplans(
    skip: int = 0, limit: int = 100,
    service: FeePlanService = Depends(get_feeplan_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/feeplans/{id}", response_model=FeePlanResponse)
def get_feeplan(
    id: str,
    service: FeePlanService = Depends(get_feeplan_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/feeplans/{id}", response_model=FeePlanResponse)
def update_feeplan(
    id: str,
    dto: FeePlanUpdate,
    service: FeePlanService = Depends(get_feeplan_service),
    claims: dict = Depends(require_auth)
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/feeplans/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_feeplan(
    id: str,
    service: FeePlanService = Depends(get_feeplan_service),
    claims: dict = Depends(require_auth)
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")

@router.post("/feeplans/assign", response_model=StudentFeePlanResponse, status_code=status.HTTP_201_CREATED)
def assign_fee_plan(
    dto: AssignFeePlanRequest,
    service: FeePlanService = Depends(get_feeplan_service),
    claims: dict = Depends(require_auth)
):
    return service.assign_to_student(dto, tenant_id=claims.get("tenant_id", "default"))

def get_feeplanitem_service(uow: UnitOfWork = Depends(get_uow), claims: dict = Depends(get_tenant_context)) -> FeePlanItemService:
    return FeePlanItemService(uow)

@router.post("/feeplanitems", response_model=FeePlanItemResponse, status_code=status.HTTP_201_CREATED)
def create_feeplanitem(
    dto: FeePlanItemCreate, 
    service: FeePlanItemService = Depends(get_feeplanitem_service),
    claims: dict = Depends(require_auth)
):
    dto.tenant_id = claims.get("tenant_id")
    return service.create(dto)

@router.get("/feeplanitems", response_model=List[FeePlanItemResponse])
def list_feeplanitems(
    skip: int = 0, limit: int = 100,
    service: FeePlanItemService = Depends(get_feeplanitem_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/feeplanitems/{id}", response_model=FeePlanItemResponse)
def get_feeplanitem(
    id: str,
    service: FeePlanItemService = Depends(get_feeplanitem_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/feeplanitems/{id}", response_model=FeePlanItemResponse)
def update_feeplanitem(
    id: str,
    dto: FeePlanItemUpdate,
    service: FeePlanItemService = Depends(get_feeplanitem_service),
    claims: dict = Depends(require_auth)
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/feeplanitems/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_feeplanitem(
    id: str,
    service: FeePlanItemService = Depends(get_feeplanitem_service),
    claims: dict = Depends(require_auth)
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")

