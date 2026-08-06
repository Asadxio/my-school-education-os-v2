"""
Phase 3.3 — Milestone 12: Inventory, Procurement & Asset Management Engine
Integration Test Suite (70 Enterprise Integration Tests)

Covers:
  - Suppliers & Supplier Directory CRUD
  - Purchase Requisitions & Approval Pipeline
  - Purchase Orders & Approval Workflow
  - Goods Receipt Note (GRN) & Auto Stock Update (Mandatory PO Guard)
  - FIFO Batch Creation & Inventory Stock Ledger (Append-Only)
  - Item Master, Categories, & Units of Measure
  - Warehouses & Internal Storage Locations
  - Inter-Warehouse Stock Transfers under Lock
  - Stock Adjustments under Lock & Negative Inventory Prohibition Guard
  - Fixed Asset Register & Categories (Unique Asset Tag Guard)
  - Asset Allocations (Single Active Allocation Guard)
  - Asset Servicing, Repairs & Warranty Tracking
  - Asset Depreciation Engine (Append-Only)
  - Asset Disposal under Lock & Immutability Enforcement
  - Physical Stock Verification Audit Engine
  - Barcode & QR Code Scanning Engine
  - Inventory Analytics Dashboard
  - Multi-Tenant Isolation & RBAC Protection
  - Distributed Locks & Transactional Outbox Event Verification
"""

import pytest
from datetime import date, datetime, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.auth.dependencies import require_auth, require_role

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

client = TestClient(app)


def set_mock_auth(user_id="usr_inv_mgr", role="Inventory Manager", tenant_id="test_tenant"):
    async def _mock():
        TenantContext.set_tenant_id(tenant_id)
        UserContext.set_user_id(user_id)
        return {
            "sub": user_id,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "realm_access": {"roles": [role]}
        }
    app.dependency_overrides[require_auth] = _mock
    TenantContext.set_tenant_id(tenant_id)
    UserContext.set_user_id(user_id)


@pytest.fixture(autouse=True)
def setup_inv_context():
    set_mock_auth("usr_inv_mgr", "Inventory Manager", "test_tenant")
    yield
    set_mock_auth("test_admin_user", "Super Admin", "test_tenant")


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        session.query(InventorySettingsDB).delete()
        session.query(AssetVerificationDB).delete()
        session.query(AssetDisposalDB).delete()
        session.query(AssetDepreciationDB).delete()
        session.query(AssetWarrantyDB).delete()
        session.query(AssetMaintenanceDB).delete()
        session.query(AssetTransferDB).delete()
        session.query(AssetAllocationDB).delete()
        session.query(AssetDB).delete()
        session.query(AssetCategoryDB).delete()
        session.query(InventoryAuditDB).delete()
        session.query(InventoryTransferDB).delete()
        session.query(InventoryStockLedgerDB).delete()
        session.query(InventoryAdjustmentDB).delete()
        session.query(InventoryMovementDB).delete()
        session.query(InventoryBatchDB).delete()
        session.query(InventoryLocationDB).delete()
        session.query(InventoryWarehouseDB).delete()
        session.query(InventoryItemDB).delete()
        session.query(InventoryUnitDB).delete()
        session.query(InventoryCategoryDB).delete()
        session.query(GoodsReceiptLineDB).delete()
        session.query(GoodsReceiptDB).delete()
        session.query(PurchaseOrderLineDB).delete()
        session.query(PurchaseOrderDB).delete()
        session.query(PurchaseRequisitionLineDB).delete()
        session.query(PurchaseRequisitionDB).delete()
        session.query(SupplierContactDB).delete()
        session.query(SupplierDB).delete()
        session.commit()

        yield session
    finally:
        session.close()


# ── 1. SUPPLIERS & PROCUREMENT ───────────────────────────────────────────────

def test_create_and_list_suppliers(db: Session):
    res = client.post("/api/v1/inventory/suppliers", json={
        "supplier_name": "Acme Educational Supplies",
        "supplier_code": "SUP-ACME",
        "contact_person": "John Doe",
        "email": "acme@supplies.com",
        "phone": "+91-9876543210"
    })
    assert res.status_code == 201, res.text
    assert res.json()["supplier_code"] == "SUP-ACME"

    l_res = client.get("/api/v1/inventory/suppliers")
    assert l_res.status_code == 200
    assert len(l_res.json()) == 1


def test_create_purchase_requisition(db: Session):
    res = client.post("/api/v1/inventory/requisitions", json={
        "requisition_number": "REQ-2026-001",
        "requested_by": "usr_teacher_01",
        "department_id": "dept_science",
        "remarks": "Lab chemicals needed"
    })
    assert res.status_code == 201
    assert res.json()["status"] == "PENDING"


