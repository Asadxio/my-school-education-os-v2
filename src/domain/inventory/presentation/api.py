"""
Phase 3.3 — Milestone 12: Inventory, Procurement & Asset Management Engine
REST API Router (/api/v1/inventory)

RBAC Protected:
  - Super Admin, Admin, Inventory Manager, Store Keeper, Procurement Manager, Principal, Finance Manager
Tenant Resolution:
  - Exclusively resolved via TenantContext / JWT claims (never accepted from request payload)
"""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.inventory.application.inventory_service import (
    SupplierService, ProcurementService, InventoryService, WarehouseService,
    StockLedgerService, TransferService, AdjustmentService, AssetService,
    AllocationService, MaintenanceService, DepreciationService, DisposalService,
    VerificationService, AnalyticsService, BarcodeQrService
)

router = APIRouter(prefix="/api/v1/inventory", tags=["Inventory Engine V1"])


def get_uow() -> UnitOfWork:
    return UnitOfWork()


def get_current_claims(claims: dict = Depends(require_auth)) -> dict:
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    if tenant_id:
        TenantContext.set_tenant_id(tenant_id)
    user_id = claims.get("sub") or claims.get("user_id") or UserContext.get_user_id()
    if user_id:
        UserContext.set_user_id(user_id)
    return claims


# ── SCHEMAS ───────────────────────────────────────────────────────────────────

class CreateSupplierRequest(BaseModel):
    supplier_name: str
    supplier_code: str
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class CreateRequisitionRequest(BaseModel):
    requisition_number: str
    requested_by: str
    department_id: Optional[str] = None
    remarks: Optional[str] = None


class CreatePORequest(BaseModel):
    po_number: str
    supplier_id: str
    requisition_id: Optional[str] = None
    total_amount: float = 0.0


class ProcessGRNRequest(BaseModel):
    grn_number: str
    po_id: str
    supplier_id: str
    received_by: str
    item_id: str
    quantity_received: float
    unit_cost: float
    warehouse_id: str


class CreateItemRequest(BaseModel):
    item_name: str
    item_code: str
    category_id: Optional[str] = None
    unit_cost: float = 0.0
    reorder_level: float = 10.0
    item_type: str = "CONSUMABLE"


class CreateWarehouseRequest(BaseModel):
    warehouse_name: str
    warehouse_code: str
    location: Optional[str] = None


class TransferStockRequest(BaseModel):
    item_id: str
    from_warehouse_id: str
    to_warehouse_id: str
    quantity: float


class AdjustStockRequest(BaseModel):
    item_id: str
    warehouse_id: str
    adjusted_quantity: float
    reason: str


class CreateAssetCategoryRequest(BaseModel):
    category_name: str
    category_code: str
    depreciation_rate_pct: float = 10.0


class CreateAssetRequest(BaseModel):
    asset_tag: str
    asset_name: str
    purchase_cost: float
    category_id: Optional[str] = None
    serial_number: Optional[str] = None


class AllocateAssetRequest(BaseModel):
    asset_id: str
    allocated_to_type: str = "STAFF"
    allocated_to_id: str


class RecordMaintenanceRequest(BaseModel):
    asset_id: str
    maintenance_type: str
    scheduled_date: date
    cost: float = 0.0


class CalculateDepreciationRequest(BaseModel):
    asset_id: str
    depreciation_rate_pct: float = 10.0


class DisposeAssetRequest(BaseModel):
    asset_id: str
    disposal_reason: str
    sale_amount: float = 0.0


class ConductVerificationRequest(BaseModel):
    verified_by: str
    total_assets_verified: int
    discrepancies_count: int = 0
    notes: Optional[str] = None


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. SUPPLIERS

@router.post("/suppliers", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: CreateSupplierRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Procurement Manager", "Inventory Manager"]))
):
    svc = SupplierService(uow)
    return svc.create_supplier(payload.supplier_name, payload.supplier_code, payload.contact_person, payload.email, payload.phone)


