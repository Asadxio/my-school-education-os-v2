"""
Phase 3E-E: Finance Management Engine
Unit & Integration Tests (32 tests)
"""

import pytest
from datetime import date
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from fastapi import FastAPI

from src.shared.events.outbox import Base

import src.domain.finance.infrastructure.models
import src.shared.events.audit

from src.domain.finance.application.finance_service import FinanceService
from src.domain.finance.presentation.finance_api import router, get_db
from src.domain.finance.infrastructure.models import (
    JournalEntryStatus, InvoiceStatus, BudgetStatus,
    PayrollStatus, FiscalPeriodStatus,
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
    return FinanceService(db)


@pytest.fixture
def client(db):
    app = FastAPI()
    app.include_router(router)
    def override_db():
        yield db
    app.dependency_overrides[get_db] = override_db

    # Override auth to return mock claims for test client
    from src.shared.auth.dependencies import require_auth
    from src.shared.auth.tenant import TenantContext, UserContext
    async def mock_auth():
        TenantContext.set_tenant_id("test_tenant")
        UserContext.set_user_id("test_admin_user")
        return {
            "sub": "test_admin_user",
            "tenant_id": "test_tenant",
            "realm_access": {
                "roles": ["Super Admin", "admin", "registrar", "Principal", "finance_admin", "accountant"]
            }
        }
    app.dependency_overrides[require_auth] = mock_auth
    return TestClient(app)


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_fiscal_year(svc):
    return svc.create_fiscal_year({
        "name": "FY2024-25",
        "start_date": date(2024, 4, 1),
        "end_date": date(2025, 3, 31),
    })


def make_fiscal_period(svc, fy_id):
    return svc.create_fiscal_period({
        "fiscal_year_id": fy_id,
        "name": "Apr 2024",
        "period_number": 1,
        "start_date": date(2024, 4, 1),
        "end_date": date(2024, 4, 30),
    })


def make_accounts(svc):
    """Create a minimal COA: Income + Expense + Asset(bank) + Liability"""
    income = svc.create_account({
        "account_code": "4001",
        "name": "Fee Income",
        "account_type": "INCOME",
        "account_nature": "CREDIT",
    })
    expense = svc.create_account({
        "account_code": "5001",
        "name": "Salary Expense",
        "account_type": "EXPENSE",
        "account_nature": "DEBIT",
    })
    bank = svc.create_account({
        "account_code": "1001",
        "name": "Bank Account",
        "account_type": "ASSET",
        "account_nature": "DEBIT",
        "is_bank_account": True,
    })
    ar = svc.create_account({
        "account_code": "1101",
        "name": "Accounts Receivable",
        "account_type": "ASSET",
        "account_nature": "DEBIT",
    })
    return income, expense, bank, ar


# ── Fiscal Engine Tests ───────────────────────────────────────────────────────

def test_create_fiscal_year(svc):
    fy = make_fiscal_year(svc)
    assert fy.id is not None
    assert fy.name == "FY2024-25"
    assert not fy.is_closed


def test_close_fiscal_year(svc):
    fy = make_fiscal_year(svc)
    closed = svc.close_fiscal_year(fy.id, "ADMIN")
    assert closed.is_closed
    assert closed.closed_by == "ADMIN"


def test_cannot_close_already_closed_fiscal_year(svc):
    fy = make_fiscal_year(svc)
    svc.close_fiscal_year(fy.id, "ADMIN")
    with pytest.raises(ValueError, match="already closed"):
        svc.close_fiscal_year(fy.id, "ADMIN")


def test_create_and_close_fiscal_period(svc):
    fy = make_fiscal_year(svc)
    period = make_fiscal_period(svc, fy.id)
    assert period.status == FiscalPeriodStatus.OPEN
    closed = svc.close_fiscal_period(period.id, "CFO")
    assert closed.status == FiscalPeriodStatus.CLOSED


# ── Chart of Accounts Tests ───────────────────────────────────────────────────

def test_create_coa_account(svc):
    income, *_ = make_accounts(svc)
    assert income.account_code == "4001"
    assert income.account_type.value == "INCOME"


def test_list_accounts_by_type(svc):
    make_accounts(svc)
    income_accts = svc.list_accounts("INCOME")
    assert len(income_accts) >= 1
    assert all(a.account_type.value == "INCOME" for a in income_accts)


# ── Journal Engine Tests ──────────────────────────────────────────────────────

def test_create_and_post_journal_entry(svc):
    income, expense, bank, ar = make_accounts(svc)
    # Dr AR 5000 / Cr Income 5000
    entry = svc.create_journal_entry(
        entry_number="JE-001",
        entry_date=date.today(),
        description="Fee invoice raised",
        lines=[
            {"account_id": ar.id, "debit_amount": 5000, "credit_amount": 0},
            {"account_id": income.id, "debit_amount": 0, "credit_amount": 5000},
        ],
        source_module="FEES",
    )
    assert entry.status == JournalEntryStatus.DRAFT
    assert float(entry.total_debit) == 5000.0
    assert float(entry.total_credit) == 5000.0

    posted = svc.post_journal_entry(entry.id, "CFO")
    assert posted.status == JournalEntryStatus.POSTED


def test_unbalanced_journal_raises(svc):
    income, expense, bank, ar = make_accounts(svc)
    with pytest.raises(ValueError, match="not balanced"):
        svc.create_journal_entry(
            entry_number="JE-BAD",
            entry_date=date.today(),
            description="Bad entry",
            lines=[
                {"account_id": ar.id, "debit_amount": 5000, "credit_amount": 0},
                {"account_id": income.id, "debit_amount": 0, "credit_amount": 3000},
            ],
        )


def test_journal_reversal(svc):
    income, expense, bank, ar = make_accounts(svc)
    entry = svc.create_journal_entry(
        entry_number="JE-002",
        entry_date=date.today(),
        description="Entry to reverse",
        lines=[
            {"account_id": ar.id, "debit_amount": 1000, "credit_amount": 0},
            {"account_id": income.id, "debit_amount": 0, "credit_amount": 1000},
        ],
    )
    svc.post_journal_entry(entry.id, "CFO")
    reversal = svc.reverse_journal_entry(entry.id, date.today(), "CFO")
    assert reversal.status == JournalEntryStatus.POSTED
    assert "REV-JE-002" in reversal.entry_number


def test_cannot_post_already_posted_journal(svc):
    income, expense, bank, ar = make_accounts(svc)
    entry = svc.create_journal_entry(
        entry_number="JE-003",
        entry_date=date.today(),
        description="Already posted",
        lines=[
            {"account_id": ar.id, "debit_amount": 500, "credit_amount": 0},
            {"account_id": income.id, "debit_amount": 0, "credit_amount": 500},
        ],
    )
    svc.post_journal_entry(entry.id, "CFO")
    with pytest.raises(ValueError):
        svc.post_journal_entry(entry.id, "CFO")


# ── AR Engine Tests ───────────────────────────────────────────────────────────

def test_ar_invoice_full_lifecycle(svc):
    invoice = svc.create_ar_invoice(
        data={
            "invoice_number": "INV-2024-001",
            "debtor_id": "STUDENT001",
            "debtor_type": "STUDENT",
            "invoice_date": date.today(),
            "due_date": date.today(),
        },
        line_items=[
            {"description": "Tuition Fee", "unit_amount": 10000.0, "quantity": 1},
            {"description": "Library Fee", "unit_amount": 500.0, "quantity": 1},
        ],
    )
    assert invoice.status == InvoiceStatus.DRAFT
    assert float(invoice.total_amount) == 10500.0

    issued = svc.issue_ar_invoice(invoice.id)
    assert issued.status == InvoiceStatus.ISSUED

    payment = svc.record_ar_payment(invoice.id, {
        "payment_number": "PAY-001",
        "amount": 10500.0,
        "payment_date": date.today(),
        "payment_method": "UPI",
    })
    assert float(payment.amount) == 10500.0
    updated = svc._get_ar_invoice(invoice.id)
    assert updated.status == InvoiceStatus.PAID


def test_ar_partial_payment(svc):
    invoice = svc.create_ar_invoice(
        data={"invoice_number": "INV-PARTIAL", "debtor_id": "S002",
              "debtor_type": "STUDENT", "invoice_date": date.today(), "due_date": date.today()},
        line_items=[{"description": "Hostel Fee", "unit_amount": 5000.0}],
    )
    svc.issue_ar_invoice(invoice.id)
    svc.record_ar_payment(invoice.id, {
        "payment_number": "PAY-P1", "amount": 2000.0,
        "payment_date": date.today(), "payment_method": "CASH",
    })
    inv = svc._get_ar_invoice(invoice.id)
    assert inv.status == InvoiceStatus.PARTIALLY_PAID
    assert float(inv.amount_outstanding) == 3000.0


def test_ar_overpayment_raises(svc):
    invoice = svc.create_ar_invoice(
        data={"invoice_number": "INV-OVR", "debtor_id": "S003",
              "debtor_type": "STUDENT", "invoice_date": date.today(), "due_date": date.today()},
        line_items=[{"description": "Fee", "unit_amount": 1000.0}],
    )
    svc.issue_ar_invoice(invoice.id)
    with pytest.raises(ValueError, match="exceeds outstanding"):
        svc.record_ar_payment(invoice.id, {
            "payment_number": "PAY-OVR", "amount": 9999.0,
            "payment_date": date.today(), "payment_method": "CASH",
        })


def test_ar_aging(svc):
    aging = svc.get_ar_aging()
    assert "current" in aging
    assert "90_plus" in aging


# ── AP Engine Tests ───────────────────────────────────────────────────────────

def test_ap_bill_and_payment(svc):
    bill = svc.create_ap_bill({
        "bill_number": "BILL-001",
        "vendor_id": "VENDOR001",
        "vendor_name": "ABC Supplies",
        "bill_date": date.today(),
        "due_date": date.today(),
        "subtotal": 20000.0,
        "tax_amount": 3600.0,
        "total_amount": 23600.0,
        "source_module": "INVENTORY",
    })
    assert float(bill.total_amount) == 23600.0

    payment = svc.pay_ap_bill(bill.id, {
        "payment_number": "APAY-001",
        "amount": 23600.0,
        "payment_date": date.today(),
        "payment_method": "BANK_TRANSFER",
    })
    updated = svc.db.query(svc.db.query(type(bill)).first().__class__).first()
    assert payment.id is not None


# ── Bank Engine Tests ─────────────────────────────────────────────────────────

def test_bank_account_and_transaction(svc):
    bank = svc.create_bank_account({
        "account_name": "Main Operating Account",
        "account_number": "1234567890",
        "bank_name": "SBI",
        "opening_balance": 500000.0,
    })
    assert float(bank.current_balance) == 500000.0

    txn = svc.record_bank_transaction(bank.id, {
        "transaction_date": date.today(),
        "transaction_type": "CREDIT",
        "amount": 10000.0,
        "description": "Fee collection",
    })
    updated_bank = svc.db.query(type(bank)).filter_by(id=bank.id).first()
    assert float(updated_bank.current_balance) == 510000.0


def test_bank_reconciliation(svc):
    income, expense, bank_acct, ar = make_accounts(svc)
    bank = svc.create_bank_account({
        "account_name": "Reconcile Test Bank", "opening_balance": 100000.0
    })
    txn = svc.record_bank_transaction(bank.id, {
        "transaction_date": date.today(),
        "transaction_type": "CREDIT",
        "amount": 5000.0,
    })
    entry = svc.create_journal_entry(
        "JE-RECON", date.today(), "Reconcile",
        lines=[
            {"account_id": bank_acct.id, "debit_amount": 5000, "credit_amount": 0},
            {"account_id": income.id, "debit_amount": 0, "credit_amount": 5000},
        ],
    )
    svc.post_journal_entry(entry.id, "CFO")
    reconciled = svc.reconcile_bank_transaction(txn.id, entry.id)
    from src.domain.finance.infrastructure.models import ReconciliationStatus
    assert reconciled.reconciliation_status == ReconciliationStatus.RECONCILED


# ── Budget Engine Tests ────────────────────────────────────────────────────────

def test_budget_create_and_approve(svc):
    fy = make_fiscal_year(svc)
    budget = svc.create_budget(
        data={"budget_code": "BUD-2024", "name": "Annual Budget 2024",
              "fiscal_year_id": fy.id, "department": "Academic"},
        line_items=[
            {"description": "Salaries", "amount_allocated": 1000000.0},
            {"description": "Operations", "amount_allocated": 200000.0},
        ],
    )
    assert budget.status == BudgetStatus.DRAFT
    assert float(budget.total_allocated) == 1200000.0

    approved = svc.approve_budget(budget.id, "PRINCIPAL")
    assert approved.status == BudgetStatus.APPROVED


def test_budget_spend_tracking(svc):
    fy = make_fiscal_year(svc)
    budget = svc.create_budget(
        data={"budget_code": "BUD-SPEND", "name": "Test Budget",
              "fiscal_year_id": fy.id},
        line_items=[{"description": "Test", "amount_allocated": 100000.0}],
    )
    updated = svc.record_budget_spend(budget.id, "Stationery purchase", 5000.0)
    assert float(updated.total_spent) == 5000.0
    assert float(updated.balance) == 95000.0


# ── Payroll Engine Tests ──────────────────────────────────────────────────────

def test_payroll_full_lifecycle(svc):
    income, expense, bank, ar = make_accounts(svc)

    run = svc.create_payroll_run(
        data={"run_number": "PR-2024-04", "pay_period_start": date(2024, 4, 1),
              "pay_period_end": date(2024, 4, 30)},
        payslips=[
            {"staff_id": "STAFF001", "staff_name": "Rajan Kumar",
             "basic_salary": 50000, "hra": 10000, "da": 5000,
             "gross_salary": 65000, "pf_employee": 7800, "pf_employer": 7800,
             "tds": 2000, "total_deductions": 9800, "payment_method": "BANK_TRANSFER"},
        ],
    )
    assert run.status == PayrollStatus.DRAFT
    assert float(run.total_gross) == 65000.0

    processed = svc.process_payroll_run(run.id)
    assert processed.status == PayrollStatus.PROCESSED

    approved = svc.approve_payroll_run(run.id, "PRINCIPAL")
    assert approved.status == PayrollStatus.APPROVED

    disbursed = svc.disburse_payroll(
        run_id=run.id,
        salary_expense_account_id=expense.id,
        bank_account_id=bank.id,
        entry_number="JE-PAYROLL-001",
        posted_by="CFO",
    )
    assert disbursed.status == PayrollStatus.DISBURSED
    assert disbursed.journal_entry_id is not None


# ── Financial Event Engine Tests ──────────────────────────────────────────────

def test_ingest_and_process_financial_event(svc):
    event = svc.ingest_financial_event(
        event_type="INVENTORY_PURCHASED",
        source_module="INVENTORY",
        source_reference="PO-2024-001",
        amount=50000.0,
        payload={"po_number": "PO-2024-001", "vendor": "ABC Supplies"},
    )
    assert not event.is_processed
    assert event.event_type.value == "INVENTORY_PURCHASED"

    processed = svc.process_financial_event(event.id)
    assert processed.is_processed


def test_pending_events_list(svc):
    svc.ingest_financial_event("FEE_INVOICED", "FEES", "INV-001", 5000, None)
    pending = svc.list_pending_events()
    assert len(pending) >= 1
    assert all(not e.is_processed for e in pending)


# ── Reporting Engine Tests ─────────────────────────────────────────────────────

def test_trial_balance(svc):
    # Use unique account codes to avoid collision with earlier tests
    tb_income = svc.create_account({
        "account_code": "TB-4001", "name": "TB Income",
        "account_type": "INCOME", "account_nature": "CREDIT",
    })
    tb_ar = svc.create_account({
        "account_code": "TB-1101", "name": "TB Receivable",
        "account_type": "ASSET", "account_nature": "DEBIT",
    })
    svc.create_journal_entry(
        "JE-TB", date.today(), "Trial balance test",
        lines=[
            {"account_id": tb_ar.id, "debit_amount": 1000, "credit_amount": 0},
            {"account_id": tb_income.id, "debit_amount": 0, "credit_amount": 1000},
        ],
    )
    tb = svc.get_trial_balance()
    assert "rows" in tb
    assert "is_balanced" in tb


def test_income_expense_summary(svc):
    summary = svc.get_income_expense_summary()
    assert "total_income" in summary
    assert "total_expense" in summary
    assert "net_surplus_deficit" in summary


def test_ar_summary(svc):
    summary = svc.get_ar_summary()
    assert "total_invoices" in summary
    assert "total_outstanding" in summary


# ── API Integration Tests ─────────────────────────────────────────────────────

def test_api_create_fiscal_year(client):
    r = client.post("/finance/v2/fiscal-years", json={
        "name": "FY2025-26", "start_date": "2025-04-01", "end_date": "2026-03-31"
    })
    assert r.status_code == 201
    assert r.json()["name"] == "FY2025-26"


def test_api_create_and_post_journal(client):
    # First create accounts
    acct1 = client.post("/finance/v2/accounts", json={
        "account_code": "API-1001", "name": "API Bank", "account_type": "ASSET",
        "account_nature": "DEBIT",
    }).json()
    acct2 = client.post("/finance/v2/accounts", json={
        "account_code": "API-4001", "name": "API Income", "account_type": "INCOME",
        "account_nature": "CREDIT",
    }).json()

    je = client.post("/finance/v2/journals", json={
        "entry_number": "API-JE-001", "entry_date": "2024-04-01",
        "description": "API test entry",
        "lines": [
            {"account_id": acct1["id"], "debit_amount": 2000, "credit_amount": 0},
            {"account_id": acct2["id"], "debit_amount": 0, "credit_amount": 2000},
        ],
    })
    assert je.status_code == 201
    assert je.json()["status"] == "DRAFT"

    posted = client.post(f"/finance/v2/journals/{je.json()['id']}/post",
                         json={"posted_by": "CFO"})
    assert posted.json()["status"] == "POSTED"


def test_api_ingest_financial_event(client):
    r = client.post("/finance/v2/events", json={
        "event_type": "FINE_COLLECTED",
        "source_module": "LIBRARY",
        "source_reference": "LOAN-001",
        "amount": 50.0,
    })
    assert r.status_code == 201
    assert not r.json()["is_processed"]


def test_api_trial_balance(client):
    r = client.get("/finance/v2/reports/trial-balance")
    assert r.status_code == 200
    assert "is_balanced" in r.json()


def test_api_create_bank_account_and_transact(client):
    bank = client.post("/finance/v2/bank-accounts", json={
        "account_name": "API Bank Account", "opening_balance": 100000.0
    })
    assert bank.status_code == 201
    bank_id = bank.json()["id"]

    txn = client.post(f"/finance/v2/bank-accounts/{bank_id}/transactions", json={
        "transaction_date": "2024-04-01",
        "transaction_type": "CREDIT",
        "amount": 10000.0,
        "description": "Fee collection",
    })
    assert txn.status_code == 201
    assert txn.json()["transaction_type"] == "CREDIT"


def test_api_budget_workflow(client):
    fy = client.post("/finance/v2/fiscal-years", json={
        "name": "FY-API-TEST", "start_date": "2024-04-01", "end_date": "2025-03-31"
    }).json()

    budget = client.post("/finance/v2/budgets", json={
        "budget_code": "API-BUD-001", "name": "API Budget",
        "fiscal_year_id": fy["id"],
        "line_items": [{"description": "Expenses", "amount_allocated": 500000.0}],
    })
    assert budget.status_code == 201
    assert budget.json()["status"] == "DRAFT"

    approved = client.post(f"/finance/v2/budgets/{budget.json()['id']}/approve",
                           json={"approved_by": "PRINCIPAL"})
    assert approved.json()["status"] == "APPROVED"
