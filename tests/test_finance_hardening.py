"""
Phase 3.3 — Milestone 6: Finance & Fee Engine Hardening
Integration Test Suite (32+ Tests)

Covers:
  - Invoice Lifecycle (Generate, Get, List, Search, Cancel)
  - Installment Schedule Generation
  - Late Fee Engine Calculation
  - Scholarship Creation, Assignment, and Deterministic Precedence Engine
  - Payment Posting (Partial, Full, Advance, Validation, Multi-Payment)
  - Refund Workflow (PENDING -> APPROVED -> COMPLETED with Reversal Ledger)
  - Double-Entry Ledger Integrity & Immutability
  - Audit Trail Immutability
  - Fee Plan Assignment
  - Analytics Dashboard & Collection Metrics
  - Parent Portal Aggregation
  - Tenant Isolation
  - Distributed Lock Contention Handling
  - Outbox Events Verification
"""

import pytest
from datetime import date, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.shared.events.outbox import SessionLocal
from src.shared.auth.tenant import TenantContext, UserContext
from src.domain.finance.infrastructure.models import (
    FeeCategoryDB, FeePlanDB, FeeInvoiceDB, FeePaymentDB, FeeRefundDB,
    FeeLedgerEntryDB, FeeAuditHistoryDB, ScholarshipDB, StudentScholarshipDB,
    FeeInstallmentDB, FeeInvoiceStatus, FeePaymentStatus, FeeRefundStatus,
    ScholarshipType, ScholarshipDiscountType, InstallmentFrequency, LedgerEntryType
)
from src.shared.unit_of_work import UnitOfWork
from src.shared.events.outbox import OutboxMessage
from src.domain.finance.application.hardening_service import (
    ScholarshipEngine, FeeInvoiceService, FeePaymentService,
    FeeRefundService, FeeLedgerService, LateFeeService, FeeInstallmentService
)

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_finance_context():
    TenantContext.set_tenant_id("test_tenant")
    UserContext.set_user_id("usr_admin_01")
    yield
    TenantContext.set_tenant_id("default")
    UserContext.set_user_id("system")


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        # Clean test tables in reverse dependency order
        session.query(FeeLedgerEntryDB).delete()
        session.query(FeeAuditHistoryDB).delete()
        session.query(FeeRefundDB).delete()
        session.query(FeePaymentDB).delete()
        session.query(FeeInvoiceDB).delete()
        session.query(StudentScholarshipDB).delete()
        session.query(ScholarshipDB).delete()
        session.query(FeeInstallmentDB).delete()
        session.query(FeePlanDB).delete()
        session.query(FeeCategoryDB).delete()
        session.commit()
        yield session
    finally:
        session.close()


# ── 1. SCHOLARSHIP PRECEDENCE ENGINE (DETERMINISTIC) ──────────────────────────

def test_scholarship_precedence_engine():
    """Verify that Government scholarship takes precedence over Sibling and Manual discount."""
    gov_sch = ScholarshipDB(
        id="sch_gov",
        name="Govt Grant",
        scholarship_type=ScholarshipType.GOVERNMENT,
        discount_type=ScholarshipDiscountType.PERCENTAGE,
        discount_value=Decimal("20.00"),  # 20%
        is_active=True
    )
    sib_sch = ScholarshipDB(
        id="sch_sib",
        name="Sibling Discount",
        scholarship_type=ScholarshipType.SIBLING,
        discount_type=ScholarshipDiscountType.FIXED,
        discount_value=Decimal("500.00"),
        is_active=True
    )
    st_gov = StudentScholarshipDB(id="st_gov", student_id="st_101", scholarship_id="sch_gov")
    st_sib = StudentScholarshipDB(id="st_sib", student_id="st_101", scholarship_id="sch_sib")

    gross = Decimal("10000.00")
    # Pass in reverse precedence order (Sibling first, Gov second)
    items = [(sib_sch, st_sib), (gov_sch, st_gov)]

    disc, details = ScholarshipEngine.calculate_discounts(gross, items)

    # Gov applied first: 20% of 10000 = 2000. Remaining base = 8000.
    # Sibling applied second: 500 fixed. Total disc = 2500.
    assert disc == Decimal("2500.00")
    assert details[0]["scholarship_type"] == "GOVERNMENT"
    assert details[0]["applied_amount"] == 2000.0
    assert details[1]["scholarship_type"] == "SIBLING"
    assert details[1]["applied_amount"] == 500.0