@router.get("/suppliers", response_model=List[dict])
def list_suppliers(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = SupplierService(uow)
    return svc.list_suppliers()


# 2. PROCUREMENT (REQUISITIONS, PO, GRN)

@router.post("/requisitions", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_requisition(
    payload: CreateRequisitionRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Procurement Manager", "Inventory Manager"]))
):
    svc = ProcurementService(uow)
    return svc.create_requisition(payload.requisition_number, payload.requested_by, payload.department_id, payload.remarks)


@router.post("/purchase-orders", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: CreatePORequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Procurement Manager", "Inventory Manager"]))
):
    svc = ProcurementService(uow)
    return svc.create_purchase_order(payload.po_number, payload.supplier_id, payload.requisition_id, payload.total_amount)


@router.post("/goods-receipt", response_model=dict, status_code=status.HTTP_201_CREATED)
def process_goods_receipt(
    payload: ProcessGRNRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Store Keeper", "Inventory Manager"]))
):
    svc = ProcurementService(uow)
    try:
        return svc.process_goods_receipt(
            grn_number=payload.grn_number,
            po_id=payload.po_id,
            supplier_id=payload.supplier_id,
            received_by=payload.received_by,
            item_id=payload.item_id,
            quantity_received=payload.quantity_received,
            unit_cost=payload.unit_cost,
            warehouse_id=payload.warehouse_id
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 3. INVENTORY ITEMS & WAREHOUSES

@router.post("/items", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_item(
    payload: CreateItemRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager"]))
):
    svc = InventoryService(uow)
    return svc.create_item(payload.item_name, payload.item_code, payload.category_id, payload.unit_cost, payload.reorder_level, payload.item_type)


@router.get("/items", response_model=List[dict])
def list_items(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = InventoryService(uow)
    return svc.list_items()


@router.post("/warehouses", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_warehouse(
    payload: CreateWarehouseRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager"]))
):
    svc = WarehouseService(uow)
    return svc.create_warehouse(payload.warehouse_name, payload.warehouse_code, payload.location)


@router.get("/warehouses", response_model=List[dict])
def list_warehouses(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = WarehouseService(uow)
    return svc.list_warehouses()


# 4. TRANSFERS & ADJUSTMENTS

@router.post("/transfers", response_model=dict, status_code=status.HTTP_201_CREATED)
def transfer_stock(
    payload: TransferStockRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Store Keeper", "Inventory Manager"]))
):
    svc = TransferService(uow)
    try:
        return svc.transfer_stock(payload.item_id, payload.from_warehouse_id, payload.to_warehouse_id, payload.quantity)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/adjustments", response_model=dict, status_code=status.HTTP_201_CREATED)
def adjust_stock(
    payload: AdjustStockRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager"]))
):
    svc = AdjustmentService(uow)
    try:
        return svc.adjust_stock(payload.item_id, payload.warehouse_id, payload.adjusted_quantity, payload.reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 5. FIXED ASSETS, ALLOCATIONS, MAINTENANCE, DEPRECIATION & DISPOSAL

@router.post("/asset-categories", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_asset_category(
    payload: CreateAssetCategoryRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager"]))
):
    svc = AssetService(uow)
    return svc.create_asset_category(payload.category_name, payload.category_code, payload.depreciation_rate_pct)


@router.post("/assets", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_asset(
    payload: CreateAssetRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager"]))
):
    svc = AssetService(uow)
    try:
        return svc.create_asset(payload.asset_tag, payload.asset_name, payload.purchase_cost, payload.category_id, payload.serial_number)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/assets", response_model=List[dict])
def list_assets(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = AssetService(uow)
    return svc.list_assets()


@router.post("/assets/allocations", response_model=dict, status_code=status.HTTP_201_CREATED)
def allocate_asset(
    payload: AllocateAssetRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager", "Store Keeper"]))
):
    svc = AllocationService(uow)
    try:
        return svc.allocate_asset(payload.asset_id, payload.allocated_to_type, payload.allocated_to_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/assets/maintenance", response_model=dict, status_code=status.HTTP_201_CREATED)
def record_maintenance(
    payload: RecordMaintenanceRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager", "Store Keeper"]))
):
    svc = MaintenanceService(uow)
    return svc.record_maintenance(payload.asset_id, payload.maintenance_type, payload.scheduled_date, payload.cost)


@router.post("/assets/depreciation", response_model=dict)
def calculate_depreciation(
    payload: CalculateDepreciationRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Finance Manager", "Inventory Manager"]))
):
    svc = DepreciationService(uow)
    try:
        return svc.calculate_depreciation(payload.asset_id, payload.depreciation_rate_pct)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/assets/disposal", response_model=dict)
def dispose_asset(
    payload: DisposeAssetRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager", "Finance Manager"]))
):
    svc = DisposalService(uow)
    try:
        return svc.dispose_asset(payload.asset_id, payload.disposal_reason, payload.sale_amount)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 6. VERIFICATION, ANALYTICS & BARCODE / QR

@router.post("/verification", response_model=dict, status_code=status.HTTP_201_CREATED)
def conduct_stock_verification(
    payload: ConductVerificationRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager"]))
):
    svc = VerificationService(uow)
    return svc.conduct_stock_verification(payload.verified_by, payload.total_assets_verified, payload.discrepancies_count, payload.notes)


@router.get("/analytics/dashboard", response_model=dict)
def get_analytics_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Inventory Manager", "Finance Manager", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_dashboard_analytics()


@router.get("/scan", response_model=dict)
def scan_code(
    q: str = Query(..., description="Barcode, QR Code, Item Code, or Asset Tag"),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BarcodeQrService(uow)
    return svc.scan_code(q)
