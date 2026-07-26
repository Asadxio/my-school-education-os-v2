"""
Phase 3E-D: Inventory Management Engine – SQLAlchemy Models
CTO-Approved Architecture:
  Asset Master | Consumables | Vendors | Procurement (PO) |
  GRN | Stock Movements | Store Transfers | Stock Audits |
  Asset Issue/Return | Depreciation | Barcode/QR | Finance hooks
"""

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Date,
    Text, Numeric, ForeignKey, Enum as SAEnum
)
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from src.shared.events.outbox import Base


def _uuid() -> str:
    return str(uuid.uuid4())


from enum import Enum as PyEnum


class ItemType(str, PyEnum):
    ASSET = "ASSET"
    CONSUMABLE = "CONSUMABLE"


class ItemStatus(str, PyEnum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    DISCONTINUED = "DISCONTINUED"


class AssetCondition(str, PyEnum):
    NEW = "NEW"
    GOOD = "GOOD"
    FAIR = "FAIR"
    POOR = "POOR"
    SCRAPPED = "SCRAPPED"


class AssetStatus(str, PyEnum):
    IN_STORE = "IN_STORE"
    ISSUED = "ISSUED"
    UNDER_REPAIR = "UNDER_REPAIR"
    DISPOSED = "DISPOSED"
    LOST = "LOST"


class ProcurementStatus(str, PyEnum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ORDERED = "ORDERED"
    PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"


class GRNStatus(str, PyEnum):
    PENDING = "PENDING"
    INSPECTED = "INSPECTED"
    ACCEPTED = "ACCEPTED"
    PARTIALLY_ACCEPTED = "PARTIALLY_ACCEPTED"
    REJECTED = "REJECTED"


class StockMovementType(str, PyEnum):
    RECEIPT = "RECEIPT"
    ISSUE = "ISSUE"
    RETURN = "RETURN"
    TRANSFER = "TRANSFER"
    ADJUSTMENT = "ADJUSTMENT"
    DISPOSAL = "DISPOSAL"


class AuditStatus(str, PyEnum):
    PLANNED = "PLANNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    DISCREPANCY_FOUND = "DISCREPANCY_FOUND"


class DepreciationMethod(str, PyEnum):
    STRAIGHT_LINE = "STRAIGHT_LINE"
    WRITTEN_DOWN_VALUE = "WRITTEN_DOWN_VALUE"
    UNITS_OF_PRODUCTION = "UNITS_OF_PRODUCTION"


# ── Vendor ────────────────────────────────────────────────────────────────────

class VendorModel(Base):
    """Supplier/vendor master. Shared across procurement and maintenance."""
    __tablename__ = "inventory_vendors"

    id = Column(String, primary_key=True, default=_uuid)
    vendor_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    contact_person = Column(String(120), nullable=True)
    email = Column(String(120), nullable=True)
    phone = Column(String(30), nullable=True)
    address = Column(Text, nullable=True)
    gstin = Column(String(20), nullable=True)        # GST / Tax ID
    pan = Column(String(20), nullable=True)
    bank_account = Column(String(60), nullable=True)
    bank_ifsc = Column(String(20), nullable=True)
    payment_terms_days = Column(Integer, default=30)
    rating = Column(Float, default=5.0)              # 1-5 vendor rating
    is_active = Column(Boolean, default=True)
    blacklisted = Column(Boolean, default=False)
    blacklist_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    purchase_orders = relationship("PurchaseOrderModel", back_populates="vendor")


# ── Store ─────────────────────────────────────────────────────────────────────

class StoreModel(Base):
    """Physical store / warehouse location."""
    __tablename__ = "inventory_stores"

    id = Column(String, primary_key=True, default=_uuid)
    store_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    location = Column(String(200), nullable=True)
    manager_id = Column(String, nullable=True)      # Staff user ID
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    stock_ledger = relationship("StockLedgerModel", back_populates="store")


# ── Item Master ───────────────────────────────────────────────────────────────

class ItemMasterModel(Base):
    """
    Canonical item catalogue — both assets and consumables.
    Barcode/QR support via item_code and barcode fields.
    """
    __tablename__ = "inventory_items"

    id = Column(String, primary_key=True, default=_uuid)
    item_code = Column(String(40), unique=True, nullable=False)  # Barcode / SKU
    barcode = Column(String(100), nullable=True, index=True)     # EAN / QR value
    qr_data = Column(Text, nullable=True)                        # JSON QR payload
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    item_type = Column(SAEnum(ItemType), nullable=False)
    category = Column(String(80), nullable=True)
    sub_category = Column(String(80), nullable=True)
    unit_of_measure = Column(String(20), default="PCS")           # PCS / KG / LTR etc.
    standard_cost = Column(Numeric(12, 2), default=0)
    reorder_level = Column(Integer, default=0)
    reorder_quantity = Column(Integer, default=0)
    minimum_stock = Column(Integer, default=0)
    maximum_stock = Column(Integer, nullable=True)
    hsn_code = Column(String(20), nullable=True)                  # GST/HSN for finance
    is_depreciable = Column(Boolean, default=False)               # Assets only
    depreciation_rate = Column(Float, nullable=True)
    depreciation_method = Column(SAEnum(DepreciationMethod), nullable=True)
    useful_life_years = Column(Integer, nullable=True)
    status = Column(SAEnum(ItemStatus), default=ItemStatus.ACTIVE)
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    assets = relationship("AssetModel", back_populates="item")
    stock_ledger = relationship("StockLedgerModel", back_populates="item")
    po_lines = relationship("POLineItemModel", back_populates="item")


# ── Stock Ledger ──────────────────────────────────────────────────────────────

class StockLedgerModel(Base):
    """
    Current stock balance per item per store.
    Updated atomically with every StockMovementModel entry.
    """
    __tablename__ = "inventory_stock_ledger"

    id = Column(String, primary_key=True, default=_uuid)
    store_id = Column(String, ForeignKey("inventory_stores.id"), nullable=False)
    item_id = Column(String, ForeignKey("inventory_items.id"), nullable=False)
    quantity_on_hand = Column(Numeric(12, 3), default=0)
    quantity_reserved = Column(Numeric(12, 3), default=0)   # Pending orders
    quantity_in_transit = Column(Numeric(12, 3), default=0) # Open GRNs
    valuation_amount = Column(Numeric(14, 2), default=0)    # Finance hook: total value
    last_movement_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    store = relationship("StoreModel", back_populates="stock_ledger")
    item = relationship("ItemMasterModel", back_populates="stock_ledger")


# ── Asset Model ───────────────────────────────────────────────────────────────

class AssetModel(Base):
    """
    Individual serialised asset instance.
    Each unit gets its own record with unique asset_tag / serial.
    Supports full lifecycle: IN_STORE → ISSUED → UNDER_REPAIR → DISPOSED/LOST.
    """
    __tablename__ = "inventory_assets"

    id = Column(String, primary_key=True, default=_uuid)
    item_id = Column(String, ForeignKey("inventory_items.id"), nullable=False)
    store_id = Column(String, ForeignKey("inventory_stores.id"), nullable=True)
    asset_tag = Column(String(60), unique=True, nullable=False)  # QR / barcode tag
    serial_number = Column(String(100), nullable=True)
    make = Column(String(80), nullable=True)
    model_number = Column(String(80), nullable=True)

    # Procurement metadata
    purchase_date = Column(Date, nullable=True)
    purchase_cost = Column(Numeric(12, 2), nullable=True)
    supplier_id = Column(String, ForeignKey("inventory_vendors.id"), nullable=True)
    invoice_reference = Column(String(80), nullable=True)
    warranty_expiry = Column(Date, nullable=True)
    insurance_expiry = Column(Date, nullable=True)

    # Depreciation readiness
    depreciation_method = Column(SAEnum(DepreciationMethod), nullable=True)
    depreciation_rate = Column(Float, nullable=True)
    useful_life_years = Column(Integer, nullable=True)
    accumulated_depreciation = Column(Numeric(12, 2), default=0)
    book_value = Column(Numeric(12, 2), nullable=True)           # Finance hook
    last_depreciation_date = Column(Date, nullable=True)

    # Lifecycle
    condition = Column(SAEnum(AssetCondition), default=AssetCondition.NEW)
    status = Column(SAEnum(AssetStatus), default=AssetStatus.IN_STORE)
    location_description = Column(String(200), nullable=True)
    disposed_at = Column(DateTime, nullable=True)
    disposal_reason = Column(Text, nullable=True)
    disposal_proceeds = Column(Numeric(12, 2), nullable=True)    # Finance hook

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    item = relationship("ItemMasterModel", back_populates="assets")
    issue_records = relationship("AssetIssueModel", back_populates="asset")


# ── Asset Issue / Return ──────────────────────────────────────────────────────

class AssetIssueModel(Base):
    """
    Tracks asset issuance and return. One active issue per asset at a time.
    Supports cross-domain: issued_to_id can be student, staff, department.
    """
    __tablename__ = "inventory_asset_issues"

    id = Column(String, primary_key=True, default=_uuid)
    asset_id = Column(String, ForeignKey("inventory_assets.id"), nullable=False)
    issued_to_id = Column(String, nullable=False)           # student_id / staff_id / dept_id
    issued_to_type = Column(String(20), nullable=False)     # STUDENT / STAFF / DEPARTMENT
    issued_by = Column(String, nullable=True)               # Store manager user ID
    issued_at = Column(DateTime, default=datetime.utcnow)
    expected_return_date = Column(Date, nullable=True)
    actual_return_date = Column(Date, nullable=True)
    condition_at_issue = Column(SAEnum(AssetCondition), nullable=True)
    condition_at_return = Column(SAEnum(AssetCondition), nullable=True)
    received_by = Column(String, nullable=True)
    is_returned = Column(Boolean, default=False)
    return_remarks = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    asset = relationship("AssetModel", back_populates="issue_records")


# ── Purchase Order ────────────────────────────────────────────────────────────

class PurchaseOrderModel(Base):
    """
    Procurement PO lifecycle: DRAFT → SUBMITTED → APPROVED → ORDERED → RECEIVED.
    Finance integration hook via total_amount and finance_reference.
    """
    __tablename__ = "inventory_purchase_orders"

    id = Column(String, primary_key=True, default=_uuid)
    po_number = Column(String(40), unique=True, nullable=False)
    vendor_id = Column(String, ForeignKey("inventory_vendors.id"), nullable=False)
    store_id = Column(String, ForeignKey("inventory_stores.id"), nullable=False)
    status = Column(SAEnum(ProcurementStatus), default=ProcurementStatus.DRAFT)
    order_date = Column(Date, nullable=True)
    expected_delivery_date = Column(Date, nullable=True)
    total_amount = Column(Numeric(14, 2), default=0)         # Finance hook
    tax_amount = Column(Numeric(12, 2), default=0)
    discount_amount = Column(Numeric(12, 2), default=0)
    grand_total = Column(Numeric(14, 2), default=0)
    payment_terms_days = Column(Integer, default=30)
    finance_reference = Column(String(80), nullable=True)    # Finance module journal ref
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    vendor = relationship("VendorModel", back_populates="purchase_orders")
    line_items = relationship("POLineItemModel", back_populates="purchase_order")
    grns = relationship("GoodsReceiptModel", back_populates="purchase_order")


class POLineItemModel(Base):
    """Individual line item in a Purchase Order."""
    __tablename__ = "inventory_po_line_items"

    id = Column(String, primary_key=True, default=_uuid)
    po_id = Column(String, ForeignKey("inventory_purchase_orders.id"), nullable=False)
    item_id = Column(String, ForeignKey("inventory_items.id"), nullable=False)
    quantity_ordered = Column(Numeric(12, 3), nullable=False)
    quantity_received = Column(Numeric(12, 3), default=0)
    unit_price = Column(Numeric(12, 2), nullable=False)
    tax_rate = Column(Float, default=0.0)
    discount_rate = Column(Float, default=0.0)
    line_total = Column(Numeric(14, 2), default=0)
    specification = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    purchase_order = relationship("PurchaseOrderModel", back_populates="line_items")
    item = relationship("ItemMasterModel", back_populates="po_lines")
    grn_lines = relationship("GRNLineItemModel", back_populates="po_line")


# ── Goods Receipt Note (GRN) ──────────────────────────────────────────────────

class GoodsReceiptModel(Base):
    """
    GRN: Inbound goods receipt against a PO.
    Lifecycle: PENDING → INSPECTED → ACCEPTED / PARTIALLY_ACCEPTED / REJECTED.
    """
    __tablename__ = "inventory_grns"

    id = Column(String, primary_key=True, default=_uuid)
    grn_number = Column(String(40), unique=True, nullable=False)
    po_id = Column(String, ForeignKey("inventory_purchase_orders.id"), nullable=False)
    store_id = Column(String, ForeignKey("inventory_stores.id"), nullable=False)
    vendor_invoice_number = Column(String(80), nullable=True)
    vendor_invoice_date = Column(Date, nullable=True)
    status = Column(SAEnum(GRNStatus), default=GRNStatus.PENDING)
    received_by = Column(String, nullable=True)
    received_at = Column(DateTime, default=datetime.utcnow)
    inspected_by = Column(String, nullable=True)
    inspected_at = Column(DateTime, nullable=True)
    inspection_remarks = Column(Text, nullable=True)
    total_received_value = Column(Numeric(14, 2), default=0)  # Finance hook
    finance_reference = Column(String(80), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    purchase_order = relationship("PurchaseOrderModel", back_populates="grns")
    line_items = relationship("GRNLineItemModel", back_populates="grn")


class GRNLineItemModel(Base):
    """Individual received-quantity line in a GRN."""
    __tablename__ = "inventory_grn_line_items"

    id = Column(String, primary_key=True, default=_uuid)
    grn_id = Column(String, ForeignKey("inventory_grns.id"), nullable=False)
    po_line_id = Column(String, ForeignKey("inventory_po_line_items.id"), nullable=True)
    item_id = Column(String, ForeignKey("inventory_items.id"), nullable=False)
    quantity_received = Column(Numeric(12, 3), nullable=False)
    quantity_accepted = Column(Numeric(12, 3), default=0)
    quantity_rejected = Column(Numeric(12, 3), default=0)
    unit_price = Column(Numeric(12, 2), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    batch_number = Column(String(60), nullable=True)
    expiry_date = Column(Date, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    grn = relationship("GoodsReceiptModel", back_populates="line_items")
    po_line = relationship("POLineItemModel", back_populates="grn_lines")


# ── Stock Movement ────────────────────────────────────────────────────────────

class StockMovementModel(Base):
    """
    Immutable double-entry stock movement ledger.
    Every inbound/outbound/transfer event generates an entry.
    Finance hook: each movement records unit_cost for valuation.
    """
    __tablename__ = "inventory_stock_movements"

    id = Column(String, primary_key=True, default=_uuid)
    movement_type = Column(SAEnum(StockMovementType), nullable=False)
    item_id = Column(String, ForeignKey("inventory_items.id"), nullable=False)
    from_store_id = Column(String, ForeignKey("inventory_stores.id"), nullable=True)
    to_store_id = Column(String, ForeignKey("inventory_stores.id"), nullable=True)
    quantity = Column(Numeric(12, 3), nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=True)        # Finance valuation
    total_cost = Column(Numeric(14, 2), nullable=True)
    reference_type = Column(String(30), nullable=True)       # GRN / PO / ISSUE / AUDIT
    reference_id = Column(String, nullable=True)
    issued_to_id = Column(String, nullable=True)             # Cross-domain: student/staff
    issued_to_type = Column(String(20), nullable=True)
    remarks = Column(Text, nullable=True)
    performed_by = Column(String, nullable=True)
    movement_date = Column(DateTime, default=datetime.utcnow)
    finance_journal_ref = Column(String(80), nullable=True)  # Finance integration hook
    created_at = Column(DateTime, default=datetime.utcnow)


# ── Store Transfer ─────────────────────────────────────────────────────────────

class StoreTransferModel(Base):
    """Inter-store transfer header (paired with StockMovement TRANSFER entries)."""
    __tablename__ = "inventory_store_transfers"

    id = Column(String, primary_key=True, default=_uuid)
    transfer_number = Column(String(40), unique=True, nullable=False)
    from_store_id = Column(String, ForeignKey("inventory_stores.id"), nullable=False)
    to_store_id = Column(String, ForeignKey("inventory_stores.id"), nullable=False)
    status = Column(String(20), default="PENDING")   # PENDING / DISPATCHED / RECEIVED
    requested_by = Column(String, nullable=True)
    approved_by = Column(String, nullable=True)
    dispatched_at = Column(DateTime, nullable=True)
    received_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    line_items = relationship("StoreTransferLineModel", back_populates="transfer")


class StoreTransferLineModel(Base):
    __tablename__ = "inventory_store_transfer_lines"

    id = Column(String, primary_key=True, default=_uuid)
    transfer_id = Column(String, ForeignKey("inventory_store_transfers.id"), nullable=False)
    item_id = Column(String, ForeignKey("inventory_items.id"), nullable=False)
    quantity_requested = Column(Numeric(12, 3), nullable=False)
    quantity_dispatched = Column(Numeric(12, 3), default=0)
    quantity_received = Column(Numeric(12, 3), default=0)
    remarks = Column(Text, nullable=True)

    transfer = relationship("StoreTransferModel", back_populates="line_items")


# ── Stock Audit ───────────────────────────────────────────────────────────────

class StockAuditModel(Base):
    """
    Scheduled/unscheduled physical stock count session.
    Generates ADJUSTMENT movements for discrepancies.
    """
    __tablename__ = "inventory_stock_audits"

    id = Column(String, primary_key=True, default=_uuid)
    audit_number = Column(String(40), unique=True, nullable=False)
    store_id = Column(String, ForeignKey("inventory_stores.id"), nullable=False)
    status = Column(SAEnum(AuditStatus), default=AuditStatus.PLANNED)
    scheduled_date = Column(Date, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    conducted_by = Column(String, nullable=True)
    approved_by = Column(String, nullable=True)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    audit_lines = relationship("StockAuditLineModel", back_populates="audit")


class StockAuditLineModel(Base):
    """Per-item count vs system stock comparison."""
    __tablename__ = "inventory_stock_audit_lines"

    id = Column(String, primary_key=True, default=_uuid)
    audit_id = Column(String, ForeignKey("inventory_stock_audits.id"), nullable=False)
    item_id = Column(String, ForeignKey("inventory_items.id"), nullable=False)
    system_quantity = Column(Numeric(12, 3), nullable=False)
    physical_quantity = Column(Numeric(12, 3), nullable=True)
    variance = Column(Numeric(12, 3), nullable=True)            # physical - system
    variance_value = Column(Numeric(14, 2), nullable=True)      # Finance hook
    remarks = Column(Text, nullable=True)
    adjustment_movement_id = Column(String, nullable=True)      # Link to generated movement

    audit = relationship("StockAuditModel", back_populates="audit_lines")