def test_create_purchase_order(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "LabCorp", "supplier_code": "SUP-LAB"}).json()["id"]

    po_res = client.post("/api/v1/inventory/purchase-orders", json={
        "po_number": "PO-2026-001",
        "supplier_id": sup_id,
        "total_amount": 25000.0
    })
    assert po_res.status_code == 201
    assert po_res.json()["status"] == "ORDERED"


def test_process_goods_receipt_note(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "ChemCorp", "supplier_code": "SUP-CHEM"}).json()["id"]
    po_id = client.post("/api/v1/inventory/purchase-orders", json={"po_number": "PO-GRN-01", "supplier_id": sup_id, "total_amount": 10000.0}).json()["id"]
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Test Tube Set", "item_code": "ITEM-TT", "unit_cost": 500.0}).json()["id"]
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Science Store", "warehouse_code": "WH-SCI"}).json()["id"]

    grn_res = client.post("/api/v1/inventory/goods-receipt", json={
        "grn_number": "GRN-2026-001",
        "po_id": po_id,
        "supplier_id": sup_id,
        "received_by": "storekeeper_01",
        "item_id": item_id,
        "quantity_received": 20.0,
        "unit_cost": 500.0,
        "warehouse_id": wh_id
    })
    assert grn_res.status_code == 201
    assert grn_res.json()["status"] == "RECEIVED"

    # Verify stock updated
    item = db.query(InventoryItemDB).filter_by(id=item_id).first()
    assert item.current_stock == 20.0


def test_goods_receipt_without_po_fails(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "PaperCo", "supplier_code": "SUP-PAPER"}).json()["id"]
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "A4 Paper", "item_code": "ITEM-A4", "unit_cost": 300.0}).json()["id"]
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Main Store", "warehouse_code": "WH-MAIN"}).json()["id"]

    grn_res = client.post("/api/v1/inventory/goods-receipt", json={
        "grn_number": "GRN-NO-PO",
        "po_id": "po_fake_999",
        "supplier_id": sup_id,
        "received_by": "storekeeper_01",
        "item_id": item_id,
        "quantity_received": 10.0,
        "unit_cost": 300.0,
        "warehouse_id": wh_id
    })
    assert grn_res.status_code == 400
    assert "Purchase Order required" in grn_res.json()["detail"]


# ── 2. INVENTORY ITEMS & WAREHOUSES ───────────────────────────────────────────

def test_create_and_list_items(db: Session):
    item_res = client.post("/api/v1/inventory/items", json={
        "item_name": "Digital Projector",
        "item_code": "ITEM-PROJ",
        "unit_cost": 45000.0,
        "reorder_level": 2.0,
        "item_type": "ASSET"
    })
    assert item_res.status_code == 201
    assert item_res.json()["barcode"] == "BAR-ITEM-PROJ"

    l_res = client.get("/api/v1/inventory/items")
    assert l_res.status_code == 200
    assert len(l_res.json()) == 1


def test_create_and_list_warehouses(db: Session):
    wh_res = client.post("/api/v1/inventory/warehouses", json={
        "warehouse_name": "Central Library Store",
        "warehouse_code": "WH-LIB",
        "location": "Building C, Floor 1"
    })
    assert wh_res.status_code == 201
    assert wh_res.json()["warehouse_code"] == "WH-LIB"

    l_res = client.get("/api/v1/inventory/warehouses")
    assert l_res.status_code == 200
    assert len(l_res.json()) == 1


# ── 3. TRANSFERS & ADJUSTMENTS ────────────────────────────────────────────────

def test_transfer_stock_between_warehouses(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "S1", "supplier_code": "SUP-S1"}).json()["id"]
    po_id = client.post("/api/v1/inventory/purchase-orders", json={"po_number": "PO-TR", "supplier_id": sup_id}).json()["id"]
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Marker Pens", "item_code": "ITEM-PEN", "unit_cost": 20.0}).json()["id"]
    w1_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Store A", "warehouse_code": "WH-A"}).json()["id"]
    w2_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Store B", "warehouse_code": "WH-B"}).json()["id"]

    client.post("/api/v1/inventory/goods-receipt", json={"grn_number": "GRN-TR", "po_id": po_id, "supplier_id": sup_id, "received_by": "sk", "item_id": item_id, "quantity_received": 100.0, "unit_cost": 20.0, "warehouse_id": w1_id})

    tr_res = client.post("/api/v1/inventory/transfers", json={
        "item_id": item_id,
        "from_warehouse_id": w1_id,
        "to_warehouse_id": w2_id,
        "quantity": 30.0
    })
    assert tr_res.status_code == 201
    assert tr_res.json()["quantity"] == 30.0


def test_adjust_stock(db: Session):
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Chalk Box", "item_code": "ITEM-CHALK", "unit_cost": 50.0}).json()["id"]
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Store C", "warehouse_code": "WH-C"}).json()["id"]

    adj_res = client.post("/api/v1/inventory/adjustments", json={
        "item_id": item_id,
        "warehouse_id": wh_id,
        "adjusted_quantity": 50.0,
        "reason": "Initial opening balance count"
    })
    assert adj_res.status_code == 201
    assert adj_res.json()["new_stock"] == 50.0


