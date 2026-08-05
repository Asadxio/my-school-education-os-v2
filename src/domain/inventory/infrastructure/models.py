"""
Phase 3.3 — Milestone 12: Inventory, Procurement & Asset Management Engine
SQLAlchemy Domain Models (all inheriting BaseEntity for Multi-Tenant RLS, OCC, Soft Delete, Audit)
"""

import uuid
from datetime import datetime, date, time, UTC
from enum import Enum as PyEnum
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time as SQLTime, Enum as SQLEnum, ForeignKey, JSON, Text, Numeric
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, BaseEntity


# ── M12 ENUMS ─────────────────────────────────────────────────────────────────

class RequisitionStatus(str, PyEnum):
    DRAFT = "DRAFT"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class POStatus(str, PyEnum):
    DRAFT = "DRAFT"
    ORDERED = "ORDERED"
    PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"


class GRNStatus(str, PyEnum):
    RECEIVED = "RECEIVED"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


class ItemType(str, PyEnum):
    CONSUMABLE = "CONSUMABLE"
    ASSET = "ASSET"


class MovementType(str, PyEnum):
    IN = "IN"
    OUT = "OUT"
    TRANSFER = "TRANSFER"
    ADJUSTMENT = "ADJUSTMENT"


class AssetStatus(str, PyEnum):
    IN_STORE = "IN_STORE"
    ALLOCATED = "ALLOCATED"
    UNDER_REPAIR = "UNDER_REPAIR"
    DISPOSED = "DISPOSED"
    LOST = "LOST"


class AllocationStatus(str, PyEnum):
    ACTIVE = "ACTIVE"
    RETURNED = "RETURNED"


# ── 1. SUPPLIERS & PROCUREMENT ───────────────────────────────────────────────

class SupplierDB(BaseEntity):
    """Vendor / Supplier master record."""
    __tablename__ = "inv_suppliers_v2"

    supplier_name = Column(String(200), nullable=False, index=True)
    supplier_code = Column(String(50), nullable=False, unique=True, index=True)
    contact_person = Column(String(150), nullable=True)
    email = Column(String(150), nullable=True, index=True)
    phone = Column(String(30), nullable=True)
    address = Column(Text, nullable=True)
    tax_id = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)


