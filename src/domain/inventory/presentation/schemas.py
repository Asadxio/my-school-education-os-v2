"""
Phase 3E-D: Inventory Management Engine – Pydantic Schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime, date
from decimal import Decimal
from enum import Enum


# ── Enums ─────────────────────────────────────────────────────────────────────

class ItemTypeEnum(str, Enum):
    ASSET = "ASSET"
    CONSUMABLE = "CONSUMABLE"

class AssetStatusEnum(str, Enum):
    IN_STORE = "IN_STORE"
    ISSUED = "ISSUED"
    UNDER_REPAIR = "UNDER_REPAIR"
    DISPOSED = "DISPOSED"
    LOST = "LOST"

class AssetConditionEnum(str, Enum):
    NEW = "NEW"
    GOOD = "GOOD"
    FAIR = "FAIR"
    POOR = "POOR"
    SCRAPPED = "SCRAPPED"

class ProcurementStatusEnum(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ORDERED = "ORDERED"
    PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"

class GRNStatusEnum(str, Enum):
    PENDING = "PENDING"
    INSPECTED = "INSPECTED"
    ACCEPTED = "ACCEPTED"
    PARTIALLY_ACCEPTED = "PARTIALLY_ACCEPTED"
    REJECTED = "REJECTED"

class StockMovementTypeEnum(str, Enum):
    RECEIPT = "RECEIPT"
    ISSUE = "ISSUE"
    RETURN = "RETURN"
    TRANSFER = "TRANSFER"
    ADJUSTMENT = "ADJUSTMENT"
    DISPOSAL = "DISPOSAL"

class DepreciationMethodEnum(str, Enum):
    STRAIGHT_LINE = "STRAIGHT_LINE"
    WRITTEN_DOWN_VALUE = "WRITTEN_DOWN_VALUE"
    UNITS_OF_PRODUCTION = "UNITS_OF_PRODUCTION"


# ── Vendor ────────────────────────────────────────────────────────────────────

class VendorCreateRequest(BaseModel):
    vendor_code: str
    name: str
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    bank_account: Optional[str] = None
    bank_ifsc: Optional[str] = None
    payment_terms_days: int = 30

class VendorBlacklistRequest(BaseModel):
    reason: str

class VendorResponse(BaseModel):
    id: str
    vendor_code: str
    name: str
    contact_person: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    gstin: Optional[str]
    payment_terms_days: int
    rating: Optional[float]
    is_active: bool
    blacklisted: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ── Store ─────────────────────────────────────────────────────────────────────

class StoreCreateRequest(BaseModel):
    store_code: str
    name: str
    location: Optional[str] = None
    manager_id: Optional[str] = None

class StoreResponse(BaseModel):
    id: str
    store_code: str
    name: str
    location: Optional[str]
    manager_id: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True


# ── Item Master ───────────────────────────────────────────────────────────────

class ItemCreateRequest(BaseModel):
    item_code: str
    name: str
    description: Optional[str] = None
    item_type: ItemTypeEnum
    category: Optional[str] = None
    sub_category: Optional[str] = None
    unit_of_measure: str = "PCS"
    standard_cost: float = 0.0
    reorder_level: int = 0
    reorder_quantity: int = 0
    minimum_stock: int = 0
    maximum_stock: Optional[int] = None
    barcode: Optional[str] = None
    hsn_code: Optional[str] = None
    is_depreciable: bool = False
    depreciation_rate: Optional[float] = None
    depreciation_method: Optional[DepreciationMethodEnum] = None
    useful_life_years: Optional[int] = None

class ItemResponse(BaseModel):
    id: str
    item_code: str
    name: str
    item_type: str
    category: Optional[str]
    unit_of_measure: str
    standard_cost: float
    reorder_level: int
    barcode: Optional[str]
    is_depreciable: Optional[bool] = False
    depreciation_method: Optional[str]
    status: str

    class Config:
        from_attributes = True


# ── Stock Ledger ──────────────────────────────────────────────────────────────

class StockLedgerResponse(BaseModel):
    id: str
    store_id: str
    item_id: str
    quantity_on_hand: float
    quantity_reserved: float
    valuation_amount: float
    last_movement_at: Optional[datetime]

    class Config:
        from_attributes = True


# ── Asset ─────────────────────────────────────────────────────────────────────

class AssetRegisterRequest(BaseModel):
    item_id: str
    store_id: Optional[str] = None
    asset_tag: str
    serial_number: Optional[str] = None
    make: Optional[str] = None
    model_number: Optional[str] = None
    purchase_date: Optional[date] = None
    purchase_cost: Optional[float] = None
    supplier_id: Optional[str] = None
    invoice_reference: Optional[str] = None
    warranty_expiry: Optional[date] = None
    depreciation_method: Optional[DepreciationMethodEnum] = None
    depreciation_rate: Optional[float] = None
    useful_life_years: Optional[int] = None

class AssetIssueRequest(BaseModel):
    issued_to_id: str
    issued_to_type: str       # STUDENT / STAFF / DEPARTMENT
    issued_by: Optional[str] = None
    expected_return_date: Optional[date] = None
    condition_at_issue: Optional[AssetConditionEnum] = None

class AssetReturnRequest(BaseModel):
    received_by: Optional[str] = None
    condition_at_return: Optional[AssetConditionEnum] = None
    return_remarks: Optional[str] = None

class AssetDisposeRequest(BaseModel):
    disposal_reason: str
    disposal_proceeds: Optional[float] = None
    performed_by: Optional[str] = None

class AssetResponse(BaseModel):
    id: str
    item_id: str
    store_id: Optional[str]
    asset_tag: str
    serial_number: Optional[str]
    make: Optional[str]
    purchase_date: Optional[date]
    purchase_cost: Optional[float]
    warranty_expiry: Optional[date]
    condition: str
    status: str
    depreciation_method: Optional[str]
    accumulated_depreciation: Optional[float]
    book_value: Optional[float]
    last_depreciation_date: Optional[date]
    created_at: datetime

    class Config:
        from_attributes = True

class AssetIssueResponse(BaseModel):
    id: str
    asset_id: str
    issued_to_id: str
    issued_to_type: str
    issued_by: Optional[str]
    issued_at: datetime
    expected_return_date: Optional[date]
    actual_return_date: Optional[date]
    condition_at_issue: Optional[str]
    condition_at_return: Optional[str]
    is_returned: bool

    class Config:
        from_attributes = True

class DepreciationResponse(BaseModel):
    asset_id: str
    asset_tag: str
    purchase_cost: float
    period_depreciation: float
    accumulated_depreciation: float
    book_value: float
    depreciation_date: str


# ── Purchase Order ────────────────────────────────────────────────────────────

class POLineItemInput(BaseModel):
    item_id: str
    quantity_ordered: float
    unit_price: float
    tax_rate: float = 0.0
    discount_rate: float = 0.0
    specification: Optional[str] = None

class POCreateRequest(BaseModel):
    po_number: str
    vendor_id: str
    store_id: str
    order_date: Optional[date] = None
    expected_delivery_date: Optional[date] = None
    payment_terms_days: int = 30
    notes: Optional[str] = None
    created_by: Optional[str] = None
    line_items: List[POLineItemInput]

class POApproveRequest(BaseModel):
    approved_by: str

class PORejectRequest(BaseModel):
    reason: str

class POResponse(BaseModel):
    id: str
    po_number: str
    vendor_id: str
    store_id: str
    status: str
    order_date: Optional[date]
    expected_delivery_date: Optional[date]
    total_amount: float
    grand_total: float
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


# ── GRN ───────────────────────────────────────────────────────────────────────

class GRNLineInput(BaseModel):
    item_id: str
    po_line_id: Optional[str] = None
    quantity_received: float
    quantity_accepted: Optional[float] = None
    quantity_rejected: float = 0.0
    unit_price: Optional[float] = None
    rejection_reason: Optional[str] = None
    batch_number: Optional[str] = None

class GRNCreateRequest(BaseModel):
    grn_number: str
    store_id: str
    vendor_invoice_number: Optional[str] = None
    vendor_invoice_date: Optional[date] = None
    received_by: Optional[str] = None
    line_items: List[GRNLineInput]

class GRNAcceptRequest(BaseModel):
    inspected_by: str
    remarks: Optional[str] = None

class GRNResponse(BaseModel):
    id: str
    grn_number: str
    po_id: str
    store_id: str
    status: str
    received_by: Optional[str]
    received_at: datetime
    inspected_by: Optional[str]
    total_received_value: float

    class Config:
        from_attributes = True


# ── Stock Movement ────────────────────────────────────────────────────────────

class ConsumableIssueRequest(BaseModel):
    store_id: str
    item_id: str
    quantity: float
    issued_to_id: str
    issued_to_type: str
    performed_by: Optional[str] = None
    remarks: Optional[str] = None

class ConsumableReturnRequest(BaseModel):
    store_id: str
    item_id: str
    quantity: float
    returned_by: Optional[str] = None
    remarks: Optional[str] = None

class StockMovementResponse(BaseModel):
    id: str
    movement_type: str
    item_id: str
    from_store_id: Optional[str]
    to_store_id: Optional[str]
    quantity: float
    unit_cost: Optional[float]
    total_cost: Optional[float]
    reference_type: Optional[str]
    issued_to_id: Optional[str]
    movement_date: datetime

    class Config:
        from_attributes = True


# ── Store Transfer ─────────────────────────────────────────────────────────────

class TransferLineInput(BaseModel):
    item_id: str
    quantity_requested: float

class StoreTransferCreateRequest(BaseModel):
    transfer_number: str
    from_store_id: str
    to_store_id: str
    requested_by: Optional[str] = None
    line_items: List[TransferLineInput]

class TransferDispatchRequest(BaseModel):
    approved_by: Optional[str] = None

class StoreTransferResponse(BaseModel):
    id: str
    transfer_number: str
    from_store_id: str
    to_store_id: str
    status: str
    requested_by: Optional[str]
    approved_by: Optional[str]
    dispatched_at: Optional[datetime]
    received_at: Optional[datetime]

    class Config:
        from_attributes = True


# ── Stock Audit ───────────────────────────────────────────────────────────────

class AuditCreateRequest(BaseModel):
    audit_number: str
    store_id: str
    scheduled_date: Optional[date] = None
    conducted_by: Optional[str] = None

class AuditCountRequest(BaseModel):
    item_id: str
    physical_quantity: float

class AuditCompleteRequest(BaseModel):
    approved_by: Optional[str] = None

class StockAuditResponse(BaseModel):
    id: str
    audit_number: str
    store_id: str
    status: str
    scheduled_date: Optional[date]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    conducted_by: Optional[str]

    class Config:
        from_attributes = True


# ── Analytics ─────────────────────────────────────────────────────────────────

class ValuationResponse(BaseModel):
    total_valuation: float
    by_store: Any

class POSummaryResponse(BaseModel):
    po_count_by_status: Any
    total: int

class AssetSummaryResponse(BaseModel):
    total_assets: int
    by_status: Any
    total_book_value: float