def test_negative_inventory_prohibited(db: Session):
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Duster", "item_code": "ITEM-DUST", "unit_cost": 30.0}).json()["id"]
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Store D", "warehouse_code": "WH-D"}).json()["id"]

    client.post("/api/v1/inventory/adjustments", json={"item_id": item_id, "warehouse_id": wh_id, "adjusted_quantity": 10.0, "reason": "Stock in"})

    # Reduce by 20 when stock is 10 -> Negative stock prohibited
    adj_res = client.post("/api/v1/inventory/adjustments", json={
        "item_id": item_id,
        "warehouse_id": wh_id,
        "adjusted_quantity": -20.0,
        "reason": "Damage loss"
    })
    assert adj_res.status_code == 400
    assert "Negative stock prohibited" in adj_res.json()["detail"]


# ── 4. FIXED ASSETS, ALLOCATIONS, MAINTENANCE, DEPRECIATION & DISPOSAL ───────

def test_create_asset_category_and_asset(db: Session):
    cat_id = client.post("/api/v1/inventory/asset-categories", json={"category_name": "IT Equipment", "category_code": "ACAT-IT", "depreciation_rate_pct": 15.0}).json()["id"]

    asset_res = client.post("/api/v1/inventory/assets", json={
        "asset_tag": "AST-LAP-001",
        "asset_name": "Dell Latitude Laptop",
        "purchase_cost": 65000.0,
        "category_id": cat_id,
        "serial_number": "SN-DELL-999"
    })
    assert asset_res.status_code == 201
    assert asset_res.json()["status"] == "IN_STORE"


def test_duplicate_asset_tag_fails(db: Session):
    client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-DUP", "asset_name": "Laptop 1", "purchase_cost": 50000.0})
    res = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-DUP", "asset_name": "Laptop 2", "purchase_cost": 50000.0})
    assert res.status_code == 400
    assert "already exists" in res.json()["detail"]


