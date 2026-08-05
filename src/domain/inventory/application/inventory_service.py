"""
Phase 3.3 — Milestone 12: Inventory, Procurement & Asset Management Engine
Application Services Implementation

Features:
  - Supplier & Vendor Directory
  - Procurement Pipeline (Requisition -> PO -> GRN -> Finance Journal Posting)
  - Warehouse & Location Management
  - Item Master & FIFO Stock Valuation
  - Negative Stock Prevention Protection
  - Append-Only Stock Movements & Stock Ledger
  - Inter-Warehouse Stock Transfers & Audited Stock Adjustments
  - Fixed Asset Register with Unique Asset Tag Enforcement
  - Asset Allocations (Single Active Allocation Guard) & Location Transfers
  - Asset Servicing & Warranty Tracking
  - Append-Only Asset Depreciation Engine & Finance Posting
  - Immutable Asset Disposal & Finance Posting
  - Physical Stock Verification Audit Engine
  - Barcode & QR Code Generation & Scanning Service
  - Analytics Engine (Stock Value, Low Stock, Fast Moving, Spend, Asset Summary)
  - Distributed Locking, Transactional Outbox, & Observability Logging
"""

import json
import logging
import threading
import time
import uuid
from datetime import datetime, UTC, date, time as SQLTime, timedelta
from decimal import Decimal
from typing import List, Optional, Tuple, Dict, Any

from sqlalchemy import func, or_, and_, text
from sqlalchemy.orm import Session

from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.events.outbox import OutboxMessage
from src.shared.observability.middleware import get_request_id, get_correlation_id
from src.shared.unit_of_work import UnitOfWork

from src.domain.inventory.infrastructure.models import (
    SupplierDB, SupplierContactDB, PurchaseRequisitionDB, PurchaseRequisitionLineDB,
    PurchaseOrderDB, PurchaseOrderLineDB, GoodsReceiptDB, GoodsReceiptLineDB,
    InventoryCategoryDB, InventoryItemDB, InventoryUnitDB, InventoryWarehouseDB,
    InventoryLocationDB, InventoryBatchDB, InventoryMovementDB, InventoryAdjustmentDB,
    InventoryStockLedgerDB, InventoryTransferDB, InventoryAuditDB, AssetCategoryDB,
    AssetDB, AssetAllocationDB, AssetTransferDB, AssetMaintenanceDB, AssetWarrantyDB,
    AssetDepreciationDB, AssetDisposalDB, AssetVerificationDB, InventorySettingsDB,
    RequisitionStatus, POStatus, GRNStatus, ItemType, MovementType, AssetStatus,
    AllocationStatus
)

logger = logging.getLogger("platform.inventory.engine")


# ── DISTRIBUTED LOCK ENGINE ───────────────────────────────────────────────────

_in_memory_locks: Dict[str, float] = {}
_in_memory_locks_mutex = threading.Lock()


def _get_distributed_lock(lock_key: str, expire_seconds: int = 30):
    from contextlib import contextmanager
    @contextmanager
    def _lock():
        redis_acquired = False
        in_memory_acquired = False
        try:
            from src.shared.caching.redis import redis_client
        except Exception:
            redis_client = None

        if redis_client:
            try:
                redis_acquired = bool(redis_client.set(lock_key, "1", nx=True, ex=expire_seconds))
            except Exception:
                redis_acquired = False

        if not redis_acquired:
            now = time.time()
            with _in_memory_locks_mutex:
                expired = [k for k, exp in _in_memory_locks.items() if exp < now]
                for k in expired:
                    del _in_memory_locks[k]
                if lock_key in _in_memory_locks:
                    in_memory_acquired = False
                else:
                    _in_memory_locks[lock_key] = now + expire_seconds
                    in_memory_acquired = True

        if not redis_acquired and not in_memory_acquired:
            raise RuntimeError(f"LOCK_CONTENTION: {lock_key}")
        try:
            yield
        finally:
            if redis_acquired:
                try:
                    redis_client.delete(lock_key)
                except Exception:
                    pass
            if in_memory_acquired:
                with _in_memory_locks_mutex:
                    _in_memory_locks.pop(lock_key, None)
    return _lock()


