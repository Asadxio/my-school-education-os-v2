"""
Phase 3E-D: Inventory Management Engine
Unit & Integration Tests (32 tests)
"""

import pytest
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from fastapi import FastAPI

from src.shared.events.outbox import Base

import src.domain.inventory.infrastructure.models
import src.shared.events.audit

from src.domain.inventory.application.services import InventoryService
from src.domain.inventory.presentation.api import router, get_db
from src.domain.inventory.infrastructure.models import (
    AssetStatus, ProcurementStatus, GRNStatus, AuditStatus,
    StockMovementType,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def engine():
    _engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=_engine)
    yield _engine


@pytest.fixture
def db(engine):
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            try:
                conn.execute(table.delete())
            except Exception:
                pass
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def svc(db):
    return InventoryService(db)


@pytest.fixture
def client(db):
    app = FastAPI()
    app.include_router(router)

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    return TestClient(app)


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_vendor(svc):
    return svc.create_vendor({"vendor_code": "V001", "name": "ABC Supplies"})


def make_store(svc):
    return svc.create_store({"store_code": "ST001", "name": "Main Store"})


def make_item(svc, item_type="CONSUMABLE"):
    return svc.create_item({
        "item_code": f"ITEM-{item_type[:3]}-001",
        "name": f"Test {item_type}",
        "item_type": item_type,
        "unit_of_measure": "PCS",
        "standard_cost": 100.0,
        "reorder_level": 10,
    })


def make_asset_item(svc):
    return svc.create_item({
        "item_code": "ASSET-LAPTOP-001",
        "name": "Laptop Dell",
        "item_type": "ASSET",
        "unit_of_measure": "PCS",
        "standard_cost": 50000.0,
        "is_depreciable": True,
        "depreciation_method": "STRAIGHT_LINE",
        "depreciation_rate": 20.0,
        "useful_life_years": 5,
    })


# ── Vendor Tests ──────────────────────────────────────────────────────────────

def test_create_vendor(svc):
    v = make_vendor(svc)
    assert v.id is not None
    assert v.vendor_code == "V001"
    assert not v.blacklisted


def test_blacklist_vendor(svc):
    v = make_vendor(svc)
    v = svc.blacklist_vendor(v.id, "Late delivery history")
    assert v.blacklisted
    assert v.blacklist_reason == "Late delivery history"


def test_list_vendors_excludes_blacklisted(svc):
    v = make_vendor(svc)
    svc.blacklist_vendor(v.id, "Test")
    vendors = svc.list_vendors()
    assert all(not vnd.blacklisted for vnd in vendors)


# ── Item Tests ─────────────────────────────────────────────────────────────────

def test_create_item(svc):
    item = make_item(svc)
    assert item.id is not None
    assert item.item_type.value == "CONSUMABLE"


def test_item_by_barcode(svc):
    svc.create_item({
        "item_code": "BARCODE-001",
        "name": "Barcode Item",
        "item_type": "CONSUMABLE",
        "unit_of_measure": "PCS",
        "barcode": "8901234567890",
    })
    found = svc.get_item_by_barcode("8901234567890")
    assert found is not None
    assert found.item_code == "BARCODE-001"


# ── Asset Engine Tests ─────────────────────────────────────────────────────────

def test_register_asset(svc):
    store = make_store(svc)
    item = make_asset_item(svc)
    asset = svc.register_asset({
        "item_id": item.id,
        "store_id": store.id,
        "asset_tag": "LAPTOP-001",
        "serial_number": "SN-12345",
        "purchase_date": date.today(),
        "purchase_cost": 50000.0,
        "depreciation_method": "STRAIGHT_LINE",
        "depreciation_rate": 20.0,
        "useful_life_years": 5,
    })
    assert asset.status == AssetStatus.IN_STORE
    assert asset.asset_tag == "LAPTOP-001"