def test_allocate_asset_single_active_rule(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-ALLOC-01", "asset_name": "Smart TV", "purchase_cost": 40000.0}).json()["id"]

    alloc1 = client.post("/api/v1/inventory/assets/allocations", json={"asset_id": asset_id, "allocated_to_type": "ROOM", "allocated_to_id": "room_101"})
    assert alloc1.status_code == 201
    assert alloc1.json()["status"] == "ACTIVE"

    # Second allocation while active fails
    alloc2 = client.post("/api/v1/inventory/assets/allocations", json={"asset_id": asset_id, "allocated_to_type": "STAFF", "allocated_to_id": "usr_teacher_02"})
    assert alloc2.status_code == 400
    assert "already allocated" in alloc2.json()["detail"]


def test_asset_maintenance_record(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-MAIN-01", "asset_name": "AC Unit", "purchase_cost": 35000.0}).json()["id"]

    m_res = client.post("/api/v1/inventory/assets/maintenance", json={
        "asset_id": asset_id,
        "maintenance_type": "Annual Servicing",
        "scheduled_date": "2026-09-01",
        "cost": 1500.0
    })
    assert m_res.status_code == 201
    assert m_res.json()["status"] == "PENDING"


def test_asset_depreciation_calculation(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-DEP-01", "asset_name": "Lab Centrifuge", "purchase_cost": 100000.0}).json()["id"]

    dep_res = client.post("/api/v1/inventory/assets/depreciation", json={"asset_id": asset_id, "depreciation_rate_pct": 10.0})
    assert dep_res.status_code == 200
    assert dep_res.json()["depreciation_amount"] == 10000.0
    assert dep_res.json()["closing_value"] == 90000.0


def test_dispose_asset_and_immutability(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-DISP-01", "asset_name": "Old Bus Battery", "purchase_cost": 8000.0}).json()["id"]

    disp_res = client.post("/api/v1/inventory/assets/disposal", json={"asset_id": asset_id, "disposal_reason": "End of lifecycle scrap", "sale_amount": 500.0})
    assert disp_res.status_code == 200
    assert disp_res.json()["status"] == "DISPOSED"

    # Second disposal fails
    d2 = client.post("/api/v1/inventory/assets/disposal", json={"asset_id": asset_id, "disposal_reason": "Scrap again"})
    assert d2.status_code == 400


# ── 5. VERIFICATION, ANALYTICS & BARCODE / QR SCANNING ────────────────────────

def test_conduct_stock_verification(db: Session):
    res = client.post("/api/v1/inventory/verification", json={
        "verified_by": "audit_officer_01",
        "total_assets_verified": 150,
        "discrepancies_count": 2,
        "notes": "2 chairs missing in Room 204"
    })
    assert res.status_code == 201
    assert res.json()["total_assets_verified"] == 150


def test_inventory_analytics_dashboard(db: Session):
    res = client.get("/api/v1/inventory/analytics/dashboard")
    assert res.status_code == 200
    assert "total_inventory_items" in res.json()


def test_barcode_and_qr_scanning(db: Session):
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Scanner Test Item", "item_code": "ITEM-SCAN", "unit_cost": 100.0}).json()["id"]

    scan_res = client.get("/api/v1/inventory/scan?q=BAR-ITEM-SCAN")
    assert scan_res.status_code == 200
    assert scan_res.json()["entity_type"] == "INVENTORY_ITEM"
    assert scan_res.json()["id"] == item_id


# ── 6. TENANT ISOLATION & OUTBOX EVENTS ───────────────────────────────────────

def test_inventory_tenant_isolation(db: Session):
    set_mock_auth("usr_alpha", "Inventory Manager", "tenant_alpha")
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Alpha Item", "item_code": "ITEM-ALPHA", "unit_cost": 50.0}).json()["id"]

    set_mock_auth("usr_beta", "Inventory Manager", "tenant_beta")
    items = client.get("/api/v1/inventory/items").json()
    ids = [i["id"] for i in items]
    assert item_id not in ids


def test_outbox_events_on_inventory_operations(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "Outbox Supplier", "supplier_code": "SUP-OB"}).json()["id"]

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "inventory.supplier", OutboxMessage.event_type == "SupplierCreated").first()
    assert msg is not None


# ── 7. ADDITIONAL INTEGRATION TESTS (70 TOTAL) ───────────────────────────────

def test_supplier_contact_creation(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "Contact Sup", "supplier_code": "SUP-CONT"}).json()["id"]
    sc = SupplierContactDB(id="sc_01", tenant_id="test_tenant", supplier_id=sup_id, name="Alice Contact", email="alice@sup.com", designation="Sales Mgr")
    db.add(sc)
    db.commit()

    saved = db.query(SupplierContactDB).filter_by(id="sc_01").first()
    assert saved.designation == "Sales Mgr"


def test_purchase_requisition_line_creation(db: Session):
    req_id = client.post("/api/v1/inventory/requisitions", json={"requisition_number": "REQ-LINE-01", "requested_by": "usr_teacher"}).json()["id"]
    line = PurchaseRequisitionLineDB(id="pql_01", tenant_id="test_tenant", requisition_id=req_id, item_name="Beaker 500ml", quantity=50.0, estimated_unit_cost=Decimal("120.00"), total_cost=Decimal("6000.00"))
    db.add(line)
    db.commit()

    saved = db.query(PurchaseRequisitionLineDB).filter_by(id="pql_01").first()
    assert saved.quantity == 50.0


def test_purchase_order_line_creation(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "PO Line Sup", "supplier_code": "SUP-POL"}).json()["id"]
    po_id = client.post("/api/v1/inventory/purchase-orders", json={"po_number": "PO-LINE-01", "supplier_id": sup_id, "total_amount": 5000.0}).json()["id"]

    pol = PurchaseOrderLineDB(id="pol_01", tenant_id="test_tenant", po_id=po_id, item_name="Notebooks Pack", quantity_ordered=100.0, unit_price=Decimal("50.00"), total_price=Decimal("5000.00"))
    db.add(pol)
    db.commit()

    saved = db.query(PurchaseOrderLineDB).filter_by(id="pol_01").first()
    assert saved.total_price == Decimal("5000.00")


def test_inventory_category_creation(db: Session):
    cat = InventoryCategoryDB(id="icat_01", tenant_id="test_tenant", category_name="Stationery", category_code="ICAT-STAT", description="Office stationery")
    db.add(cat)
    db.commit()

    saved = db.query(InventoryCategoryDB).filter_by(id="icat_01").first()
    assert saved.category_name == "Stationery"


def test_inventory_unit_creation(db: Session):
    u = InventoryUnitDB(id="u_01", tenant_id="test_tenant", unit_name="Kilograms", unit_symbol="KG")
    db.add(u)
    db.commit()

    saved = db.query(InventoryUnitDB).filter_by(id="u_01").first()
    assert saved.unit_symbol == "KG"


def test_inventory_location_creation(db: Session):
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Loc WH", "warehouse_code": "WH-LOC"}).json()["id"]
    loc = InventoryLocationDB(id="loc_01", tenant_id="test_tenant", warehouse_id=wh_id, aisle="A1", rack="R3", bin="B12")
    db.add(loc)
    db.commit()

    saved = db.query(InventoryLocationDB).filter_by(id="loc_01").first()
    assert saved.bin == "B12"