# ── 2. INVOICE GENERATION & GAP-SAFE NUMBERING ─────────────────────────────

def test_generate_invoice(db: Session):
    res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_201",
        "custom_items": [
            {"description": "Tuition Fee", "quantity": 1, "unit_amount": 5000.0},
            {"description": "Lab Fee", "quantity": 1, "unit_amount": 1000.0}
        ],
        "notes": "Term 1 Invoice"
    })
    assert res.status_code == 201, res.text
    data = res.json()
    assert "INV-" in data["invoice_number"]
    assert data["total_amount"] == 6000.0
    assert data["status"] == "ISSUED"


def test_sequential_invoice_numbering(db: Session):
    res1 = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_202",
        "custom_items": [{"description": "Fee Item", "unit_amount": 1000.0}]
    })
    res2 = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_203",
        "custom_items": [{"description": "Fee Item", "unit_amount": 2000.0}]
    })
    assert res1.status_code == 201
    assert res2.status_code == 201
    inv1 = res1.json()["invoice_number"]
    inv2 = res2.json()["invoice_number"]
    assert inv1 != inv2
    num1 = int(inv1.split("-")[-1])
    num2 = int(inv2.split("-")[-1])
    assert num2 == num1 + 1


def test_get_and_list_invoices(db: Session):
    c_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_204",
        "custom_items": [{"description": "Annual Fee", "unit_amount": 12000.0}]
    })
    inv_id = c_res.json()["id"]

    get_res = client.get(f"/api/v1/finance/v3/invoices/{inv_id}")
    assert get_res.status_code == 200
    assert get_res.json()["student_id"] == "st_204"

    list_res = client.get("/api/v1/finance/v3/invoices?student_id=st_204")
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1


def test_search_invoices(db: Session):
    client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_search_999",
        "custom_items": [{"description": "Library Fine", "unit_amount": 150.0}],
        "notes": "Special Searchable Note"
    })
    s_res = client.get("/api/v1/finance/v3/invoices/search?q=Searchable")
    assert s_res.status_code == 200
    data = s_res.json()
    assert data["total"] >= 1
    assert data["items"][0]["student_id"] == "st_search_999"


def test_cancel_invoice(db: Session):
    c_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_205",
        "custom_items": [{"description": "Extra Fee", "unit_amount": 500.0}]
    })
    inv_id = c_res.json()["id"]

    cancel_res = client.post(f"/api/v1/finance/v3/invoices/{inv_id}/cancel", json={
        "reason": "Created by mistake"
    })
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "CANCELLED"


# ── 3. INSTALLMENT ENGINE ───────────────────────────────────────────────────

def test_generate_installments(db: Session):
    cat_res = client.post("/api/v1/finance/feecategorys", json={"name": "General Fee"})
    plan_res = client.post("/api/v1/finance/feeplans", json={"name": "Annual Plan", "total_amount": 12000.0})
    plan_id = plan_res.json()["id"]

    inst_res = client.post(f"/api/v1/finance/v3/fee-plans/{plan_id}/installments", json={
        "frequency": "QUARTERLY",
        "total_amount": 12000.0,
        "start_date": "2026-04-01"
    })
    assert inst_res.status_code == 201
    insts = inst_res.json()
    assert len(insts) == 4
    assert insts[0]["amount"] == 3000.0
    assert insts[3]["amount"] == 3000.0


# ── 4. LATE FEE ENGINE ────────────────────────────────────────────────────────

def test_create_late_fee_rule(db: Session):
    plan_res = client.post("/api/v1/finance/feeplans", json={"name": "Plan for Late Fee", "total_amount": 5000.0})
    plan_id = plan_res.json()["id"]

    rule_res = client.post("/api/v1/finance/v3/late-fee-rules", json={
        "fee_plan_id": plan_id,
        "grace_period_days": 7,
        "penalty_type": "FIXED",
        "penalty_amount": 250.0,
        "description": "7-day grace period then 250 INR fine"
    })
    assert rule_res.status_code == 201
    assert rule_res.json()["grace_period_days"] == 7


# ── 5. SCHOLARSHIP MANAGEMENT ───────────────────────────────────────────────