class SupplierContactDB(BaseEntity):
    """Supplier contact person directory."""
    __tablename__ = "inv_supplier_contacts_v2"

    supplier_id = Column(String, ForeignKey("inv_suppliers_v2.id"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    email = Column(String(150), nullable=True)
    phone = Column(String(30), nullable=True)
    designation = Column(String(100), nullable=True)


class PurchaseRequisitionDB(BaseEntity):
    """Internal purchase requisition request."""
    __tablename__ = "inv_purchase_requisitions_v2"

    requisition_number = Column(String(100), nullable=False, unique=True, index=True)
    requested_by = Column(String, nullable=False, index=True)
    department_id = Column(String, nullable=True, index=True)
    request_date = Column(Date, default=lambda: date.today(), nullable=False)
    status = Column(SQLEnum(RequisitionStatus), default=RequisitionStatus.PENDING, nullable=False)
    remarks = Column(Text, nullable=True)


class PurchaseRequisitionLineDB(BaseEntity):
    """Line item for purchase requisition."""
    __tablename__ = "inv_purchase_requisition_lines_v2"

    requisition_id = Column(String, ForeignKey("inv_purchase_requisitions_v2.id"), nullable=False, index=True)
    item_name = Column(String(200), nullable=False)
    quantity = Column(Float, default=1.0, nullable=False)
    estimated_unit_cost = Column(Numeric(12, 2), default=0.0, nullable=False)
    total_cost = Column(Numeric(14, 2), default=0.0, nullable=False)


class PurchaseOrderDB(BaseEntity):
    """External Purchase Order (PO)."""
    __tablename__ = "inv_purchase_orders_v2"

    po_number = Column(String(100), nullable=False, unique=True, index=True)
    requisition_id = Column(String, ForeignKey("inv_purchase_requisitions_v2.id"), nullable=True, index=True)
    supplier_id = Column(String, ForeignKey("inv_suppliers_v2.id"), nullable=False, index=True)
    order_date = Column(Date, default=lambda: date.today(), nullable=False)
    expected_delivery_date = Column(Date, nullable=True)
    status = Column(SQLEnum(POStatus), default=POStatus.ORDERED, nullable=False)
    total_amount = Column(Numeric(14, 2), default=0.0, nullable=False)
    is_approved = Column(Boolean, default=False, nullable=False)


class PurchaseOrderLineDB(BaseEntity):
    """Line item for Purchase Order."""
    __tablename__ = "inv_purchase_order_lines_v2"

    po_id = Column(String, ForeignKey("inv_purchase_orders_v2.id"), nullable=False, index=True)
    item_name = Column(String(200), nullable=False)
    quantity_ordered = Column(Float, nullable=False)
    quantity_received = Column(Float, default=0.0, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    total_price = Column(Numeric(14, 2), nullable=False)


class GoodsReceiptDB(BaseEntity):
    """Goods Receipt Note (GRN) on item delivery."""
    __tablename__ = "inv_goods_receipts_v2"

    grn_number = Column(String(100), nullable=False, unique=True, index=True)
    po_id = Column(String, ForeignKey("inv_purchase_orders_v2.id"), nullable=False, index=True)
    supplier_id = Column(String, ForeignKey("inv_suppliers_v2.id"), nullable=False, index=True)
    receipt_date = Column(Date, default=lambda: date.today(), nullable=False)
    received_by = Column(String, nullable=False)
    status = Column(SQLEnum(GRNStatus), default=GRNStatus.RECEIVED, nullable=False)
    notes = Column(Text, nullable=True)


class GoodsReceiptLineDB(BaseEntity):
    """Line item for Goods Receipt Note."""
    __tablename__ = "inv_goods_receipt_lines_v2"

    grn_id = Column(String, ForeignKey("inv_goods_receipts_v2.id"), nullable=False, index=True)
    po_line_id = Column(String, ForeignKey("inv_purchase_order_lines_v2.id"), nullable=True)
    quantity_received = Column(Float, nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=False)
    total_cost = Column(Numeric(14, 2), nullable=False)
    qc_status = Column(String(50), default="PASSED", nullable=False)


# ── 2. INVENTORY ITEMS, CATEGORIES, WAREHOUSES & STOCK LEDGER ────────────────

class InventoryCategoryDB(BaseEntity):
    """Inventory item category master."""
    __tablename__ = "inv_categories_v2"

    category_name = Column(String(150), nullable=False, index=True)
    category_code = Column(String(50), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)


class InventoryUnitDB(BaseEntity):
    """Unit of Measure (UOM)."""
    __tablename__ = "inv_units_v2"

    unit_name = Column(String(50), nullable=False)
    unit_symbol = Column(String(20), nullable=False, unique=True)


class InventoryItemDB(BaseEntity):
    """Inventory item master record."""
    __tablename__ = "inv_items_v2"

    item_name = Column(String(200), nullable=False, index=True)
    item_code = Column(String(50), nullable=False, unique=True, index=True)
    category_id = Column(String, ForeignKey("inv_categories_v2.id"), nullable=True, index=True)
    unit_id = Column(String, ForeignKey("inv_units_v2.id"), nullable=True)
    current_stock = Column(Float, default=0.0, nullable=False)
    reorder_level = Column(Float, default=10.0, nullable=False)
    unit_cost = Column(Numeric(12, 2), default=0.0, nullable=False)
    barcode = Column(String(100), nullable=True, index=True)
    qr_code = Column(String(255), nullable=True)
    item_type = Column(SQLEnum(ItemType), default=ItemType.CONSUMABLE, nullable=False)


class InventoryWarehouseDB(BaseEntity):
    """Central store or department warehouse."""
    __tablename__ = "inv_warehouses_v2"

    warehouse_name = Column(String(150), nullable=False, index=True)
    warehouse_code = Column(String(50), nullable=False, unique=True, index=True)
    location = Column(String(200), nullable=True)
    capacity = Column(Float, default=1000.0, nullable=False)


class InventoryLocationDB(BaseEntity):
    """Specific bin or rack location inside a warehouse."""
    __tablename__ = "inv_locations_v2"

    warehouse_id = Column(String, ForeignKey("inv_warehouses_v2.id"), nullable=False, index=True)
    aisle = Column(String(50), nullable=True)
    rack = Column(String(50), nullable=True)
    bin = Column(String(50), nullable=True)


class InventoryBatchDB(BaseEntity):
    """Batch tracking for FIFO inventory valuation."""
    __tablename__ = "inv_batches_v2"

    item_id = Column(String, ForeignKey("inv_items_v2.id"), nullable=False, index=True)
    batch_number = Column(String(100), nullable=False, index=True)
    manufacture_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    quantity = Column(Float, default=0.0, nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=False)


class InventoryMovementDB(BaseEntity):
    """Stock movement history."""
    __tablename__ = "inv_movements_v2"

    item_id = Column(String, ForeignKey("inv_items_v2.id"), nullable=False, index=True)
    warehouse_id = Column(String, ForeignKey("inv_warehouses_v2.id"), nullable=False, index=True)
    movement_type = Column(SQLEnum(MovementType), nullable=False)
    quantity = Column(Float, nullable=False)
    reference_number = Column(String(100), nullable=True)
    movement_date = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class InventoryAdjustmentDB(BaseEntity):
    """Stock adjustment / audit reconciliation."""
    __tablename__ = "inv_adjustments_v2"

    item_id = Column(String, ForeignKey("inv_items_v2.id"), nullable=False, index=True)
    warehouse_id = Column(String, ForeignKey("inv_warehouses_v2.id"), nullable=False, index=True)
    adjusted_quantity = Column(Float, nullable=False)
    reason = Column(String(200), nullable=False)
    adjustment_date = Column(Date, default=lambda: date.today(), nullable=False)
    adjusted_by = Column(String, nullable=False)


class InventoryStockLedgerDB(BaseEntity):
    """Append-only stock transaction ledger."""
    __tablename__ = "inv_stock_ledger_v2"

    item_id = Column(String, ForeignKey("inv_items_v2.id"), nullable=False, index=True)
    warehouse_id = Column(String, ForeignKey("inv_warehouses_v2.id"), nullable=False, index=True)
    transaction_type = Column(String(50), nullable=False)
    quantity_change = Column(Float, nullable=False)
    balance_after = Column(Float, nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=False)
    total_value = Column(Numeric(14, 2), nullable=False)


class InventoryTransferDB(BaseEntity):
    """Inter-warehouse stock transfer."""
    __tablename__ = "inv_transfers_v2"

    item_id = Column(String, ForeignKey("inv_items_v2.id"), nullable=False, index=True)
    from_warehouse_id = Column(String, ForeignKey("inv_warehouses_v2.id"), nullable=False, index=True)
    to_warehouse_id = Column(String, ForeignKey("inv_warehouses_v2.id"), nullable=False, index=True)
    quantity = Column(Float, nullable=False)
    transfer_date = Column(Date, default=lambda: date.today(), nullable=False)
    status = Column(String(50), default="COMPLETED", nullable=False)


class InventoryAuditDB(BaseEntity):
    """Immutable audit trail for all inventory operations."""
    __tablename__ = "inv_audits_v2"

    event_type = Column(String(100), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    entity_name = Column(String(100), nullable=False)
    entity_id = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


# ── 3. ASSETS & DEPRECIATION ──────────────────────────────────────────────────

class AssetCategoryDB(BaseEntity):
    """Asset class category with depreciation rate."""
    __tablename__ = "inv_asset_categories_v2"

    category_name = Column(String(150), nullable=False, index=True)
    category_code = Column(String(50), nullable=False, unique=True, index=True)
    depreciation_rate_pct = Column(Float, default=10.0, nullable=False)


class AssetDB(BaseEntity):
    """Fixed Asset Register record."""
    __tablename__ = "inv_assets_v2"

    asset_tag = Column(String(100), nullable=False, unique=True, index=True)
    asset_name = Column(String(200), nullable=False, index=True)
    category_id = Column(String, ForeignKey("inv_asset_categories_v2.id"), nullable=True, index=True)
    serial_number = Column(String(100), nullable=True)
    purchase_date = Column(Date, default=lambda: date.today(), nullable=False)
    purchase_cost = Column(Numeric(14, 2), nullable=False)
    current_value = Column(Numeric(14, 2), nullable=False)
    status = Column(SQLEnum(AssetStatus), default=AssetStatus.IN_STORE, nullable=False)
    location = Column(String(200), nullable=True)
    barcode = Column(String(100), nullable=True, index=True)
    qr_code = Column(String(255), nullable=True)


class AssetAllocationDB(BaseEntity):
    """Asset issuance to staff, student, room, or department."""
    __tablename__ = "inv_asset_allocations_v2"

    asset_id = Column(String, ForeignKey("inv_assets_v2.id"), nullable=False, index=True)
    allocated_to_type = Column(String(50), default="STAFF", nullable=False)
    allocated_to_id = Column(String, nullable=False, index=True)
    allocation_date = Column(Date, default=lambda: date.today(), nullable=False)
    return_date = Column(Date, nullable=True)
    status = Column(SQLEnum(AllocationStatus), default=AllocationStatus.ACTIVE, nullable=False)


class AssetTransferDB(BaseEntity):
    """Asset location transfer log."""
    __tablename__ = "inv_asset_transfers_v2"

    asset_id = Column(String, ForeignKey("inv_assets_v2.id"), nullable=False, index=True)
    from_location = Column(String(200), nullable=False)
    to_location = Column(String(200), nullable=False)
    transfer_date = Column(Date, default=lambda: date.today(), nullable=False)
    reason = Column(Text, nullable=True)


class AssetMaintenanceDB(BaseEntity):
    """Asset repair & servicing log."""
    __tablename__ = "inv_asset_maintenances_v2"

    asset_id = Column(String, ForeignKey("inv_assets_v2.id"), nullable=False, index=True)
    maintenance_type = Column(String(100), nullable=False)
    scheduled_date = Column(Date, nullable=False)
    completed_date = Column(Date, nullable=True)
    cost = Column(Numeric(12, 2), default=0.0, nullable=False)
    status = Column(String(50), default="PENDING", nullable=False)
    notes = Column(Text, nullable=True)


class AssetWarrantyDB(BaseEntity):
    """Asset warranty tracking."""
    __tablename__ = "inv_asset_warranties_v2"

    asset_id = Column(String, ForeignKey("inv_assets_v2.id"), nullable=False, index=True)
    provider = Column(String(150), nullable=False)
    warranty_start_date = Column(Date, nullable=False)
    warranty_end_date = Column(Date, nullable=False)
    terms = Column(Text, nullable=True)


class AssetDepreciationDB(BaseEntity):
    """Append-only annual asset depreciation entry."""
    __tablename__ = "inv_asset_depreciations_v2"

    asset_id = Column(String, ForeignKey("inv_assets_v2.id"), nullable=False, index=True)
    financial_year = Column(String(50), default="2026-2027", nullable=False)
    opening_value = Column(Numeric(14, 2), nullable=False)
    depreciation_amount = Column(Numeric(14, 2), nullable=False)
    closing_value = Column(Numeric(14, 2), nullable=False)
    calculated_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class AssetDisposalDB(BaseEntity):
    """Immutable asset disposal entry."""
    __tablename__ = "inv_asset_disposals_v2"

    asset_id = Column(String, ForeignKey("inv_assets_v2.id"), nullable=False, index=True)
    disposal_date = Column(Date, default=lambda: date.today(), nullable=False)
    disposal_reason = Column(Text, nullable=False)
    sale_amount = Column(Numeric(14, 2), default=0.0, nullable=False)
    disposed_by = Column(String, nullable=False)
    status = Column(String(50), default="DISPOSED", nullable=False)


class AssetVerificationDB(BaseEntity):
    """Physical stock verification count audit."""
    __tablename__ = "inv_asset_verifications_v2"

    verification_date = Column(Date, default=lambda: date.today(), nullable=False)
    verified_by = Column(String, nullable=False)
    total_assets_verified = Column(Integer, default=0, nullable=False)
    discrepancies_count = Column(Integer, default=0, nullable=False)
    notes = Column(Text, nullable=True)


class InventorySettingsDB(BaseEntity):
    """Inventory domain tenant configuration."""
    __tablename__ = "inv_settings_v2"

    fifo_enabled = Column(Boolean, default=True, nullable=False)
    allow_negative_stock = Column(Boolean, default=False, nullable=False)
    auto_po_approval_threshold = Column(Numeric(14, 2), default=50000.0, nullable=False)