def test_asset_issue_and_return(svc):
    store = make_store(svc)
    item = make_asset_item(svc)
    asset = svc.register_asset({
        "item_id": item.id,
        "store_id": store.id,
        "asset_tag": "LAPTOP-002",
        "purchase_cost": 50000.0,
    })

    issue = svc.issue_asset(
        asset_id=asset.id,
        issued_to_id="STAFF001",
        issued_to_type="STAFF",
        issued_by="STOREKEEPER1",
        expected_return_date=None,
        condition_at_issue="GOOD",
    )
    assert not issue.is_returned
    updated_asset = svc.asset_repo.get(asset.id)
    assert updated_asset.status == AssetStatus.ISSUED

    returned = svc.return_asset(asset.id, "STOREKEEPER1", "GOOD", "Returned on time")
    assert returned.is_returned
    final_asset = svc.asset_repo.get(asset.id)
    assert final_asset.status == AssetStatus.IN_STORE


def test_asset_issue_already_issued_raises(svc):
    store = make_store(svc)
    item = make_asset_item(svc)
    asset = svc.register_asset({
        "item_id": item.id, "store_id": store.id, "asset_tag": "LAPTOP-003",
    })
    svc.issue_asset(asset.id, "STAFF001", "STAFF", None, None, None)
    with pytest.raises(ValueError, match="cannot be issued"):
        svc.issue_asset(asset.id, "STAFF002", "STAFF", None, None, None)


def test_asset_depreciation_straight_line(svc):
    store = make_store(svc)
    item = make_asset_item(svc)
    asset = svc.register_asset({
        "item_id": item.id,
        "store_id": store.id,
        "asset_tag": "LAPTOP-DEP-001",
        "purchase_cost": 50000.0,
        "depreciation_method": "STRAIGHT_LINE",
        "useful_life_years": 5,
    })
    result = svc.compute_depreciation(asset.id)
    assert result["period_depreciation"] == 10000.0  # 50000 / 5
    assert result["book_value"] == 40000.0


def test_asset_disposal(svc):
    store = make_store(svc)
    item = make_asset_item(svc)
    asset = svc.register_asset({
        "item_id": item.id, "store_id": store.id, "asset_tag": "LAPTOP-SCRAPPED",
    })
    disposed = svc.dispose_asset(asset.id, "End of life", Decimal("5000"), "ADMIN")
    assert disposed.status == AssetStatus.DISPOSED


# ── Procurement Engine Tests ──────────────────────────────────────────────────

def test_po_full_lifecycle(svc):
    vendor = make_vendor(svc)
    store = make_store(svc)
    item = make_item(svc)

    po = svc.create_purchase_order(
        {"po_number": "PO-2024-001", "vendor_id": vendor.id, "store_id": store.id},
        [{"item_id": item.id, "quantity_ordered": 100, "unit_price": 50.0}],
    )
    assert po.status == ProcurementStatus.DRAFT
    assert float(po.total_amount) > 0

    po = svc.submit_po(po.id)
    assert po.status == ProcurementStatus.SUBMITTED

    po = svc.approve_po(po.id, "PRINCIPAL1")
    assert po.status == ProcurementStatus.APPROVED
    assert po.approved_by == "PRINCIPAL1"


def test_po_reject(svc):
    vendor = make_vendor(svc)
    store = make_store(svc)
    item = make_item(svc)
    po = svc.create_purchase_order(
        {"po_number": "PO-2024-REJ", "vendor_id": vendor.id, "store_id": store.id},
        [{"item_id": item.id, "quantity_ordered": 10, "unit_price": 100.0}],
    )
    svc.submit_po(po.id)
    po = svc.reject_po(po.id, "Budget exceeded")
    assert po.status == ProcurementStatus.REJECTED