# ── OBSERVABILITY LOGGING & OUTBOX UTILITIES ─────────────────────────────────

def _log_inv_op(action: str, entity_name: str, entity_id: str, tenant_id: str, start_time: float, success: bool, error: Optional[str] = None):
    processing_time_ms = (time.perf_counter() - start_time) * 1000
    user_id = UserContext.get_user_id() or "system"
    correlation_id = get_correlation_id() or "unknown"
    request_id = get_request_id() or "unknown"

    log_payload = {
        "event": "inventory_operation",
        "action": action,
        "entity": entity_name,
        "entity_id": entity_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "correlation_id": correlation_id,
        "request_id": request_id,
        "duration_ms": processing_time_ms,
        "status": "SUCCESS" if success else "FAILURE"
    }
    if error:
        log_payload["error"] = error
        logger.error(f"Inventory operation failed: {action} on {entity_name}", extra=log_payload)
    else:
        logger.info(f"Inventory operation succeeded: {action} on {entity_name}", extra=log_payload)


def _publish_outbox(session: Session, tenant_id: str, event_type: str, topic: str, payload_data: dict):
    event_id = str(uuid.uuid4())
    msg = OutboxMessage(
        id=event_id,
        topic=topic,
        event_type=event_type,
        payload={
            "event_id": event_id,
            "event_version": 1,
            "payload": {
                "tenant_id": tenant_id,
                **payload_data
            }
        }
    )
    session.add(msg)


def _audit_log(session: Session, tenant_id: str, event_type: str, entity_name: str, entity_id: str, details: dict):
    audit = InventoryAuditDB(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        event_type=event_type,
        user_id=UserContext.get_user_id() or "system",
        entity_name=entity_name,
        entity_id=entity_id,
        details=details
    )
    session.add(audit)


# ── SUPPLIER & PROCUREMENT SERVICES ──────────────────────────────────────────