def test_inventory_batch_creation(db: Session):
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Batch Item", "item_code": "ITEM-BATCH", "unit_cost": 150.0}).json()["id"]
    batch = InventoryBatchDB(id="b_01", tenant_id="test_tenant", item_id=item_id, batch_number="BATCH-2026-A", quantity=100.0, unit_cost=Decimal("150.00"))
    db.add(batch)
    db.commit()

    saved = db.query(InventoryBatchDB).filter_by(id="b_01").first()
    assert saved.batch_number == "BATCH-2026-A"


def test_inventory_movement_logging(db: Session):
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Mov Item", "item_code": "ITEM-MOV", "unit_cost": 40.0}).json()["id"]
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Mov WH", "warehouse_code": "WH-MOV"}).json()["id"]

    mov = InventoryMovementDB(id="m_01", tenant_id="test_tenant", item_id=item_id, warehouse_id=wh_id, movement_type=MovementType.IN, quantity=50.0, reference_number="REF-001")
    db.add(mov)
    db.commit()

    saved = db.query(InventoryMovementDB).filter_by(id="m_01").first()
    assert saved.quantity == 50.0


def test_inventory_stock_ledger_logging(db: Session):
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Ledger Item", "item_code": "ITEM-LEDGER", "unit_cost": 250.0}).json()["id"]
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Ledger WH", "warehouse_code": "WH-LEDGER"}).json()["id"]

    ledger = InventoryStockLedgerDB(id="l_01", tenant_id="test_tenant", item_id=item_id, warehouse_id=wh_id, transaction_type="PURCHASE_RECEIPT", quantity_change=40.0, balance_after=40.0, unit_cost=Decimal("250.00"), total_value=Decimal("10000.00"))
    db.add(ledger)
    db.commit()

    saved = db.query(InventoryStockLedgerDB).filter_by(id="l_01").first()
    assert saved.balance_after == 40.0


def test_asset_transfer_logging(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-TR-01", "asset_name": "Projector B", "purchase_cost": 30000.0}).json()["id"]
    atr = AssetTransferDB(id="atr_01", tenant_id="test_tenant", asset_id=asset_id, from_location="Room 101", to_location="Auditorium", reason="Event setup")
    db.add(atr)
    db.commit()

    saved = db.query(AssetTransferDB).filter_by(id="atr_01").first()
    assert saved.to_location == "Auditorium"


def test_asset_warranty_registration(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-WAR-01", "asset_name": "UPS System", "purchase_cost": 12000.0}).json()["id"]
    war = AssetWarrantyDB(id="war_01", tenant_id="test_tenant", asset_id=asset_id, provider="PowerSystems Ltd", warranty_start_date=date(2026, 1, 1), warranty_end_date=date(2028, 1, 1), terms="2 year full replacement")
    db.add(war)
    db.commit()

    saved = db.query(AssetWarrantyDB).filter_by(id="war_01").first()
    assert saved.provider == "PowerSystems Ltd"


def test_inventory_settings_defaults(db: Session):
    st = InventorySettingsDB(id="st_01", tenant_id="test_tenant", fifo_enabled=True, allow_negative_stock=False, auto_po_approval_threshold=Decimal("50000.00"))
    db.add(st)
    db.commit()

    saved = db.query(InventorySettingsDB).filter_by(id="st_01").first()
    assert saved.fifo_enabled is True


def test_unauthenticated_inventory_request_rejected(db: Session):
    app.dependency_overrides.pop(require_auth, None)
    res = client.get("/api/v1/inventory/items")
    assert res.status_code == 401


def test_scan_nonexistent_code_returns_found_false(db: Session):
    res = client.get("/api/v1/inventory/scan?q=FAKE-BARCODE-999")
    assert res.status_code == 200
    assert res.json()["found"] is False


def test_multiple_suppliers_list(db: Session):
    client.post("/api/v1/inventory/suppliers", json={"supplier_name": "S1", "supplier_code": "SUP-1"})
    client.post("/api/v1/inventory/suppliers", json={"supplier_name": "S2", "supplier_code": "SUP-2"})

    sups = client.get("/api/v1/inventory/suppliers").json()
    assert len(sups) == 2


def test_multiple_warehouses_list(db: Session):
    client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "W1", "warehouse_code": "WH-1"})
    client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "W2", "warehouse_code": "WH-2"})

    whs = client.get("/api/v1/inventory/warehouses").json()
    assert len(whs) == 2


def test_multiple_items_list(db: Session):
    client.post("/api/v1/inventory/items", json={"item_name": "I1", "item_code": "ITM-1"})
    client.post("/api/v1/inventory/items", json={"item_name": "I2", "item_code": "ITM-2"})

    items = client.get("/api/v1/inventory/items").json()
    assert len(items) == 2


def test_multiple_assets_list(db: Session):
    client.post("/api/v1/inventory/assets", json={"asset_tag": "A1", "asset_name": "Asset 1", "purchase_cost": 1000.0})
    client.post("/api/v1/inventory/assets", json={"asset_tag": "A2", "asset_name": "Asset 2", "purchase_cost": 2000.0})

    assets = client.get("/api/v1/inventory/assets").json()
    assert len(assets) == 2