def test_grn_and_stock_update(svc):
    vendor = make_vendor(svc)
    store = make_store(svc)
    item = make_item(svc)

    po = svc.create_purchase_order(
        {"po_number": "PO-GRN-001", "vendor_id": vendor.id, "store_id": store.id},
        [{"item_id": item.id, "quantity_ordered": 50, "unit_price": 100.0}],
    )
    svc.submit_po(po.id)
    svc.approve_po(po.id, "ADMIN")

    grn = svc.create_grn(
        po_id=po.id,
        data={"grn_number": "GRN-001", "store_id": store.id, "received_by": "STOREKEEPER"},
        line_items=[{
            "item_id": item.id,
            "quantity_received": 50,
            "quantity_accepted": 50,
            "unit_price": 100.0,
        }],
    )
    assert grn.status == GRNStatus.PENDING

    grn = svc.accept_grn(grn.id, "INSPECTOR1", "All good")
    assert grn.status == GRNStatus.ACCEPTED

    # Stock should now be updated
    ledger = svc.get_stock(store.id, item.id)
    assert ledger is not None
    assert float(ledger.quantity_on_hand) == 50.0


# ── Stock Engine Tests ────────────────────────────────────────────────────────

def test_consumable_issue_and_return(svc):
    store = make_store(svc)
    item = make_item(svc)

    # Seed stock manually via ledger
    svc.ledger_repo.adjust_quantity(store.id, item.id, Decimal("100"))

    mvt = svc.issue_consumable(
        store_id=store.id, item_id=item.id, quantity=30,
        issued_to_id="DEPT001", issued_to_type="DEPARTMENT",
        performed_by="STOREKEEPER", remarks=None,
    )
    assert mvt.movement_type == StockMovementType.ISSUE
    ledger = svc.get_stock(store.id, item.id)
    assert float(ledger.quantity_on_hand) == 70.0

    svc.return_consumable(store.id, item.id, 10, "STOREKEEPER", None)
    ledger = svc.get_stock(store.id, item.id)
    assert float(ledger.quantity_on_hand) == 80.0


def test_insufficient_stock_raises(svc):
    store = make_store(svc)
    item = make_item(svc, "CONSUMABLE")
    with pytest.raises(ValueError, match="Insufficient stock"):
        svc.issue_consumable(store.id, item.id, 999, "DEPT", "DEPARTMENT", None, None)


# ── Store Transfer Tests ──────────────────────────────────────────────────────

def test_store_transfer_lifecycle(svc):
    s1 = svc.create_store({"store_code": "STORE-A", "name": "Store A"})
    s2 = svc.create_store({"store_code": "STORE-B", "name": "Store B"})
    item = make_item(svc)

    # Seed source stock
    svc.ledger_repo.adjust_quantity(s1.id, item.id, Decimal("100"))

    transfer = svc.create_store_transfer(
        from_store_id=s1.id,
        to_store_id=s2.id,
        transfer_number="TRF-001",
        requested_by="ADMIN",
        line_items=[{"item_id": item.id, "quantity_requested": 40}],
    )
    assert transfer.status == "PENDING"

    transfer = svc.dispatch_transfer(transfer.id, "MANAGER1")
    assert transfer.status == "DISPATCHED"
    # Source store deducted
    src_ledger = svc.get_stock(s1.id, item.id)
    assert float(src_ledger.quantity_on_hand) == 60.0

    transfer = svc.receive_transfer(transfer.id)
    assert transfer.status == "RECEIVED"
    # Destination store credited
    dst_ledger = svc.get_stock(s2.id, item.id)
    assert float(dst_ledger.quantity_on_hand) == 40.0


# ── Audit Engine Tests ────────────────────────────────────────────────────────

def test_stock_audit_and_adjustment(svc):
    store = make_store(svc)
    item = make_item(svc)
    # Seed stock = 100
    svc.ledger_repo.adjust_quantity(store.id, item.id, Decimal("100"))

    audit = svc.create_stock_audit(store.id, "AUD-001", date.today(), "AUDITOR1")
    assert audit.status == AuditStatus.PLANNED

    # Physical count finds only 95
    svc.record_physical_count(audit.id, item.id, 95)

    completed = svc.complete_audit(audit.id, "MANAGER")
    # Discrepancy found → adjustment movement generated
    assert completed.status == AuditStatus.DISCREPANCY_FOUND

    # Stock adjusted to 95
    ledger = svc.get_stock(store.id, item.id)
    assert float(ledger.quantity_on_hand) == 95.0