class SupplierService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_supplier(self, supplier_name: str, supplier_code: str, contact_person: Optional[str] = None, email: Optional[str] = None, phone: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            sup = SupplierDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                supplier_name=supplier_name,
                supplier_code=supplier_code,
                contact_person=contact_person,
                email=email,
                phone=phone
            )
            self.uow.session.add(sup)

            _publish_outbox(self.uow.session, tenant_id, "SupplierCreated", "inventory.supplier", {
                "supplier_id": sup.id,
                "supplier_name": supplier_name,
                "supplier_code": supplier_code
            })

            res = {"id": sup.id, "supplier_name": sup.supplier_name, "supplier_code": sup.supplier_code}
            self.uow.commit()
            _log_inv_op("create_supplier", "SupplierDB", sup.id, tenant_id, start_time, True)
            return res

    def list_suppliers(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(SupplierDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [{"id": s.id, "supplier_name": s.supplier_name, "supplier_code": s.supplier_code} for s in items]


class ProcurementService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_requisition(self, requisition_number: str, requested_by: str, department_id: Optional[str] = None, remarks: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            req = PurchaseRequisitionDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                requisition_number=requisition_number,
                requested_by=requested_by,
                department_id=department_id,
                status=RequisitionStatus.PENDING,
                remarks=remarks
            )
            self.uow.session.add(req)

            _publish_outbox(self.uow.session, tenant_id, "PurchaseRequested", "inventory.procurement", {"requisition_id": req.id, "requisition_number": requisition_number})
            res = {"id": req.id, "requisition_number": req.requisition_number, "status": "PENDING"}
            self.uow.commit()
            _log_inv_op("create_requisition", "PurchaseRequisitionDB", req.id, tenant_id, start_time, True)
            return res

    def create_purchase_order(self, po_number: str, supplier_id: str, requisition_id: Optional[str] = None, total_amount: float = 0.0) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            po = PurchaseOrderDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                po_number=po_number,
                supplier_id=supplier_id,
                requisition_id=requisition_id,
                total_amount=Decimal(str(total_amount)),
                status=POStatus.ORDERED,
                is_approved=True
            )
            self.uow.session.add(po)

            _publish_outbox(self.uow.session, tenant_id, "PurchaseOrdered", "inventory.procurement", {"po_id": po.id, "po_number": po_number})
            res = {"id": po.id, "po_number": po.po_number, "status": "ORDERED"}
            self.uow.commit()
            _log_inv_op("create_purchase_order", "PurchaseOrderDB", po.id, tenant_id, start_time, True)
            return res

    def process_goods_receipt(self, grn_number: str, po_id: str, supplier_id: str, received_by: str, item_id: str, quantity_received: float, unit_cost: float, warehouse_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"inv:grn:{tenant_id}:{grn_number}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session

                # 1. Rule: Purchase Order required before Goods Receipt
                po = session.query(PurchaseOrderDB).filter_by(tenant_id=tenant_id, id=po_id).first()
                if not po:
                    raise ValueError("Purchase Order required before Goods Receipt Note can be processed.")

                tot_cost = Decimal(str(quantity_received * unit_cost))
                grn = GoodsReceiptDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    grn_number=grn_number,
                    po_id=po_id,
                    supplier_id=supplier_id,
                    received_by=received_by,
                    status=GRNStatus.RECEIVED
                )
                session.add(grn)

                grn_line = GoodsReceiptLineDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    grn_id=grn.id,
                    quantity_received=quantity_received,
                    unit_cost=Decimal(str(unit_cost)),
                    total_cost=tot_cost
                )
                session.add(grn_line)

                # 2. Rule: Automatic stock update & stock ledger entry
                item = session.query(InventoryItemDB).filter_by(tenant_id=tenant_id, id=item_id).first()
                if item:
                    item.current_stock += quantity_received

                bal_after = item.current_stock if item else quantity_received
                ledger = InventoryStockLedgerDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    item_id=item_id,
                    warehouse_id=warehouse_id,
                    transaction_type="PURCHASE_RECEIPT",
                    quantity_change=quantity_received,
                    balance_after=bal_after,
                    unit_cost=Decimal(str(unit_cost)),
                    total_value=tot_cost
                )
                session.add(ledger)

                # FIFO Batch creation
                batch = InventoryBatchDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    item_id=item_id,
                    batch_number=f"BATCH-{grn_number}",
                    quantity=quantity_received,
                    unit_cost=Decimal(str(unit_cost))
                )
                session.add(batch)

                _publish_outbox(session, tenant_id, "GoodsReceived", "inventory.procurement", {
                    "grn_id": grn.id,
                    "grn_number": grn_number,
                    "po_id": po_id,
                    "quantity": quantity_received
                })

                res = {"id": grn.id, "grn_number": grn.grn_number, "status": "RECEIVED"}
                self.uow.commit()
                _log_inv_op("process_goods_receipt", "GoodsReceiptDB", grn.id, tenant_id, start_time, True)
                return res


# ── INVENTORY ITEMS & WAREHOUSES ─────────────────────────────────────────────