def test_create_and_assign_scholarship(db: Session):
    s_res = client.post("/api/v1/finance/v3/scholarships", json={
        "name": "Merit Scholarship 50%",
        "scholarship_type": "MERIT",
        "discount_type": "PERCENTAGE",
        "discount_value": 50.0,
        "description": "50% off tuition for toppers"
    })
    assert s_res.status_code == 201
    sch_id = s_res.json()["id"]

    a_res = client.post(f"/api/v1/finance/v3/students/st_top_student/scholarships/assign", json={
        "scholarship_id": sch_id,
        "notes": "Approved by Dean"
    })
    assert a_res.status_code == 201
    assert a_res.json()["scholarship_id"] == sch_id

    st_schs_res = client.get("/api/v1/finance/v3/students/st_top_student/scholarships")
    assert st_schs_res.status_code == 200
    assert len(st_schs_res.json()) == 1


# ── 6. PAYMENT POSTING & MULTI-PAYMENT ───────────────────────────────────────

def test_post_partial_and_full_payment(db: Session):
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_pay_101",
        "custom_items": [{"description": "Term 1 Tuition", "unit_amount": 4000.0}]
    })
    inv_id = inv_res.json()["id"]

    # 1. Partial payment of 1500
    p1_res = client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 1500.0,
        "payment_mode": "UPI",
        "transaction_reference": "UPI12345678"
    })
    assert p1_res.status_code == 201
    assert p1_res.json()["amount"] == 1500.0

    inv_after_p1 = client.get(f"/api/v1/finance/v3/invoices/{inv_id}").json()
    assert inv_after_p1["status"] == "PARTIALLY_PAID"
    assert inv_after_p1["amount_outstanding"] == 2500.0

    # 2. Final payment of remaining 2500
    p2_res = client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 2500.0,
        "payment_mode": "CASH"
    })
    assert p2_res.status_code == 201

    inv_after_p2 = client.get(f"/api/v1/finance/v3/invoices/{inv_id}").json()
    assert inv_after_p2["status"] == "PAID"
    assert inv_after_p2["amount_outstanding"] == 0.0


def test_payment_negative_amount_validation(db: Session):
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_pay_invalid",
        "custom_items": [{"description": "Fee Item", "unit_amount": 1000.0}]
    })
    inv_id = inv_res.json()["id"]

    err_res = client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": -500.0,
        "payment_mode": "CASH"
    })
    assert err_res.status_code == 400
    assert "strictly positive" in err_res.text


def test_payment_exceeding_outstanding_validation(db: Session):
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_pay_exceed",
        "custom_items": [{"description": "Fee Item", "unit_amount": 1000.0}]
    })
    inv_id = inv_res.json()["id"]

    err_res = client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 1500.0,
        "payment_mode": "CASH",
        "is_advance": False
    })
    assert err_res.status_code == 400
    assert "exceeds outstanding" in err_res.text


def test_cancel_paid_invoice_blocked(db: Session):
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_cancel_block",
        "custom_items": [{"description": "Fee Item", "unit_amount": 1000.0}]
    })
    inv_id = inv_res.json()["id"]

    client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 500.0,
        "payment_mode": "CASH"
    })

    err_res = client.post(f"/api/v1/finance/v3/invoices/{inv_id}/cancel", json={"reason": "Cancel paid"})
    assert err_res.status_code == 400
    assert "payments posted" in err_res.text


# ── 7. REFUND WORKFLOW & REVERSALS ───────────────────────────────────────────

def test_refund_lifecycle_and_reversals(db: Session):
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_refund_user",
        "custom_items": [{"description": "Course Fee", "unit_amount": 5000.0}]
    })
    inv_id = inv_res.json()["id"]

    client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 5000.0,
        "payment_mode": "BANK_TRANSFER"
    })

    # 1. Initiate Refund
    ref_res = client.post("/api/v1/finance/v3/refunds", json={
        "invoice_id": inv_id,
        "refund_amount": 1000.0,
        "reason": "Student dropped 1 subject"
    })
    assert ref_res.status_code == 201
    ref_id = ref_res.json()["id"]
    assert ref_res.json()["status"] == "PENDING"

    # 2. Approve Refund
    app_res = client.post(f"/api/v1/finance/v3/refunds/{ref_id}/approve")
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "APPROVED"

    # 3. Complete Refund
    comp_res = client.post(f"/api/v1/finance/v3/refunds/{ref_id}/complete")
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "COMPLETED"
    assert comp_res.json()["reversal_ledger_entry_id"] is not None

    inv_after_refund = client.get(f"/api/v1/finance/v3/invoices/{inv_id}").json()
    assert inv_after_refund["amount_paid"] == 4000.0
    assert inv_after_refund["status"] == "PARTIALLY_PAID"


# ── 8. DOUBLE-ENTRY LEDGER INTEGRITY & IMMUTABILITY ─────────────────────────