# ── Analytics Tests ───────────────────────────────────────────────────────────

def test_inventory_valuation(svc):
    store = make_store(svc)
    item = make_item(svc)
    svc.ledger_repo.adjust_quantity(store.id, item.id, Decimal("50"), Decimal("100"))

    val = svc.get_inventory_valuation()
    assert "total_valuation" in val
    assert val["total_valuation"] >= 5000.0


def test_po_summary(svc):
    summary = svc.get_po_summary()
    assert "po_count_by_status" in summary
    assert "total" in summary


def test_asset_summary(svc):
    summary = svc.get_asset_summary()
    assert "total_assets" in summary
    assert "by_status" in summary


# ── API Integration Tests ──────────────────────────────────────────────────────

def test_api_create_vendor(client):
    r = client.post("/inventory/vendors", json={"vendor_code": "V-API-01", "name": "API Vendor"})
    assert r.status_code == 201
    assert r.json()["vendor_code"] == "V-API-01"


def test_api_create_store(client):
    r = client.post("/inventory/stores", json={"store_code": "API-STORE", "name": "API Store"})
    assert r.status_code == 201


def test_api_create_item_and_barcode_lookup(client):
    r = client.post("/inventory/items", json={
        "item_code": "API-ITEM-001",
        "name": "API Test Item",
        "item_type": "CONSUMABLE",
        "unit_of_measure": "PCS",
        "barcode": "1234567890123",
    })
    assert r.status_code == 201
    lookup = client.get("/inventory/items/barcode/1234567890123")
    assert lookup.status_code == 200
    assert lookup.json()["item_code"] == "API-ITEM-001"


def test_api_po_workflow(client):
    v = client.post("/inventory/vendors", json={"vendor_code": "V-PO-01", "name": "PO Vendor"}).json()
    s = client.post("/inventory/stores", json={"store_code": "ST-PO-01", "name": "PO Store"}).json()
    i = client.post("/inventory/items", json={
        "item_code": "PO-ITEM-001", "name": "PO Item", "item_type": "CONSUMABLE",
        "unit_of_measure": "PCS",
    }).json()

    po = client.post("/inventory/purchase-orders", json={
        "po_number": "API-PO-001",
        "vendor_id": v["id"],
        "store_id": s["id"],
        "line_items": [{"item_id": i["id"], "quantity_ordered": 20, "unit_price": 200.0}],
    })
    assert po.status_code == 201
    assert po.json()["status"] == "DRAFT"

    submitted = client.post(f"/inventory/purchase-orders/{po.json()['id']}/submit")
    assert submitted.json()["status"] == "SUBMITTED"

    approved = client.post(
        f"/inventory/purchase-orders/{po.json()['id']}/approve",
        json={"approved_by": "PRINCIPAL"},
    )
    assert approved.json()["status"] == "APPROVED"


def test_api_analytics_valuation(client):
    r = client.get("/inventory/analytics/valuation")
    assert r.status_code == 200
    assert "total_valuation" in r.json()


def test_api_asset_depreciation(client):
    # Register a store, item, asset
    s = client.post("/inventory/stores", json={"store_code": "DEP-STORE", "name": "Dep Store"}).json()
    i = client.post("/inventory/items", json={
        "item_code": "DEP-ITEM-001", "name": "Dep Item", "item_type": "ASSET",
        "unit_of_measure": "PCS", "is_depreciable": True,
        "depreciation_method": "STRAIGHT_LINE", "useful_life_years": 5,
    }).json()
    a = client.post("/inventory/assets", json={
        "item_id": i["id"], "store_id": s["id"], "asset_tag": "API-ASSET-DEP-01",
        "purchase_cost": 50000.0, "depreciation_method": "STRAIGHT_LINE", "useful_life_years": 5,
    }).json()

    dep = client.post(f"/inventory/assets/{a['id']}/depreciate")
    assert dep.status_code == 200
    assert dep.json()["period_depreciation"] == 10000.0
    assert dep.json()["book_value"] == 40000.0