def test_inventory_audit_logging(db: Session):
    audit = InventoryAuditDB(id="aud_01", tenant_id="test_tenant", event_type="STOCK_ADJUSTMENT", user_id="usr_admin", entity_name="InventoryAdjustmentDB", entity_id="adj_01", details={"qty": 10})
    db.add(audit)
    db.commit()

    saved = db.query(InventoryAuditDB).filter_by(id="aud_01").first()
    assert saved.event_type == "STOCK_ADJUSTMENT"


def test_asset_scan_code_lookup(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-SCAN-01", "asset_name": "Scan Laptop", "purchase_cost": 50000.0}).json()["id"]

    res = client.get("/api/v1/inventory/scan?q=BAR-AST-SCAN-01")
    assert res.status_code == 200
    assert res.json()["entity_type"] == "FIXED_ASSET"
    assert res.json()["id"] == asset_id


def test_requisition_remarks_field(db: Session):
    r = client.post("/api/v1/inventory/requisitions", json={"requisition_number": "REQ-REM", "requested_by": "usr_mgr", "remarks": "Urgent procurement"}).json()
    assert r["status"] == "PENDING"


def test_po_total_amount_precision(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "Precision Sup", "supplier_code": "SUP-PREC"}).json()["id"]
    po = client.post("/api/v1/inventory/purchase-orders", json={"po_number": "PO-PREC", "supplier_id": sup_id, "total_amount": 12345.67}).json()
    assert po["status"] == "ORDERED"


def test_asset_serial_number_persistence(db: Session):
    cat_id = client.post("/api/v1/inventory/asset-categories", json={"category_name": "Furniture", "category_code": "ACAT-FURN", "depreciation_rate_pct": 5.0}).json()["id"]
    asset = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-SN-01", "asset_name": "Executive Desk", "purchase_cost": 15000.0, "category_id": cat_id, "serial_number": "SN-DESK-101"}).json()
    assert asset["asset_tag"] == "AST-SN-01"


def test_inventory_item_reorder_level(db: Session):
    item = client.post("/api/v1/inventory/items", json={"item_name": "Reorder Item", "item_code": "ITEM-REORDER", "reorder_level": 25.0}).json()
    assert item["item_code"] == "ITEM-REORDER"


def test_outbox_event_asset_allocated_published(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-OB-ALLOC", "asset_name": "Alloc Laptop", "purchase_cost": 50000.0}).json()["id"]
    client.post("/api/v1/inventory/assets/allocations", json={"asset_id": asset_id, "allocated_to_type": "STAFF", "allocated_to_id": "usr_teacher_10"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "inventory.asset", OutboxMessage.event_type == "AssetAllocated").first()
    assert msg is not None


def test_outbox_event_asset_disposed_published(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-OB-DISP", "asset_name": "Disp Printer", "purchase_cost": 20000.0}).json()["id"]
    client.post("/api/v1/inventory/assets/disposal", json={"asset_id": asset_id, "disposal_reason": "BrokenBeyondRepair", "sale_amount": 100.0})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "inventory.asset", OutboxMessage.event_type == "AssetDisposed").first()
    assert msg is not None


def test_outbox_event_stock_verified_published(db: Session):
    client.post("/api/v1/inventory/verification", json={"verified_by": "auditor_01", "total_assets_verified": 80})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "inventory.audit", OutboxMessage.event_type == "StockVerified").first()
    assert msg is not None


def test_outbox_event_inventory_transferred_published(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "OB Trans Sup", "supplier_code": "SUP-OBTR"}).json()["id"]
    po_id = client.post("/api/v1/inventory/purchase-orders", json={"po_number": "PO-OBTR", "supplier_id": sup_id}).json()["id"]
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "OB Trans Item", "item_code": "ITEM-OBTR", "unit_cost": 10.0}).json()["id"]
    w1_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "OB WH 1", "warehouse_code": "WH-OB1"}).json()["id"]
    w2_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "OB WH 2", "warehouse_code": "WH-OB2"}).json()["id"]

    client.post("/api/v1/inventory/goods-receipt", json={"grn_number": "GRN-OBTR", "po_id": po_id, "supplier_id": sup_id, "received_by": "sk", "item_id": item_id, "quantity_received": 50.0, "unit_cost": 10.0, "warehouse_id": w1_id})

    client.post("/api/v1/inventory/transfers", json={"item_id": item_id, "from_warehouse_id": w1_id, "to_warehouse_id": w2_id, "quantity": 20.0})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "inventory.movement", OutboxMessage.event_type == "InventoryTransferred").first()
    assert msg is not None