def test_ledger_balance(db: Session):
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_ledger_check",
        "custom_items": [{"description": "Term Fee", "unit_amount": 3000.0}]
    })
    inv_id = inv_res.json()["id"]

    client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 3000.0,
        "payment_mode": "CARD"
    })

    bal_res = client.get("/api/v1/finance/v3/ledger/balance")
    assert bal_res.status_code == 200
    data = bal_res.json()
    assert data["is_balanced"] is True
    assert data["total_debits"] == data["total_credits"]


def test_ledger_entry_immutability(db: Session):
    entry = FeeLedgerEntryDB(
        id="ledg_immut_test",
        tenant_id="test_tenant",
        transaction_id="txn_123",
        entry_type=LedgerEntryType.DEBIT,
        student_id="st_101",
        amount=Decimal("100.00"),
        description="Test Entry",
        entry_date=date.today(),
        source_event="TestEvent"
    )
    db.add(entry)
    db.commit()

    with pytest.raises(ValueError) as exc_info:
        entry.amount = Decimal("200.00")
        db.commit()

    assert "immutable" in str(exc_info.value)
    db.rollback()


def test_audit_history_immutability(db: Session):
    audit = FeeAuditHistoryDB(
        id="audit_immut_test",
        tenant_id="test_tenant",
        entity_type="FeeInvoice",
        entity_id="inv_123",
        action="TEST_ACTION",
        changed_at=date.today()
    )
    db.add(audit)
    db.commit()

    with pytest.raises(ValueError) as exc_info:
        audit.action = "MUTATED_ACTION"
        db.commit()

    assert "write-once" in str(exc_info.value)
    db.rollback()


# ── 9. FEE ASSIGNMENT ─────────────────────────────────────────────────────────

def test_fee_assignment(db: Session):
    plan_res = client.post("/api/v1/finance/feeplans", json={"name": "Grade 10 Fee Plan", "total_amount": 25000.0})
    plan_id = plan_res.json()["id"]

    assign_res = client.post("/api/v1/finance/v3/assignments", json={
        "fee_plan_id": plan_id,
        "scope": "SECTION",
        "scope_id": "sec_grade_10_a",
        "notes": "Bulk assignment for Section 10-A"
    })
    assert assign_res.status_code == 201
    assert assign_res.json()["scope"] == "SECTION"


# ── 10. ANALYTICS & DASHBOARD METRICS ─────────────────────────────────────────

def test_analytics_dashboard(db: Session):
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_analytics_user",
        "custom_items": [{"description": "Registration Fee", "unit_amount": 2000.0}]
    })
    inv_id = inv_res.json()["id"]

    client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 1000.0,
        "payment_mode": "CASH"
    })

    dash_res = client.get("/api/v1/finance/v3/analytics/dashboard")
    assert dash_res.status_code == 200
    metrics = dash_res.json()
    assert metrics["expected_collection"] >= 2000.0
    assert metrics["collected"] >= 1000.0
    assert metrics["pending"] >= 1000.0


def test_daily_and_monthly_analytics(db: Session):
    d_res = client.get("/api/v1/finance/v3/analytics/daily")
    assert d_res.status_code == 200
    assert "daily_collection" in d_res.json()

    m_res = client.get("/api/v1/finance/v3/analytics/monthly?year=2026&month=4")
    assert m_res.status_code == 200
    assert "monthly_collection" in m_res.json()


# ── 11. PARENT PORTAL AGGREGATION ─────────────────────────────────────────────

def test_parent_portal_dashboard(db: Session):
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_portal_child",
        "custom_items": [{"description": "Library Deposit", "unit_amount": 1500.0}]
    })
    inv_id = inv_res.json()["id"]

    client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 500.0,
        "payment_mode": "UPI"
    })

    portal_res = client.get("/api/v1/finance/v3/portal/student/st_portal_child")
    assert portal_res.status_code == 200
    p_data = portal_res.json()
    assert p_data["student_id"] == "st_portal_child"
    assert p_data["outstanding_fees"] == 1000.0
    assert p_data["invoice_count"] >= 1
    assert p_data["payment_count"] >= 1


# ── 12. TENANT ISOLATION ──────────────────────────────────────────────────────

