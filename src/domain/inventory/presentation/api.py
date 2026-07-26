"""
Phase 3E-D: Inventory Management Engine – REST API (32 endpoints)
"""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.shared.events.outbox import SessionLocal
from src.domain.inventory.application.services import InventoryService
from src.domain.inventory.presentation.schemas import (
    VendorCreateRequest, VendorBlacklistRequest, VendorResponse,
    StoreCreateRequest, StoreResponse,
    ItemCreateRequest, ItemResponse,
    StockLedgerResponse,
    AssetRegisterRequest, AssetIssueRequest, AssetReturnRequest,
    AssetDisposeRequest, AssetResponse, AssetIssueResponse, DepreciationResponse,
    POCreateRequest, POApproveRequest, PORejectRequest, POResponse,
    GRNCreateRequest, GRNAcceptRequest, GRNResponse,
    ConsumableIssueRequest, ConsumableReturnRequest, StockMovementResponse,
    StoreTransferCreateRequest, TransferDispatchRequest, StoreTransferResponse,
    AuditCreateRequest, AuditCountRequest, AuditCompleteRequest, StockAuditResponse,
    ValuationResponse, POSummaryResponse, AssetSummaryResponse,
)

router = APIRouter(prefix="/inventory", tags=["Inventory"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_svc(db: Session = Depends(get_db)) -> InventoryService:
    return InventoryService(db)


# ── Vendors ───────────────────────────────────────────────────────────────────

@router.post("/vendors", response_model=VendorResponse, status_code=201)
def create_vendor(payload: VendorCreateRequest, svc=Depends(get_svc)):
    return svc.create_vendor(payload.model_dump())


@router.get("/vendors", response_model=List[VendorResponse])
def list_vendors(svc=Depends(get_svc)):
    return svc.list_vendors()


@router.get("/vendors/{vendor_id}", response_model=VendorResponse)
def get_vendor(vendor_id: str, svc=Depends(get_svc)):
    obj = svc.get_vendor(vendor_id)
    if not obj:
        raise HTTPException(404, "Vendor not found")
    return obj


@router.post("/vendors/{vendor_id}/blacklist", response_model=VendorResponse)
def blacklist_vendor(vendor_id: str, payload: VendorBlacklistRequest, svc=Depends(get_svc)):
    try:
        return svc.blacklist_vendor(vendor_id, payload.reason)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Stores ────────────────────────────────────────────────────────────────────

@router.post("/stores", response_model=StoreResponse, status_code=201)
def create_store(payload: StoreCreateRequest, svc=Depends(get_svc)):
    return svc.create_store(payload.model_dump())


@router.get("/stores", response_model=List[StoreResponse])
def list_stores(svc=Depends(get_svc)):
    return svc.list_stores()


# ── Item Master ───────────────────────────────────────────────────────────────

@router.post("/items", response_model=ItemResponse, status_code=201)
def create_item(payload: ItemCreateRequest, svc=Depends(get_svc)):
    return svc.create_item(payload.model_dump())


@router.get("/items", response_model=List[ItemResponse])
def list_items(
    item_type: Optional[str] = Query(None),
    svc=Depends(get_svc),
):
    return svc.list_items(item_type)


@router.get("/items/low-stock", response_model=List[ItemResponse])
def low_stock_items(svc=Depends(get_svc)):
    return svc.list_low_stock_items()


@router.get("/items/barcode/{barcode}", response_model=ItemResponse)
def item_by_barcode(barcode: str, svc=Depends(get_svc)):
    obj = svc.get_item_by_barcode(barcode)
    if not obj:
        raise HTTPException(404, "Item not found for barcode")
    return obj


@router.get("/items/{item_id}", response_model=ItemResponse)
def get_item(item_id: str, svc=Depends(get_svc)):
    obj = svc.get_item(item_id)
    if not obj:
        raise HTTPException(404, "Item not found")
    return obj


# ── Stock Ledger ──────────────────────────────────────────────────────────────

@router.get("/stock/{store_id}", response_model=List[StockLedgerResponse])
def store_stock(store_id: str, svc=Depends(get_svc)):
    return svc.list_store_stock(store_id)


@router.get("/stock/{store_id}/{item_id}", response_model=StockLedgerResponse)
def item_stock(store_id: str, item_id: str, svc=Depends(get_svc)):
    obj = svc.get_stock(store_id, item_id)
    if not obj:
        raise HTTPException(404, "Stock record not found")
    return obj


# ── Assets ────────────────────────────────────────────────────────────────────

@router.post("/assets", response_model=AssetResponse, status_code=201)
def register_asset(payload: AssetRegisterRequest, svc=Depends(get_svc)):
    return svc.register_asset(payload.model_dump())


@router.post("/assets/{asset_id}/issue", response_model=AssetIssueResponse)
def issue_asset(asset_id: str, payload: AssetIssueRequest, svc=Depends(get_svc)):
    try:
        return svc.issue_asset(
            asset_id=asset_id,
            issued_to_id=payload.issued_to_id,
            issued_to_type=payload.issued_to_type,
            issued_by=payload.issued_by,
            expected_return_date=payload.expected_return_date,
            condition_at_issue=payload.condition_at_issue.value if payload.condition_at_issue else None,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/assets/{asset_id}/return", response_model=AssetIssueResponse)
def return_asset(asset_id: str, payload: AssetReturnRequest, svc=Depends(get_svc)):
    try:
        return svc.return_asset(
            asset_id=asset_id,
            received_by=payload.received_by,
            condition_at_return=payload.condition_at_return.value if payload.condition_at_return else None,
            return_remarks=payload.return_remarks,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/assets/{asset_id}/dispose", response_model=AssetResponse)
def dispose_asset(asset_id: str, payload: AssetDisposeRequest, svc=Depends(get_svc)):
    try:
        from decimal import Decimal
        proceeds = Decimal(str(payload.disposal_proceeds)) if payload.disposal_proceeds else None
        return svc.dispose_asset(
            asset_id=asset_id,
            disposal_reason=payload.disposal_reason,
            disposal_proceeds=proceeds,
            performed_by=payload.performed_by,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/assets/{asset_id}/depreciate", response_model=DepreciationResponse)
def depreciate_asset(asset_id: str, svc=Depends(get_svc)):
    try:
        return svc.compute_depreciation(asset_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Purchase Orders ───────────────────────────────────────────────────────────

@router.post("/purchase-orders", response_model=POResponse, status_code=201)
def create_po(payload: POCreateRequest, svc=Depends(get_svc)):
    data = payload.model_dump(exclude={"line_items"})
    lines = [li.model_dump() for li in payload.line_items]
    return svc.create_purchase_order(data, lines)


@router.get("/purchase-orders", response_model=List[POResponse])
def list_pos(status: Optional[str] = Query(None), svc=Depends(get_svc)):
    return svc.list_purchase_orders(status)


@router.post("/purchase-orders/{po_id}/submit", response_model=POResponse)
def submit_po(po_id: str, svc=Depends(get_svc)):
    try:
        return svc.submit_po(po_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/purchase-orders/{po_id}/approve", response_model=POResponse)
def approve_po(po_id: str, payload: POApproveRequest, svc=Depends(get_svc)):
    try:
        return svc.approve_po(po_id, payload.approved_by)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/purchase-orders/{po_id}/reject", response_model=POResponse)
def reject_po(po_id: str, payload: PORejectRequest, svc=Depends(get_svc)):
    try:
        return svc.reject_po(po_id, payload.reason)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── GRN ───────────────────────────────────────────────────────────────────────

@router.post("/purchase-orders/{po_id}/grn", response_model=GRNResponse, status_code=201)
def create_grn(po_id: str, payload: GRNCreateRequest, svc=Depends(get_svc)):
    data = payload.model_dump(exclude={"line_items"})
    lines = [li.model_dump() for li in payload.line_items]
    try:
        return svc.create_grn(po_id, data, lines)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/grn/{grn_id}/accept", response_model=GRNResponse)
def accept_grn(grn_id: str, payload: GRNAcceptRequest, svc=Depends(get_svc)):
    try:
        return svc.accept_grn(grn_id, payload.inspected_by, payload.remarks)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Consumable Issue/Return ────────────────────────────────────────────────────

@router.post("/consumables/issue", response_model=StockMovementResponse, status_code=201)
def issue_consumable(payload: ConsumableIssueRequest, svc=Depends(get_svc)):
    try:
        return svc.issue_consumable(
            store_id=payload.store_id,
            item_id=payload.item_id,
            quantity=payload.quantity,
            issued_to_id=payload.issued_to_id,
            issued_to_type=payload.issued_to_type,
            performed_by=payload.performed_by,
            remarks=payload.remarks,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/consumables/return", response_model=StockMovementResponse, status_code=201)
def return_consumable(payload: ConsumableReturnRequest, svc=Depends(get_svc)):
    return svc.return_consumable(
        store_id=payload.store_id,
        item_id=payload.item_id,
        quantity=payload.quantity,
        returned_by=payload.returned_by,
        remarks=payload.remarks,
    )


@router.get("/movements/{item_id}", response_model=List[StockMovementResponse])
def item_movements(item_id: str, svc=Depends(get_svc)):
    return svc.get_stock_movements(item_id)


# ── Store Transfers ───────────────────────────────────────────────────────────

@router.post("/transfers", response_model=StoreTransferResponse, status_code=201)
def create_transfer(payload: StoreTransferCreateRequest, svc=Depends(get_svc)):
    lines = [li.model_dump() for li in payload.line_items]
    return svc.create_store_transfer(
        from_store_id=payload.from_store_id,
        to_store_id=payload.to_store_id,
        transfer_number=payload.transfer_number,
        requested_by=payload.requested_by,
        line_items=lines,
    )


@router.post("/transfers/{transfer_id}/dispatch", response_model=StoreTransferResponse)
def dispatch_transfer(transfer_id: str, payload: TransferDispatchRequest, svc=Depends(get_svc)):
    try:
        return svc.dispatch_transfer(transfer_id, payload.approved_by)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/transfers/{transfer_id}/receive", response_model=StoreTransferResponse)
def receive_transfer(transfer_id: str, svc=Depends(get_svc)):
    try:
        return svc.receive_transfer(transfer_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Stock Audits ──────────────────────────────────────────────────────────────

@router.post("/audits", response_model=StockAuditResponse, status_code=201)
def create_audit(payload: AuditCreateRequest, svc=Depends(get_svc)):
    return svc.create_stock_audit(
        store_id=payload.store_id,
        audit_number=payload.audit_number,
        scheduled_date=payload.scheduled_date or date.today(),
        conducted_by=payload.conducted_by,
    )


@router.post("/audits/{audit_id}/count", response_model=dict)
def record_count(audit_id: str, payload: AuditCountRequest, svc=Depends(get_svc)):
    try:
        line = svc.record_physical_count(audit_id, payload.item_id, payload.physical_quantity)
        return {
            "audit_id": audit_id,
            "item_id": payload.item_id,
            "system_quantity": float(line.system_quantity),
            "physical_quantity": float(line.physical_quantity),
            "variance": float(line.variance),
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/audits/{audit_id}/complete", response_model=StockAuditResponse)
def complete_audit(audit_id: str, payload: AuditCompleteRequest, svc=Depends(get_svc)):
    try:
        return svc.complete_audit(audit_id, payload.approved_by)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Analytics ─────────────────────────────────────────────────────────────────

@router.get("/analytics/valuation", response_model=ValuationResponse)
def inventory_valuation(svc=Depends(get_svc)):
    return svc.get_inventory_valuation()


@router.get("/analytics/purchase-orders", response_model=POSummaryResponse)
def po_summary(svc=Depends(get_svc)):
    return svc.get_po_summary()


@router.get("/analytics/assets", response_model=AssetSummaryResponse)
def asset_summary(svc=Depends(get_svc)):
    return svc.get_asset_summary()