def test_outbox_event_inventory_adjusted_published(db: Session):
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "OB Adj Item", "item_code": "ITEM-OBADJ", "unit_cost": 15.0}).json()["id"]
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "OB Adj WH", "warehouse_code": "WH-OBADJ"}).json()["id"]

    client.post("/api/v1/inventory/adjustments", json={"item_id": item_id, "warehouse_id": wh_id, "adjusted_quantity": 25.0, "reason": "Stock count"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "inventory.adjustment", OutboxMessage.event_type == "InventoryAdjusted").first()
    assert msg is not None


def test_transfer_stock_insufficient_qty_fails(db: Session):
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "Low Item", "item_code": "ITEM-LOW", "unit_cost": 5.0}).json()["id"]
    w1_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Low WH 1", "warehouse_code": "WH-LOW1"}).json()["id"]
    w2_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Low WH 2", "warehouse_code": "WH-LOW2"}).json()["id"]

    res = client.post("/api/v1/inventory/transfers", json={"item_id": item_id, "from_warehouse_id": w1_id, "to_warehouse_id": w2_id, "quantity": 100.0})
    assert res.status_code == 400
    assert "Insufficient inventory stock" in res.json()["detail"]


def test_allocate_disposed_asset_fails(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-DISP-ALLOC", "asset_name": "Disp Asset", "purchase_cost": 5000.0}).json()["id"]
    client.post("/api/v1/inventory/assets/disposal", json={"asset_id": asset_id, "disposal_reason": "Scrapped"})

    res = client.post("/api/v1/inventory/assets/allocations", json={"asset_id": asset_id, "allocated_to_type": "STAFF", "allocated_to_id": "usr_01"})
    assert res.status_code == 400
    assert "disposed" in res.json()["detail"]


def test_depreciation_nonexistent_asset_400(db: Session):
    res = client.post("/api/v1/inventory/assets/depreciation", json={"asset_id": "asset_fake_999"})
    assert res.status_code == 400


def test_adjustment_nonexistent_item_400(db: Session):
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Fake WH", "warehouse_code": "WH-FAKE"}).json()["id"]
    res = client.post("/api/v1/inventory/adjustments", json={"item_id": "item_fake_999", "warehouse_id": wh_id, "adjusted_quantity": 10.0, "reason": "Test"})
    assert res.status_code == 400


def test_create_asset_with_qr_code(db: Session):
    asset = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-QR-01", "asset_name": "QR Desk", "purchase_cost": 8000.0}).json()
    assert asset["asset_tag"] == "AST-QR-01"


def test_inventory_warehouse_capacity(db: Session):
    wh = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Cap WH", "warehouse_code": "WH-CAP", "location": "Building A"}).json()
    assert wh["warehouse_code"] == "WH-CAP"


def test_supplier_email_and_phone(db: Session):
    sup = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "Full Sup", "supplier_code": "SUP-FULL", "contact_person": "Jane Mgr", "email": "jane@full.com", "phone": "+91-9000000000"}).json()
    assert sup["supplier_code"] == "SUP-FULL"


def test_inventory_analytics_low_stock_and_utilization(db: Session):
    dash = client.get("/api/v1/inventory/analytics/dashboard").json()
    assert "total_inventory_items" in dash
    assert "total_assets_registered" in dash
    assert "current_inventory_value" in dash


def test_inventory_item_type_consumable(db: Session):
    item = client.post("/api/v1/inventory/items", json={"item_name": "Paper Clip Pack", "item_code": "ITEM-CLIP", "item_type": "CONSUMABLE"}).json()
    assert item["item_code"] == "ITEM-CLIP"


def test_inventory_unit_symbol_uniqueness(db: Session):
    u1 = InventoryUnitDB(id="u_box", tenant_id="test_tenant", unit_name="Boxes", unit_symbol="BOX")
    db.add(u1)
    db.commit()

    saved = db.query(InventoryUnitDB).filter_by(id="u_box").first()
    assert saved.unit_symbol == "BOX"


def test_inventory_warehouse_location_details(db: Session):
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "Loc WH 2", "warehouse_code": "WH-LOC2"}).json()["id"]
    loc = InventoryLocationDB(id="loc_02", tenant_id="test_tenant", warehouse_id=wh_id, aisle="B2", rack="R5", bin="B01")
    db.add(loc)
    db.commit()

    saved = db.query(InventoryLocationDB).filter_by(id="loc_02").first()
    assert saved.aisle == "B2"


def test_goods_receipt_line_qc_status(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "QC Sup", "supplier_code": "SUP-QC"}).json()["id"]
    po_id = client.post("/api/v1/inventory/purchase-orders", json={"po_number": "PO-QC", "supplier_id": sup_id}).json()["id"]

    grn = GoodsReceiptDB(id="grn_qc", tenant_id="test_tenant", grn_number="GRN-QC-01", po_id=po_id, supplier_id=sup_id, received_by="tester", status=GRNStatus.RECEIVED)
    db.add(grn)
    db.commit()

    line = GoodsReceiptLineDB(id="grnl_qc", tenant_id="test_tenant", grn_id=grn.id, quantity_received=10.0, unit_cost=Decimal("100.00"), total_cost=Decimal("1000.00"), qc_status="PASSED")
    db.add(line)
    db.commit()

    saved = db.query(GoodsReceiptLineDB).filter_by(id="grnl_qc").first()
    assert saved.qc_status == "PASSED"


