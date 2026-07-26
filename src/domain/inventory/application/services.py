"""
Phase 3E-D: Inventory Management Engine – Service Layer
Engines:
  - ProcurementEngine   (PO → GRN → stock receipt)
  - AssetEngine         (issue, return, depreciation)
  - StockEngine         (movements, transfers, adjustments)
  - AuditEngine         (stock count, variance, adjustment generation)
  - AnalyticsEngine     (valuation, low-stock alerts, PO status summary)
"""

import json
from datetime import datetime, date
from decimal import Decimal
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from src.domain.inventory.infrastructure.models import (
    VendorModel, StoreModel, ItemMasterModel, StockLedgerModel,
    AssetModel, AssetIssueModel,
    PurchaseOrderModel, POLineItemModel,
    GoodsReceiptModel, GRNLineItemModel,
    StockMovementModel,
    StoreTransferModel, StoreTransferLineModel,
    StockAuditModel, StockAuditLineModel,
    ItemType, AssetStatus, AssetCondition,
    ProcurementStatus, GRNStatus, StockMovementType, AuditStatus,
)
from src.domain.inventory.infrastructure.repositories import (
    VendorRepository, StoreRepository, ItemMasterRepository,
    StockLedgerRepository, AssetRepository, ProcurementRepository,
    StockMovementRepository, StoreTransferRepository, StockAuditRepository,
)