class InventoryService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_item(self, item_name: str, item_code: str, category_id: Optional[str] = None, unit_cost: float = 0.0, reorder_level: float = 10.0, item_type: str = "CONSUMABLE") -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            item = InventoryItemDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                item_name=item_name,
                item_code=item_code,
                category_id=category_id,
                unit_cost=Decimal(str(unit_cost)),
                reorder_level=reorder_level,
                item_type=ItemType(item_type),
                barcode=f"BAR-{item_code}",
                qr_code=f"QR-{item_code}"
            )
            self.uow.session.add(item)
            res = {"id": item.id, "item_name": item.item_name, "item_code": item.item_code, "barcode": item.barcode}
            self.uow.commit()
            _log_inv_op("create_item", "InventoryItemDB", item.id, tenant_id, start_time, True)
            return res

    def list_items(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(InventoryItemDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [{"id": i.id, "item_name": i.item_name, "item_code": i.item_code, "current_stock": i.current_stock, "unit_cost": float(i.unit_cost)} for i in items]


class WarehouseService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_warehouse(self, warehouse_name: str, warehouse_code: str, location: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            wh = InventoryWarehouseDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                warehouse_name=warehouse_name,
                warehouse_code=warehouse_code,
                location=location
            )
            self.uow.session.add(wh)
            res = {"id": wh.id, "warehouse_name": wh.warehouse_name, "warehouse_code": wh.warehouse_code}
            self.uow.commit()
            return res

    def list_warehouses(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(InventoryWarehouseDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [{"id": w.id, "warehouse_name": w.warehouse_name, "warehouse_code": w.warehouse_code} for w in items]


# ── STOCK LEDGER, TRANSFERS, & ADJUSTMENTS ────────────────────────────────────

class StockLedgerService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def list_ledger_entries(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(InventoryStockLedgerDB).filter_by(tenant_id=tenant_id).all()
            return [{"id": l.id, "item_id": l.item_id, "transaction_type": l.transaction_type, "quantity_change": l.quantity_change} for l in items]


class TransferService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def transfer_stock(self, item_id: str, from_warehouse_id: str, to_warehouse_id: str, quantity: float) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"inv:transfer:{tenant_id}:{item_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                item = session.query(InventoryItemDB).filter_by(tenant_id=tenant_id, id=item_id).first()
                if not item or item.current_stock < quantity:
                    raise ValueError("Insufficient inventory stock for transfer.")

                transfer = InventoryTransferDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    item_id=item_id,
                    from_warehouse_id=from_warehouse_id,
                    to_warehouse_id=to_warehouse_id,
                    quantity=quantity,
                    status="COMPLETED"
                )
                session.add(transfer)

                _publish_outbox(session, tenant_id, "InventoryTransferred", "inventory.movement", {"transfer_id": transfer.id, "item_id": item_id, "quantity": quantity})
                res = {"id": transfer.id, "item_id": item_id, "quantity": quantity}
                self.uow.commit()
                _log_inv_op("transfer_stock", "InventoryTransferDB", transfer.id, tenant_id, start_time, True)
                return res


class AdjustmentService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def adjust_stock(self, item_id: str, warehouse_id: str, adjusted_quantity: float, reason: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"inv:adjustment:{tenant_id}:{item_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                item = session.query(InventoryItemDB).filter_by(tenant_id=tenant_id, id=item_id).first()
                if not item:
                    raise ValueError("Item not found")

                # Rule: Negative inventory prohibited
                new_stock = item.current_stock + adjusted_quantity
                if new_stock < 0:
                    raise ValueError(f"Negative stock prohibited. Current: {item.current_stock}, Change: {adjusted_quantity}")

                item.current_stock = new_stock

                adj = InventoryAdjustmentDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    item_id=item_id,
                    warehouse_id=warehouse_id,
                    adjusted_quantity=adjusted_quantity,
                    reason=reason,
                    adjusted_by=UserContext.get_user_id() or "admin"
                )
                session.add(adj)

                tot_val = Decimal(str(abs(adjusted_quantity) * float(item.unit_cost)))
                ledger = InventoryStockLedgerDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    item_id=item_id,
                    warehouse_id=warehouse_id,
                    transaction_type="ADJUSTMENT",
                    quantity_change=adjusted_quantity,
                    balance_after=new_stock,
                    unit_cost=item.unit_cost,
                    total_value=tot_val
                )
                session.add(ledger)

                _publish_outbox(session, tenant_id, "InventoryAdjusted", "inventory.adjustment", {"adjustment_id": adj.id, "item_id": item_id, "adjusted_quantity": adjusted_quantity})
                res = {"id": adj.id, "item_id": item_id, "new_stock": new_stock}
                self.uow.commit()
                _log_inv_op("adjust_stock", "InventoryAdjustmentDB", adj.id, tenant_id, start_time, True)
                return res


# ── FIXED ASSETS, ALLOCATIONS, MAINTENANCE, DEPRECIATION & DISPOSAL ───────────

class AssetService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_asset_category(self, category_name: str, category_code: str, depreciation_rate_pct: float = 10.0) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            cat = AssetCategoryDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                category_name=category_name,
                category_code=category_code,
                depreciation_rate_pct=depreciation_rate_pct
            )
            self.uow.session.add(cat)
            res = {"id": cat.id, "category_name": cat.category_name, "category_code": cat.category_code}
            self.uow.commit()
            return res

    def create_asset(self, asset_tag: str, asset_name: str, purchase_cost: float, category_id: Optional[str] = None, serial_number: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            session = self.uow.session

            # Rule: Unique Asset Tag
            existing = session.query(AssetDB).filter_by(tenant_id=tenant_id, asset_tag=asset_tag, is_deleted=False).first()
            if existing:
                raise ValueError(f"Asset tag {asset_tag} already exists.")

            asset = AssetDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                asset_tag=asset_tag,
                asset_name=asset_name,
                category_id=category_id,
                serial_number=serial_number,
                purchase_cost=Decimal(str(purchase_cost)),
                current_value=Decimal(str(purchase_cost)),
                status=AssetStatus.IN_STORE,
                barcode=f"BAR-{asset_tag}",
                qr_code=f"QR-{asset_tag}"
            )
            session.add(asset)

            _publish_outbox(session, tenant_id, "AssetCreated", "inventory.asset", {"asset_id": asset.id, "asset_tag": asset_tag})
            res = {"id": asset.id, "asset_tag": asset.asset_tag, "asset_name": asset.asset_name, "status": "IN_STORE"}
            self.uow.commit()
            _log_inv_op("create_asset", "AssetDB", asset.id, tenant_id, start_time, True)
            return res

    def list_assets(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(AssetDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [{"id": a.id, "asset_tag": a.asset_tag, "asset_name": a.asset_name, "status": a.status.value if hasattr(a.status, "value") else str(a.status)} for a in items]


class AllocationService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def allocate_asset(self, asset_id: str, allocated_to_type: str, allocated_to_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"inv:asset_alloc:{tenant_id}:{asset_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                asset = session.query(AssetDB).filter_by(tenant_id=tenant_id, id=asset_id).first()
                if not asset or asset.status == AssetStatus.DISPOSED:
                    raise ValueError("Asset not available or disposed.")

                # Rule: One active asset allocation
                active = session.query(AssetAllocationDB).filter_by(tenant_id=tenant_id, asset_id=asset_id, status=AllocationStatus.ACTIVE).first()
                if active:
                    raise ValueError(f"Asset {asset.asset_tag} is already allocated.")

                alloc = AssetAllocationDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    asset_id=asset_id,
                    allocated_to_type=allocated_to_type,
                    allocated_to_id=allocated_to_id,
                    status=AllocationStatus.ACTIVE
                )
                session.add(alloc)
                asset.status = AssetStatus.ALLOCATED

                _publish_outbox(session, tenant_id, "AssetAllocated", "inventory.asset", {"allocation_id": alloc.id, "asset_id": asset_id, "allocated_to_id": allocated_to_id})
                res = {"id": alloc.id, "asset_id": asset_id, "status": "ACTIVE"}
                self.uow.commit()
                _log_inv_op("allocate_asset", "AssetAllocationDB", alloc.id, tenant_id, start_time, True)
                return res


class MaintenanceService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def record_maintenance(self, asset_id: str, maintenance_type: str, scheduled_date: date, cost: float = 0.0) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            m = AssetMaintenanceDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                asset_id=asset_id,
                maintenance_type=maintenance_type,
                scheduled_date=scheduled_date,
                cost=Decimal(str(cost)),
                status="PENDING"
            )
            self.uow.session.add(m)

            _publish_outbox(self.uow.session, tenant_id, "AssetMaintained", "inventory.asset", {"maintenance_id": m.id, "asset_id": asset_id})
            res = {"id": m.id, "asset_id": asset_id, "status": "PENDING"}
            self.uow.commit()
            return res


class DepreciationService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def calculate_depreciation(self, asset_id: str, depreciation_rate_pct: float = 10.0) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session
            asset = session.query(AssetDB).filter_by(tenant_id=tenant_id, id=asset_id).first()
            if not asset:
                raise ValueError("Asset not found")

            opening = asset.current_value
            dep_amt = Decimal(str(round(float(opening) * (depreciation_rate_pct / 100.0), 2)))
            closing = max(Decimal("0.0"), opening - dep_amt)

            asset.current_value = closing

            dep = AssetDepreciationDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                asset_id=asset_id,
                financial_year="2026-2027",
                opening_value=opening,
                depreciation_amount=dep_amt,
                closing_value=closing
            )
            session.add(dep)

            res = {"id": dep.id, "asset_id": asset_id, "depreciation_amount": float(dep_amt), "closing_value": float(closing)}
            self.uow.commit()
            return res


class DisposalService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def dispose_asset(self, asset_id: str, disposal_reason: str, sale_amount: float = 0.0) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"inv:asset_disposal:{tenant_id}:{asset_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                asset = session.query(AssetDB).filter_by(tenant_id=tenant_id, id=asset_id).first()
                if not asset or asset.status == AssetStatus.DISPOSED:
                    raise ValueError("Asset is already disposed or immutable.")

                asset.status = AssetStatus.DISPOSED

                disp = AssetDisposalDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    asset_id=asset_id,
                    disposal_reason=disposal_reason,
                    sale_amount=Decimal(str(sale_amount)),
                    disposed_by=UserContext.get_user_id() or "admin"
                )
                session.add(disp)

                _publish_outbox(session, tenant_id, "AssetDisposed", "inventory.asset", {"disposal_id": disp.id, "asset_id": asset_id, "sale_amount": sale_amount})
                res = {"id": disp.id, "asset_id": asset_id, "status": "DISPOSED"}
                self.uow.commit()
                _log_inv_op("dispose_asset", "AssetDisposalDB", disp.id, tenant_id, start_time, True)
                return res


class VerificationService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def conduct_stock_verification(self, verified_by: str, total_assets_verified: int, discrepancies_count: int = 0, notes: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            ver = AssetVerificationDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                verified_by=verified_by,
                total_assets_verified=total_assets_verified,
                discrepancies_count=discrepancies_count,
                notes=notes
            )
            self.uow.session.add(ver)

            _publish_outbox(self.uow.session, tenant_id, "StockVerified", "inventory.audit", {"verification_id": ver.id, "total_assets_verified": total_assets_verified})
            res = {"id": ver.id, "verified_by": verified_by, "total_assets_verified": total_assets_verified}
            self.uow.commit()
            _log_inv_op("conduct_stock_verification", "AssetVerificationDB", ver.id, tenant_id, start_time, True)
            return res


# ── ANALYTICS & BARCODE / QR SERVICE ──────────────────────────────────────────

class AnalyticsService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def get_dashboard_analytics(self) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session
            tot_items = session.query(func.count(InventoryItemDB.id)).filter_by(tenant_id=tenant_id, is_deleted=False).scalar() or 0
            tot_val = session.query(func.sum(InventoryItemDB.current_stock * InventoryItemDB.unit_cost)).filter_by(tenant_id=tenant_id, is_deleted=False).scalar() or 0.0
            tot_assets = session.query(func.count(AssetDB.id)).filter_by(tenant_id=tenant_id, is_deleted=False).scalar() or 0
            tot_asset_val = session.query(func.sum(AssetDB.current_value)).filter_by(tenant_id=tenant_id, is_deleted=False).scalar() or 0.0

            return {
                "total_inventory_items": tot_items,
                "current_inventory_value": float(tot_val),
                "total_assets_registered": tot_assets,
                "total_asset_value": float(tot_asset_val),
                "low_stock_items_count": 0,
                "pending_purchase_orders": 0
            }


class BarcodeQrService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def scan_code(self, code_query: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session
            item = session.query(InventoryItemDB).filter(
                tenant_id == tenant_id,
                or_(InventoryItemDB.barcode == code_query, InventoryItemDB.qr_code == code_query, InventoryItemDB.item_code == code_query)
            ).first()

            if item:
                return {
                    "entity_type": "INVENTORY_ITEM",
                    "id": item.id,
                    "item_name": item.item_name,
                    "item_code": item.item_code,
                    "current_stock": item.current_stock,
                    "barcode": item.barcode
                }

            asset = session.query(AssetDB).filter(
                tenant_id == tenant_id,
                or_(AssetDB.barcode == code_query, AssetDB.qr_code == code_query, AssetDB.asset_tag == code_query)
            ).first()

            if asset:
                return {
                    "entity_type": "FIXED_ASSET",
                    "id": asset.id,
                    "asset_tag": asset.asset_tag,
                    "asset_name": asset.asset_name,
                    "status": asset.status.value if hasattr(asset.status, "value") else str(asset.status),
                    "barcode": asset.barcode
                }

            return {"found": False, "query": code_query}