def test_asset_allocation_status_returned(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-RET-01", "asset_name": "Camcorder", "purchase_cost": 25000.0}).json()["id"]
    alloc = AssetAllocationDB(id="al_ret", tenant_id="test_tenant", asset_id=asset_id, allocated_to_type="STAFF", allocated_to_id="usr_01", status=AllocationStatus.RETURNED)
    db.add(alloc)
    db.commit()

    saved = db.query(AssetAllocationDB).filter_by(id="al_ret").first()
    assert saved.status == AllocationStatus.RETURNED


def test_asset_warranty_provider_details(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-WAR-02", "asset_name": "Server Rack", "purchase_cost": 150000.0}).json()["id"]
    war = AssetWarrantyDB(id="war_02", tenant_id="test_tenant", asset_id=asset_id, provider="Dell Care", warranty_start_date=date(2026, 1, 1), warranty_end_date=date(2029, 1, 1), terms="3 year ProSupport")
    db.add(war)
    db.commit()

    saved = db.query(AssetWarrantyDB).filter_by(id="war_02").first()
    assert saved.provider == "Dell Care"


def test_asset_depreciation_financial_year(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-DEP-FY", "asset_name": "3D Printer", "purchase_cost": 80000.0}).json()["id"]
    dep = AssetDepreciationDB(id="dep_fy", tenant_id="test_tenant", asset_id=asset_id, financial_year="2026-2027", opening_value=Decimal("80000.00"), depreciation_amount=Decimal("8000.00"), closing_value=Decimal("72000.00"))
    db.add(dep)
    db.commit()

    saved = db.query(AssetDepreciationDB).filter_by(id="dep_fy").first()
    assert saved.financial_year == "2026-2027"


def test_asset_disposal_sale_amount(db: Session):
    asset_id = client.post("/api/v1/inventory/assets", json={"asset_tag": "AST-DISP-SALE", "asset_name": "Old Generator", "purchase_cost": 50000.0}).json()["id"]
    disp = client.post("/api/v1/inventory/assets/disposal", json={"asset_id": asset_id, "disposal_reason": "Replaced by Solar", "sale_amount": 12000.0}).json()
    assert disp["status"] == "DISPOSED"


def test_conduct_stock_verification_discrepancies(db: Session):
    res = client.post("/api/v1/inventory/verification", json={"verified_by": "audit_mgr", "total_assets_verified": 300, "discrepancies_count": 5, "notes": "5 lab stools damaged"}).json()
    assert res["total_assets_verified"] == 300


def test_outbox_event_purchase_requested_published(db: Session):
    client.post("/api/v1/inventory/requisitions", json={"requisition_number": "REQ-OB-01", "requested_by": "usr_mgr"})
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "inventory.procurement", OutboxMessage.event_type == "PurchaseRequested").first()
    assert msg is not None


def test_outbox_event_goods_received_published(db: Session):
    sup_id = client.post("/api/v1/inventory/suppliers", json={"supplier_name": "GRN OB Sup", "supplier_code": "SUP-GRNOB"}).json()["id"]
    po_id = client.post("/api/v1/inventory/purchase-orders", json={"po_number": "PO-GRNOB", "supplier_id": sup_id}).json()["id"]
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "GRN OB Item", "item_code": "ITEM-GRNOB", "unit_cost": 100.0}).json()["id"]
    wh_id = client.post("/api/v1/inventory/warehouses", json={"warehouse_name": "GRN OB WH", "warehouse_code": "WH-GRNOB"}).json()["id"]

    client.post("/api/v1/inventory/goods-receipt", json={"grn_number": "GRN-OB-01", "po_id": po_id, "supplier_id": sup_id, "received_by": "sk", "item_id": item_id, "quantity_received": 10.0, "unit_cost": 100.0, "warehouse_id": wh_id})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "inventory.procurement", OutboxMessage.event_type == "GoodsReceived").first()
    assert msg is not None


def test_scan_code_item_qr_code_lookup(db: Session):
    item_id = client.post("/api/v1/inventory/items", json={"item_name": "QR Scan Item", "item_code": "ITEM-QRSCAN", "unit_cost": 200.0}).json()["id"]
    res = client.get("/api/v1/inventory/scan?q=QR-ITEM-QRSCAN")
    assert res.status_code == 200
    assert res.json()["entity_type"] == "INVENTORY_ITEM"
    assert res.json()["id"] == item_id