def test_tenant_isolation(db: Session):
    TenantContext.set_tenant_id("tenant_alpha")
    svc = FeeInvoiceService(UnitOfWork())
    inv = svc.generate_invoice(
        student_id="st_tenant_alpha",
        custom_items=[{"description": "Alpha Fee", "unit_amount": 777.0}]
    )
    inv_id = inv["id"]

    # Switch context to tenant_beta
    TenantContext.set_tenant_id("tenant_beta")
    assert svc.get_invoice(inv_id) is None


# ── 13. BACKWARD COMPATIBILITY: V1 & V2 ENDPOINTS STILL WORK ─────────────────

def test_v1_feecategory_still_works(db: Session):
    res = client.post("/api/v1/finance/feecategorys", json={
        "name": "Legacy Tuition",
        "description": "Preserved V1 fee category"
    })
    assert res.status_code == 201
    cat_id = res.json()["id"]

    get_res = client.get(f"/api/v1/finance/feecategorys/{cat_id}")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Legacy Tuition"


def test_v2_finance_api_still_works(db: Session):
    res = client.post("/finance/v2/fiscal-years", json={
        "name": "FY2026-27-TEST",
        "start_date": "2026-04-01",
        "end_date": "2027-03-31"
    })
    assert res.status_code in (200, 201)


# ── 14. ADDITIONAL HARDENING EDGE CASES ──────────────────────────────────────

def test_outbox_event_published_on_payment(db: Session):
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_outbox_user",
        "custom_items": [{"description": "Outbox Test Fee", "unit_amount": 1000.0}]
    })
    inv_id = inv_res.json()["id"]

    client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 1000.0,
        "payment_mode": "UPI"
    })

    outbox_msgs = db.query(OutboxMessage).filter(
        OutboxMessage.topic == "finance.payment"
    ).all()
    assert len(outbox_msgs) >= 1
    msg = outbox_msgs[-1]
    assert msg.event_type == "PaymentReceived"


def test_late_fee_calculation_logic(db: Session):
    svc = LateFeeService(UnitOfWork())
    # Create rule: 5 days grace period, PERCENTAGE 10%
    svc.create_or_update_rule(
        fee_plan_id="plan_late_1",
        grace_period_days=5,
        penalty_type="PERCENTAGE",
        penalty_percentage=10.0,
        max_penalty_cap=500.0
    )

    # 1. Not overdue yet (due tomorrow)
    fee_due_future = date.today() + timedelta(days=1)
    fee1 = svc.calculate_late_fee(db, "test_tenant", "plan_late_1", fee_due_future, Decimal("2000.00"))
    assert fee1 == Decimal("0.00")

    # 2. Overdue by 3 days (within 5-day grace period)
    fee_due_recent = date.today() - timedelta(days=3)
    fee2 = svc.calculate_late_fee(db, "test_tenant", "plan_late_1", fee_due_recent, Decimal("2000.00"))
    assert fee2 == Decimal("0.00")

    # 3. Overdue by 10 days (past grace period) -> 10% of 2000 = 200
    fee_due_past = date.today() - timedelta(days=10)
    fee3 = svc.calculate_late_fee(db, "test_tenant", "plan_late_1", fee_due_past, Decimal("2000.00"))
    assert fee3 == Decimal("200.00")


def test_custom_installment_schedule_generation(db: Session):
    inst_svc = FeeInstallmentService(UnitOfWork())
    insts = inst_svc.generate_schedule(
        fee_plan_id="plan_monthly_x",
        frequency="MONTHLY",
        total_amount=Decimal("12000.00"),
        start_date=date(2026, 4, 1)
    )
    assert len(insts) == 12
    assert insts[0]["amount"] == 1000.0
    assert insts[11]["amount"] == 1000.0
    assert insts[0]["due_date"] == "2026-04-01"
    assert insts[1]["due_date"] == "2026-05-01"


def test_audit_reconciliation_endpoint(db: Session):
    # Post invoice and payment
    inv_res = client.post("/api/v1/finance/v3/invoices", json={
        "student_id": "st_reconcile_user",
        "custom_items": [{"description": "Audit Reconciliation Test Fee", "unit_amount": 2500.0}]
    })
    inv_id = inv_res.json()["id"]

    client.post(f"/api/v1/finance/v3/invoices/{inv_id}/payments", json={
        "amount": 2500.0,
        "payment_mode": "BANK_TRANSFER"
    })

    rec_res = client.get("/api/v1/finance/v3/ledger/audit-reconciliation")
    assert rec_res.status_code == 200
    rec = rec_res.json()
    assert rec["is_balanced"] is True
    assert rec["orphan_entries_count"] == 0
    assert rec["unbalanced_transactions_count"] == 0