class InventoryService:
    def __init__(self, db: Session):
        self.db = db
        self.vendor_repo = VendorRepository(db)
        self.store_repo = StoreRepository(db)
        self.item_repo = ItemMasterRepository(db)
        self.ledger_repo = StockLedgerRepository(db)
        self.asset_repo = AssetRepository(db)
        self.procurement_repo = ProcurementRepository(db)
        self.movement_repo = StockMovementRepository(db)
        self.transfer_repo = StoreTransferRepository(db)
        self.audit_repo = StockAuditRepository(db)

    # ── Vendor Management ──────────────────────────────────────────────────

    def create_vendor(self, data: Dict[str, Any]) -> VendorModel:
        return self.vendor_repo.create(VendorModel(**data))

    def get_vendor(self, vendor_id: str) -> Optional[VendorModel]:
        return self.vendor_repo.get(vendor_id)

    def list_vendors(self) -> List[VendorModel]:
        return self.vendor_repo.list_active()

    def blacklist_vendor(
        self, vendor_id: str, reason: str
    ) -> VendorModel:
        vendor = self.vendor_repo.get(vendor_id)
        if not vendor:
            raise ValueError("Vendor not found")
        vendor.blacklisted = True
        vendor.blacklist_reason = reason
        vendor.is_active = False
        return self.vendor_repo.save(vendor)

    # ── Store Management ───────────────────────────────────────────────────

    def create_store(self, data: Dict[str, Any]) -> StoreModel:
        return self.store_repo.create(StoreModel(**data))

    def list_stores(self) -> List[StoreModel]:
        return self.store_repo.list_active()

    # ── Item Master ────────────────────────────────────────────────────────

    def create_item(self, data: Dict[str, Any]) -> ItemMasterModel:
        return self.item_repo.create(ItemMasterModel(**data))

    def get_item(self, item_id: str) -> Optional[ItemMasterModel]:
        return self.item_repo.get(item_id)

    def get_item_by_barcode(self, barcode: str) -> Optional[ItemMasterModel]:
        return self.item_repo.get_by_barcode(barcode)

    def list_items(self, item_type: Optional[str] = None) -> List[ItemMasterModel]:
        if item_type:
            return self.item_repo.list_by_type(ItemType(item_type))
        return self.db.query(ItemMasterModel).filter(
            ItemMasterModel.status == "ACTIVE"
        ).all()

    def list_low_stock_items(self) -> List[ItemMasterModel]:
        return self.item_repo.list_below_reorder()

    # ── Stock Ledger ───────────────────────────────────────────────────────

    def get_stock(
        self, store_id: str, item_id: str
    ) -> Optional[StockLedgerModel]:
        return self.ledger_repo.get_stock(store_id, item_id)

    def list_store_stock(self, store_id: str) -> List[StockLedgerModel]:
        return self.ledger_repo.list_by_store(store_id)

    # ── Asset Engine ───────────────────────────────────────────────────────

    def register_asset(self, data: Dict[str, Any]) -> AssetModel:
        """Register a new serialised asset and generate a stock movement (RECEIPT)."""
        asset = self.asset_repo.create(AssetModel(**data))
        # Record inbound movement for analytics
        if data.get("store_id"):
            self._record_movement(
                movement_type=StockMovementType.RECEIPT,
                item_id=data["item_id"],
                to_store_id=data["store_id"],
                quantity=Decimal("1"),
                unit_cost=Decimal(str(data.get("purchase_cost") or 0)),
                reference_type="ASSET",
                reference_id=asset.id,
            )
        return asset

    def issue_asset(
        self,
        asset_id: str,
        issued_to_id: str,
        issued_to_type: str,
        issued_by: Optional[str],
        expected_return_date: Optional[date],
        condition_at_issue: Optional[str],
    ) -> AssetIssueModel:
        """Issue an asset to a student / staff / department."""
        asset = self.asset_repo.get(asset_id)
        if not asset:
            raise ValueError("Asset not found")
        if asset.status != AssetStatus.IN_STORE:
            raise ValueError(f"Asset cannot be issued — current status: {asset.status}")

        issue = AssetIssueModel(
            asset_id=asset_id,
            issued_to_id=issued_to_id,
            issued_to_type=issued_to_type,
            issued_by=issued_by,
            expected_return_date=expected_return_date,
            condition_at_issue=AssetCondition(condition_at_issue) if condition_at_issue else asset.condition,
        )
        issue = self.asset_repo.create_issue(issue)

        asset.status = AssetStatus.ISSUED
        self.asset_repo.save(asset)

        # Stock movement
        if asset.store_id:
            self._record_movement(
                movement_type=StockMovementType.ISSUE,
                item_id=asset.item_id,
                from_store_id=asset.store_id,
                quantity=Decimal("1"),
                reference_type="ASSET_ISSUE",
                reference_id=issue.id,
                issued_to_id=issued_to_id,
                issued_to_type=issued_to_type,
            )
        return issue

    def return_asset(
        self,
        asset_id: str,
        received_by: Optional[str],
        condition_at_return: Optional[str],
        return_remarks: Optional[str],
    ) -> AssetIssueModel:
        """Return a previously issued asset."""
        issue = self.asset_repo.get_active_issue(asset_id)
        if not issue:
            raise ValueError("No active issue record found for this asset")

        issue.is_returned = True
        issue.actual_return_date = date.today()
        issue.received_by = received_by
        issue.condition_at_return = AssetCondition(condition_at_return) if condition_at_return else None
        issue.return_remarks = return_remarks
        self.asset_repo.save_issue(issue)

        asset = self.asset_repo.get(asset_id)
        asset.status = AssetStatus.IN_STORE
        if condition_at_return:
            asset.condition = AssetCondition(condition_at_return)
        self.asset_repo.save(asset)

        if asset.store_id:
            self._record_movement(
                movement_type=StockMovementType.RETURN,
                item_id=asset.item_id,
                to_store_id=asset.store_id,
                quantity=Decimal("1"),
                reference_type="ASSET_RETURN",
                reference_id=issue.id,
            )
        return issue

    def dispose_asset(
        self,
        asset_id: str,
        disposal_reason: str,
        disposal_proceeds: Optional[Decimal],
        performed_by: Optional[str],
    ) -> AssetModel:
        """Mark asset as disposed / scrapped. Finance hook via disposal_proceeds."""
        asset = self.asset_repo.get(asset_id)
        if not asset:
            raise ValueError("Asset not found")
        asset.status = AssetStatus.DISPOSED
        asset.disposed_at = datetime.utcnow()
        asset.disposal_reason = disposal_reason
        asset.disposal_proceeds = disposal_proceeds
        self.asset_repo.save(asset)

        if asset.store_id:
            self._record_movement(
                movement_type=StockMovementType.DISPOSAL,
                item_id=asset.item_id,
                from_store_id=asset.store_id,
                quantity=Decimal("1"),
                reference_type="ASSET_DISPOSAL",
                reference_id=asset_id,
                performed_by=performed_by,
            )
        return asset

    def compute_depreciation(self, asset_id: str) -> Dict[str, Any]:
        """
        Depreciation Engine: compute current-period depreciation.
        Updates book_value and accumulated_depreciation. Finance hook ready.
        """
        asset = self.asset_repo.get(asset_id)
        if not asset or not asset.purchase_cost:
            raise ValueError("Asset not found or purchase cost not set")

        method = asset.depreciation_method
        rate = Decimal(str(asset.depreciation_rate or 0))
        cost = Decimal(str(asset.purchase_cost))
        accumulated = Decimal(str(asset.accumulated_depreciation or 0))

        if method and method.value == "STRAIGHT_LINE":
            useful_life = asset.useful_life_years or 5
            period_dep = cost / Decimal(str(useful_life))
        elif method and method.value == "WRITTEN_DOWN_VALUE":
            book_val = cost - accumulated
            period_dep = book_val * (rate / Decimal("100"))
        else:
            period_dep = Decimal("0")

        new_accumulated = accumulated + period_dep
        new_book_value = max(cost - new_accumulated, Decimal("0"))

        asset.accumulated_depreciation = new_accumulated
        asset.book_value = new_book_value
        asset.last_depreciation_date = date.today()
        self.asset_repo.save(asset)

        return {
            "asset_id": asset_id,
            "asset_tag": asset.asset_tag,
            "purchase_cost": float(cost),
            "period_depreciation": float(period_dep),
            "accumulated_depreciation": float(new_accumulated),
            "book_value": float(new_book_value),
            "depreciation_date": date.today().isoformat(),
        }

    # ── Procurement Engine ─────────────────────────────────────────────────

    def create_purchase_order(
        self, data: Dict[str, Any], line_items: List[Dict[str, Any]]
    ) -> PurchaseOrderModel:
        """PO creation with line items and automatic total computation."""
        po = PurchaseOrderModel(**data)
        po.status = ProcurementStatus.DRAFT
        po = self.procurement_repo.create_po(po)

        total = Decimal("0")
        for li in line_items:
            qty = Decimal(str(li["quantity_ordered"]))
            price = Decimal(str(li["unit_price"]))
            tax_rate = Decimal(str(li.get("tax_rate", 0)))
            disc_rate = Decimal(str(li.get("discount_rate", 0)))
            line_total = qty * price * (1 + tax_rate / 100) * (1 - disc_rate / 100)
            self.procurement_repo.add_po_line(POLineItemModel(
                po_id=po.id,
                item_id=li["item_id"],
                quantity_ordered=qty,
                unit_price=price,
                tax_rate=float(tax_rate),
                discount_rate=float(disc_rate),
                line_total=line_total,
                specification=li.get("specification"),
            ))
            total += line_total

        po.total_amount = total
        po.grand_total = total  # simplified; tax/discount already in lines
        self.procurement_repo.save_po(po)
        return po

    def submit_po(self, po_id: str) -> PurchaseOrderModel:
        po = self._get_po_or_raise(po_id)
        if po.status != ProcurementStatus.DRAFT:
            raise ValueError("Only DRAFT POs can be submitted")
        po.status = ProcurementStatus.SUBMITTED
        return self.procurement_repo.save_po(po)

    def approve_po(
        self, po_id: str, approved_by: str
    ) -> PurchaseOrderModel:
        po = self._get_po_or_raise(po_id)
        if po.status != ProcurementStatus.SUBMITTED:
            raise ValueError("Only SUBMITTED POs can be approved")
        po.status = ProcurementStatus.APPROVED
        po.approved_by = approved_by
        po.approved_at = datetime.utcnow()
        return self.procurement_repo.save_po(po)

    def reject_po(
        self, po_id: str, reason: str
    ) -> PurchaseOrderModel:
        po = self._get_po_or_raise(po_id)
        if po.status not in [ProcurementStatus.SUBMITTED]:
            raise ValueError("Only SUBMITTED POs can be rejected")
        po.status = ProcurementStatus.REJECTED
        po.rejection_reason = reason
        return self.procurement_repo.save_po(po)

    def create_grn(
        self,
        po_id: str,
        data: Dict[str, Any],
        line_items: List[Dict[str, Any]],
    ) -> GoodsReceiptModel:
        """
        GRN Engine: Record inbound goods against a PO.
        On ACCEPTED, update stock ledger and generate RECEIPT movements.
        """
        po = self._get_po_or_raise(po_id)
        if po.status not in [ProcurementStatus.APPROVED, ProcurementStatus.ORDERED,
                              ProcurementStatus.PARTIALLY_RECEIVED]:
            raise ValueError("PO must be APPROVED or ORDERED to receive goods")

        grn = GoodsReceiptModel(po_id=po_id, **data)
        grn.status = GRNStatus.PENDING
        grn = self.procurement_repo.create_grn(grn)

        total_value = Decimal("0")
        for li in line_items:
            accepted = Decimal(str(li.get("quantity_accepted", li["quantity_received"])))
            unit_price = Decimal(str(li.get("unit_price", 0)))
            line = GRNLineItemModel(
                grn_id=grn.id,
                po_line_id=li.get("po_line_id"),
                item_id=li["item_id"],
                quantity_received=Decimal(str(li["quantity_received"])),
                quantity_accepted=accepted,
                quantity_rejected=Decimal(str(li.get("quantity_rejected", 0))),
                unit_price=unit_price,
                rejection_reason=li.get("rejection_reason"),
                batch_number=li.get("batch_number"),
            )
            self.procurement_repo.add_grn_line(line)
            total_value += accepted * unit_price

        grn.total_received_value = total_value
        return self.procurement_repo.save_grn(grn)

    def accept_grn(
        self, grn_id: str, inspected_by: str, remarks: Optional[str]
    ) -> GoodsReceiptModel:
        """Accept GRN — update stock ledger and generate RECEIPT movements."""
        grn = self.procurement_repo.get_grn(grn_id)
        if not grn:
            raise ValueError("GRN not found")
        if grn.status not in [GRNStatus.PENDING, GRNStatus.INSPECTED]:
            raise ValueError(f"GRN cannot be accepted from state {grn.status}")

        grn.status = GRNStatus.ACCEPTED
        grn.inspected_by = inspected_by
        grn.inspected_at = datetime.utcnow()
        grn.inspection_remarks = remarks
        self.procurement_repo.save_grn(grn)

        # Update ledger and create movements for each accepted line
        for line in grn.line_items:
            if line.quantity_accepted > 0:
                self.ledger_repo.adjust_quantity(
                    store_id=grn.store_id,
                    item_id=line.item_id,
                    delta=Decimal(str(line.quantity_accepted)),
                    unit_cost=Decimal(str(line.unit_price or 0)),
                )
                self._record_movement(
                    movement_type=StockMovementType.RECEIPT,
                    item_id=line.item_id,
                    to_store_id=grn.store_id,
                    quantity=Decimal(str(line.quantity_accepted)),
                    unit_cost=Decimal(str(line.unit_price or 0)),
                    reference_type="GRN",
                    reference_id=grn.id,
                )

        # Update PO status
        po = self.procurement_repo.get_po(grn.po_id)
        if po:
            po.status = ProcurementStatus.RECEIVED
            self.procurement_repo.save_po(po)

        return grn

    def list_purchase_orders(self, status: Optional[str] = None) -> List[PurchaseOrderModel]:
        if status:
            return self.procurement_repo.list_po_by_status(ProcurementStatus(status))
        return self.db.query(PurchaseOrderModel).order_by(
            PurchaseOrderModel.created_at.desc()
        ).all()

    # ── Stock Engine ───────────────────────────────────────────────────────

    def issue_consumable(
        self,
        store_id: str,
        item_id: str,
        quantity: float,
        issued_to_id: str,
        issued_to_type: str,
        performed_by: Optional[str],
        remarks: Optional[str],
    ) -> StockMovementModel:
        """Deduct consumable stock and record ISSUE movement."""
        ledger = self.ledger_repo.get_stock(store_id, item_id)
        available = Decimal(str(ledger.quantity_on_hand if ledger else 0))
        qty = Decimal(str(quantity))
        if available < qty:
            raise ValueError(
                f"Insufficient stock: available={float(available)}, requested={quantity}"
            )
        self.ledger_repo.adjust_quantity(store_id, item_id, -qty)
        return self._record_movement(
            movement_type=StockMovementType.ISSUE,
            item_id=item_id,
            from_store_id=store_id,
            quantity=qty,
            reference_type="CONSUMABLE_ISSUE",
            issued_to_id=issued_to_id,
            issued_to_type=issued_to_type,
            performed_by=performed_by,
            remarks=remarks,
        )

    def return_consumable(
        self,
        store_id: str,
        item_id: str,
        quantity: float,
        returned_by: Optional[str],
        remarks: Optional[str],
    ) -> StockMovementModel:
        qty = Decimal(str(quantity))
        self.ledger_repo.adjust_quantity(store_id, item_id, qty)
        return self._record_movement(
            movement_type=StockMovementType.RETURN,
            item_id=item_id,
            to_store_id=store_id,
            quantity=qty,
            remarks=remarks,
            performed_by=returned_by,
        )

    def get_stock_movements(
        self, item_id: str
    ) -> List[StockMovementModel]:
        return self.movement_repo.list_by_item(item_id)

    # ── Store Transfer Engine ──────────────────────────────────────────────

    def create_store_transfer(
        self,
        from_store_id: str,
        to_store_id: str,
        transfer_number: str,
        requested_by: Optional[str],
        line_items: List[Dict[str, Any]],
    ) -> StoreTransferModel:
        transfer = StoreTransferModel(
            transfer_number=transfer_number,
            from_store_id=from_store_id,
            to_store_id=to_store_id,
            requested_by=requested_by,
            status="PENDING",
        )
        transfer = self.transfer_repo.create(transfer)
        for li in line_items:
            self.transfer_repo.add_line(StoreTransferLineModel(
                transfer_id=transfer.id,
                item_id=li["item_id"],
                quantity_requested=Decimal(str(li["quantity_requested"])),
            ))
        return transfer

    def dispatch_transfer(
        self, transfer_id: str, approved_by: Optional[str]
    ) -> StoreTransferModel:
        transfer = self.transfer_repo.get(transfer_id)
        if not transfer or transfer.status != "PENDING":
            raise ValueError("Transfer must be PENDING to dispatch")
        transfer.status = "DISPATCHED"
        transfer.approved_by = approved_by
        transfer.dispatched_at = datetime.utcnow()

        # Deduct from source store
        for line in transfer.line_items:
            qty = Decimal(str(line.quantity_requested))
            self.ledger_repo.adjust_quantity(transfer.from_store_id, line.item_id, -qty)
            line.quantity_dispatched = qty
        self.db.commit()
        return self.transfer_repo.save(transfer)

    def receive_transfer(self, transfer_id: str) -> StoreTransferModel:
        transfer = self.transfer_repo.get(transfer_id)
        if not transfer or transfer.status != "DISPATCHED":
            raise ValueError("Transfer must be DISPATCHED to receive")
        transfer.status = "RECEIVED"
        transfer.received_at = datetime.utcnow()

        for line in transfer.line_items:
            qty = Decimal(str(line.quantity_dispatched or line.quantity_requested))
            self.ledger_repo.adjust_quantity(transfer.to_store_id, line.item_id, qty)
            line.quantity_received = qty
            self._record_movement(
                movement_type=StockMovementType.TRANSFER,
                item_id=line.item_id,
                from_store_id=transfer.from_store_id,
                to_store_id=transfer.to_store_id,
                quantity=qty,
                reference_type="STORE_TRANSFER",
                reference_id=transfer_id,
            )
        self.db.commit()
        return self.transfer_repo.save(transfer)

    # ── Audit Engine ───────────────────────────────────────────────────────

    def create_stock_audit(
        self, store_id: str, audit_number: str, scheduled_date: date, conducted_by: Optional[str]
    ) -> StockAuditModel:
        audit = StockAuditModel(
            audit_number=audit_number,
            store_id=store_id,
            scheduled_date=scheduled_date,
            conducted_by=conducted_by,
            status=AuditStatus.PLANNED,
        )
        audit = self.audit_repo.create(audit)

        # Auto-seed lines with current system quantities
        ledger_entries = self.ledger_repo.list_by_store(store_id)
        for entry in ledger_entries:
            self.audit_repo.add_line(StockAuditLineModel(
                audit_id=audit.id,
                item_id=entry.item_id,
                system_quantity=Decimal(str(entry.quantity_on_hand)),
            ))
        return audit

    def record_physical_count(
        self,
        audit_id: str,
        item_id: str,
        physical_quantity: float,
    ) -> StockAuditLineModel:
        audit = self.audit_repo.get(audit_id)
        if not audit:
            raise ValueError("Audit not found")
        if audit.status == AuditStatus.COMPLETED:
            raise ValueError("Audit is already completed")

        lines = self.audit_repo.list_lines(audit_id)
        line = next((l for l in lines if l.item_id == item_id), None)
        if not line:
            raise ValueError(f"Item {item_id} not found in this audit")

        physical = Decimal(str(physical_quantity))
        system = Decimal(str(line.system_quantity))
        line.physical_quantity = physical
        line.variance = physical - system

        if audit.status == AuditStatus.PLANNED:
            audit.status = AuditStatus.IN_PROGRESS
            if not audit.started_at:
                audit.started_at = datetime.utcnow()
            self.audit_repo.save(audit)

        return self.audit_repo.save_line(line)

    def complete_audit(
        self, audit_id: str, approved_by: Optional[str]
    ) -> StockAuditModel:
        """
        Close audit — generate ADJUSTMENT movements for all variances.
        Finance hook: variance_value populated for each discrepancy line.
        """
        audit = self.audit_repo.get(audit_id)
        if not audit:
            raise ValueError("Audit not found")

        lines = self.audit_repo.list_lines(audit_id)
        has_discrepancy = False

        for line in lines:
            if line.variance and line.variance != 0 and line.physical_quantity is not None:
                has_discrepancy = True
                # Apply stock adjustment
                self.ledger_repo.adjust_quantity(
                    store_id=audit.store_id,
                    item_id=line.item_id,
                    delta=Decimal(str(line.variance)),
                )
                mvt = self._record_movement(
                    movement_type=StockMovementType.ADJUSTMENT,
                    item_id=line.item_id,
                    to_store_id=audit.store_id if line.variance > 0 else None,
                    from_store_id=audit.store_id if line.variance < 0 else None,
                    quantity=abs(Decimal(str(line.variance))),
                    reference_type="AUDIT",
                    reference_id=audit_id,
                    performed_by=approved_by,
                )
                line.adjustment_movement_id = mvt.id
                self.audit_repo.save_line(line)

        audit.status = (
            AuditStatus.DISCREPANCY_FOUND if has_discrepancy else AuditStatus.COMPLETED
        )
        audit.completed_at = datetime.utcnow()
        audit.approved_by = approved_by
        return self.audit_repo.save(audit)

    # ── Analytics Engine ───────────────────────────────────────────────────

    def get_inventory_valuation(self) -> Dict[str, Any]:
        """Total inventory value across all stores (Finance hook)."""
        ledgers = self.db.query(StockLedgerModel).all()
        total = sum(float(l.valuation_amount or 0) for l in ledgers)
        by_store: Dict[str, float] = {}
        for l in ledgers:
            by_store[l.store_id] = by_store.get(l.store_id, 0) + float(l.valuation_amount or 0)
        return {
            "total_valuation": total,
            "by_store": by_store,
        }

    def get_po_summary(self) -> Dict[str, Any]:
        pos = self.db.query(PurchaseOrderModel).all()
        summary: Dict[str, int] = {}
        for po in pos:
            key = po.status.value if hasattr(po.status, "value") else str(po.status)
            summary[key] = summary.get(key, 0) + 1
        return {"po_count_by_status": summary, "total": len(pos)}

    def get_asset_summary(self) -> Dict[str, Any]:
        assets = self.db.query(AssetModel).all()
        by_status: Dict[str, int] = {}
        total_book_value = 0.0
        for a in assets:
            key = a.status.value if hasattr(a.status, "value") else str(a.status)
            by_status[key] = by_status.get(key, 0) + 1
            if a.book_value:
                total_book_value += float(a.book_value)
        return {
            "total_assets": len(assets),
            "by_status": by_status,
            "total_book_value": total_book_value,
        }

    # ── Internal helpers ───────────────────────────────────────────────────

    def _get_po_or_raise(self, po_id: str) -> PurchaseOrderModel:
        po = self.procurement_repo.get_po(po_id)
        if not po:
            raise ValueError(f"Purchase Order {po_id} not found")
        return po

    def _record_movement(
        self,
        movement_type: StockMovementType,
        item_id: str,
        quantity: Decimal,
        from_store_id: Optional[str] = None,
        to_store_id: Optional[str] = None,
        unit_cost: Optional[Decimal] = None,
        reference_type: Optional[str] = None,
        reference_id: Optional[str] = None,
        issued_to_id: Optional[str] = None,
        issued_to_type: Optional[str] = None,
        performed_by: Optional[str] = None,
        remarks: Optional[str] = None,
    ) -> StockMovementModel:
        total_cost = (quantity * unit_cost) if unit_cost else None
        mvt = StockMovementModel(
            movement_type=movement_type,
            item_id=item_id,
            from_store_id=from_store_id,
            to_store_id=to_store_id,
            quantity=quantity,
            unit_cost=unit_cost,
            total_cost=total_cost,
            reference_type=reference_type,
            reference_id=reference_id,
            issued_to_id=issued_to_id,
            issued_to_type=issued_to_type,
            performed_by=performed_by,
            remarks=remarks,
        )
        return self.movement_repo.record(mvt)
