"""
Phase 3E-D: Inventory Management Engine – Repositories
"""

from typing import List, Optional
from decimal import Decimal
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_

from src.domain.inventory.infrastructure.models import (
    VendorModel, StoreModel, ItemMasterModel, StockLedgerModel,
    AssetModel, AssetIssueModel,
    PurchaseOrderModel, POLineItemModel,
    GoodsReceiptModel, GRNLineItemModel,
    StockMovementModel,
    StoreTransferModel, StoreTransferLineModel,
    StockAuditModel, StockAuditLineModel,
    ItemType, AssetStatus, ProcurementStatus, GRNStatus,
)


# ── Vendor Repository ─────────────────────────────────────────────────────────

class VendorRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: VendorModel) -> VendorModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, vendor_id: str) -> Optional[VendorModel]:
        return self.db.query(VendorModel).filter(VendorModel.id == vendor_id).first()

    def get_by_code(self, vendor_code: str) -> Optional[VendorModel]:
        return self.db.query(VendorModel).filter(VendorModel.vendor_code == vendor_code).first()

    def list_active(self) -> List[VendorModel]:
        return self.db.query(VendorModel).filter(
            VendorModel.is_active == True,
            VendorModel.blacklisted == False,
        ).order_by(VendorModel.name).all()

    def save(self, obj: VendorModel) -> VendorModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj


# ── Store Repository ──────────────────────────────────────────────────────────

class StoreRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: StoreModel) -> StoreModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, store_id: str) -> Optional[StoreModel]:
        return self.db.query(StoreModel).filter(StoreModel.id == store_id).first()

    def list_active(self) -> List[StoreModel]:
        return self.db.query(StoreModel).filter(StoreModel.is_active == True).all()


# ── Item Master Repository ────────────────────────────────────────────────────

class ItemMasterRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: ItemMasterModel) -> ItemMasterModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, item_id: str) -> Optional[ItemMasterModel]:
        return self.db.query(ItemMasterModel).filter(ItemMasterModel.id == item_id).first()

    def get_by_barcode(self, barcode: str) -> Optional[ItemMasterModel]:
        return self.db.query(ItemMasterModel).filter(
            ItemMasterModel.barcode == barcode
        ).first()

    def list_by_type(self, item_type: ItemType) -> List[ItemMasterModel]:
        return self.db.query(ItemMasterModel).filter(
            ItemMasterModel.item_type == item_type,
            ItemMasterModel.status == "ACTIVE",
        ).order_by(ItemMasterModel.name).all()

    def list_below_reorder(self) -> List[ItemMasterModel]:
        """Items whose stock is at or below reorder level (requires join with ledger)."""
        return (
            self.db.query(ItemMasterModel)
            .join(StockLedgerModel, StockLedgerModel.item_id == ItemMasterModel.id)
            .filter(
                StockLedgerModel.quantity_on_hand <= ItemMasterModel.reorder_level,
                ItemMasterModel.status == "ACTIVE",
            )
            .all()
        )

    def save(self, obj: ItemMasterModel) -> ItemMasterModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj


# ── Stock Ledger Repository ───────────────────────────────────────────────────

class StockLedgerRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create(self, store_id: str, item_id: str) -> StockLedgerModel:
        obj = self.db.query(StockLedgerModel).filter(
            StockLedgerModel.store_id == store_id,
            StockLedgerModel.item_id == item_id,
        ).first()
        if not obj:
            obj = StockLedgerModel(store_id=store_id, item_id=item_id)
            self.db.add(obj)
            self.db.commit()
            self.db.refresh(obj)
        return obj

    def adjust_quantity(
        self, store_id: str, item_id: str, delta: Decimal, unit_cost: Optional[Decimal] = None
    ) -> StockLedgerModel:
        ledger = self.get_or_create(store_id, item_id)
        ledger.quantity_on_hand = Decimal(str(ledger.quantity_on_hand or 0)) + delta
        if unit_cost is not None:
            ledger.valuation_amount = (
                Decimal(str(ledger.valuation_amount or 0)) + delta * unit_cost
            )
        ledger.last_movement_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(ledger)
        return ledger

    def get_stock(self, store_id: str, item_id: str) -> Optional[StockLedgerModel]:
        return self.db.query(StockLedgerModel).filter(
            StockLedgerModel.store_id == store_id,
            StockLedgerModel.item_id == item_id,
        ).first()

    def list_by_store(self, store_id: str) -> List[StockLedgerModel]:
        return self.db.query(StockLedgerModel).filter(
            StockLedgerModel.store_id == store_id
        ).all()


# ── Asset Repository ──────────────────────────────────────────────────────────

class AssetRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: AssetModel) -> AssetModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, asset_id: str) -> Optional[AssetModel]:
        return self.db.query(AssetModel).filter(AssetModel.id == asset_id).first()

    def get_by_tag(self, asset_tag: str) -> Optional[AssetModel]:
        return self.db.query(AssetModel).filter(AssetModel.asset_tag == asset_tag).first()

    def list_by_item(self, item_id: str) -> List[AssetModel]:
        return self.db.query(AssetModel).filter(AssetModel.item_id == item_id).all()

    def list_by_status(self, status: AssetStatus) -> List[AssetModel]:
        return self.db.query(AssetModel).filter(AssetModel.status == status).all()

    def save(self, obj: AssetModel) -> AssetModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def create_issue(self, obj: AssetIssueModel) -> AssetIssueModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_active_issue(self, asset_id: str) -> Optional[AssetIssueModel]:
        return self.db.query(AssetIssueModel).filter(
            AssetIssueModel.asset_id == asset_id,
            AssetIssueModel.is_returned == False,
        ).first()

    def save_issue(self, obj: AssetIssueModel) -> AssetIssueModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj


# ── Procurement Repository ────────────────────────────────────────────────────

class ProcurementRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_po(self, obj: PurchaseOrderModel) -> PurchaseOrderModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_po(self, po_id: str) -> Optional[PurchaseOrderModel]:
        return self.db.query(PurchaseOrderModel).filter(
            PurchaseOrderModel.id == po_id
        ).first()

    def list_po_by_status(self, status: ProcurementStatus) -> List[PurchaseOrderModel]:
        return self.db.query(PurchaseOrderModel).filter(
            PurchaseOrderModel.status == status
        ).order_by(PurchaseOrderModel.created_at.desc()).all()

    def save_po(self, obj: PurchaseOrderModel) -> PurchaseOrderModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def add_po_line(self, obj: POLineItemModel) -> POLineItemModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_po_line(self, line_id: str) -> Optional[POLineItemModel]:
        return self.db.query(POLineItemModel).filter(
            POLineItemModel.id == line_id
        ).first()

    # GRN
    def create_grn(self, obj: GoodsReceiptModel) -> GoodsReceiptModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_grn(self, grn_id: str) -> Optional[GoodsReceiptModel]:
        return self.db.query(GoodsReceiptModel).filter(
            GoodsReceiptModel.id == grn_id
        ).first()

    def add_grn_line(self, obj: GRNLineItemModel) -> GRNLineItemModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def save_grn(self, obj: GoodsReceiptModel) -> GoodsReceiptModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj


# ── Stock Movement Repository ─────────────────────────────────────────────────

class StockMovementRepository:
    def __init__(self, db: Session):
        self.db = db

    def record(self, obj: StockMovementModel) -> StockMovementModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def list_by_item(
        self, item_id: str, limit: int = 100
    ) -> List[StockMovementModel]:
        return (
            self.db.query(StockMovementModel)
            .filter(StockMovementModel.item_id == item_id)
            .order_by(StockMovementModel.movement_date.desc())
            .limit(limit)
            .all()
        )

    def list_by_reference(
        self, reference_type: str, reference_id: str
    ) -> List[StockMovementModel]:
        return self.db.query(StockMovementModel).filter(
            StockMovementModel.reference_type == reference_type,
            StockMovementModel.reference_id == reference_id,
        ).all()


# ── Store Transfer Repository ─────────────────────────────────────────────────

class StoreTransferRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: StoreTransferModel) -> StoreTransferModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, transfer_id: str) -> Optional[StoreTransferModel]:
        return self.db.query(StoreTransferModel).filter(
            StoreTransferModel.id == transfer_id
        ).first()

    def add_line(self, obj: StoreTransferLineModel) -> StoreTransferLineModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def save(self, obj: StoreTransferModel) -> StoreTransferModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj


# ── Stock Audit Repository ────────────────────────────────────────────────────

class StockAuditRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: StockAuditModel) -> StockAuditModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, audit_id: str) -> Optional[StockAuditModel]:
        return self.db.query(StockAuditModel).filter(
            StockAuditModel.id == audit_id
        ).first()

    def add_line(self, obj: StockAuditLineModel) -> StockAuditLineModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def list_lines(self, audit_id: str) -> List[StockAuditLineModel]:
        return self.db.query(StockAuditLineModel).filter(
            StockAuditLineModel.audit_id == audit_id
        ).all()

    def save(self, obj: StockAuditModel) -> StockAuditModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def save_line(self, obj: StockAuditLineModel) -> StockAuditLineModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj
