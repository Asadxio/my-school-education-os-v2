"""
Phase 3E-E: Finance Management Engine – SQLAlchemy Models
CTO-Approved Architecture:
  General Ledger | Chart of Accounts | Accounts Receivable |
  Accounts Payable | Fee Management (extended) | Payroll |
  Budgeting | Journal Engine | Bank & Cash |
  Financial Reporting | Tax Configuration | Audit & Period Close |
  Financial Event Inbox (cross-domain event consumer)

BACKWARD COMPATIBILITY: Existing tables (finance_student_accounts,
finance_invoices, finance_payments, finance_fee_*) are preserved.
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


# ── Local enum definitions (mirrors shared enums, avoids circular import) ─────

class AccountType(str, PyEnum):
    ASSET = "ASSET"
    LIABILITY = "LIABILITY"
    EQUITY = "EQUITY"
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"


class AccountNature(str, PyEnum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


class JournalEntryStatus(str, PyEnum):
    DRAFT = "DRAFT"
    POSTED = "POSTED"
    REVERSED = "REVERSED"
    VOID = "VOID"


class InvoiceStatus(str, PyEnum):
    DRAFT = "DRAFT"
    ISSUED = "ISSUED"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    OVERDUE = "OVERDUE"
    CANCELLED = "CANCELLED"
    WRITTEN_OFF = "WRITTEN_OFF"


class PaymentMethod(str, PyEnum):
    CASH = "CASH"
    BANK_TRANSFER = "BANK_TRANSFER"
    CHEQUE = "CHEQUE"
    UPI = "UPI"
    CARD = "CARD"
    DD = "DD"
    ONLINE = "ONLINE"


class PaymentStatus(str, PyEnum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class BudgetStatus(str, PyEnum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"


class FiscalPeriodStatus(str, PyEnum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    LOCKED = "LOCKED"


class BankTransactionType(str, PyEnum):
    CREDIT = "CREDIT"
    DEBIT = "DEBIT"


class ReconciliationStatus(str, PyEnum):
    UNRECONCILED = "UNRECONCILED"
    RECONCILED = "RECONCILED"
    DISPUTED = "DISPUTED"


class TaxType(str, PyEnum):
    GST = "GST"
    INCOME_TAX = "INCOME_TAX"
    TDS = "TDS"
    CUSTOM = "CUSTOM"


class PayrollStatus(str, PyEnum):
    DRAFT = "DRAFT"
    PROCESSED = "PROCESSED"
    APPROVED = "APPROVED"
    DISBURSED = "DISBURSED"


class FinancialEventType(str, PyEnum):
    FEE_INVOICED = "FEE_INVOICED"
    PAYMENT_RECEIVED = "PAYMENT_RECEIVED"
    INVENTORY_PURCHASED = "INVENTORY_PURCHASED"
    ASSET_DISPOSED = "ASSET_DISPOSED"
    PAYROLL_DISBURSED = "PAYROLL_DISBURSED"
    FINE_COLLECTED = "FINE_COLLECTED"
    REFUND_ISSUED = "REFUND_ISSUED"
    BUDGET_ALLOCATED = "BUDGET_ALLOCATED"


# ── PRESERVED LEGACY MODELS ───────────────────────────────────────────────────
# These tables already exist in the database. DO NOT modify table definitions.

class StudentAccountModel(Base):
    __tablename__ = "finance_student_accounts"
    id = Column(String, primary_key=True)
    student_id = Column(String, nullable=False)
    balance = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, nullable=False)


class InvoiceModel(Base):
    __tablename__ = "finance_invoices"
    id = Column(String, primary_key=True)
    student_id = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    reason = Column(String, nullable=False)
    generated_at = Column(DateTime, nullable=False)


class PaymentModel(Base):
    __tablename__ = "finance_payments"
    id = Column(String, primary_key=True)
    invoice_id = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    received_at = Column(DateTime, nullable=False)


class FeeCategoryDB(Base):
    __tablename__ = "finance_fee_categories"
    id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)


class FeePlanDB(Base):
    __tablename__ = "finance_fee_plans"
    id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    total_amount = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)


class FeePlanItemDB(Base):
    __tablename__ = "finance_fee_plan_items"
    id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False)
    fee_plan_id = Column(String, nullable=False)
    fee_category_id = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    due_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)


class StudentFeePlanDB(Base):
    __tablename__ = "finance_student_fee_plans"
    id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False)
    student_id = Column(String, nullable=False)
    fee_plan_id = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)


# ── NEW MODELS ────────────────────────────────────────────────────────────────

# ── Fiscal Year & Period ──────────────────────────────────────────────────────

class FiscalYearModel(Base):
    """Fiscal year definition. All accounting entries belong to a period."""
    __tablename__ = "finance_fiscal_years"

    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String(40), unique=True, nullable=False)   # e.g., "FY2024-25"
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    is_active = Column(Boolean, default=True)
    is_closed = Column(Boolean, default=False)
    closed_at = Column(DateTime, nullable=True)
    closed_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    periods = relationship("FiscalPeriodModel", back_populates="fiscal_year")


class FiscalPeriodModel(Base):
    """Monthly accounting period within a fiscal year."""
    __tablename__ = "finance_fiscal_periods"

    id = Column(String, primary_key=True, default=_uuid)
    fiscal_year_id = Column(String, ForeignKey("finance_fiscal_years.id"), nullable=False, index=True)
    name = Column(String(20), nullable=False)   # e.g., "Apr 2024"
    period_number = Column(Integer, nullable=False)   # 1-12
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(SAEnum(FiscalPeriodStatus), default=FiscalPeriodStatus.OPEN)
    closed_at = Column(DateTime, nullable=True)
    closed_by = Column(String, nullable=True)

    fiscal_year = relationship("FiscalYearModel", back_populates="periods")


# ── Chart of Accounts ─────────────────────────────────────────────────────────

class ChartOfAccountModel(Base):
    """
    General Ledger Chart of Accounts.
    Supports tree hierarchy via parent_id (null = root account).
    """
    __tablename__ = "finance_chart_of_accounts"

    id = Column(String, primary_key=True, default=_uuid)
    account_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    account_type = Column(SAEnum(AccountType), nullable=False)
    account_nature = Column(SAEnum(AccountNature), nullable=False)
    parent_id = Column(String, ForeignKey("finance_chart_of_accounts.id"), nullable=True, index=True)
    is_control_account = Column(Boolean, default=False)  # Cannot post directly
    is_bank_account = Column(Boolean, default=False)
    is_tax_account = Column(Boolean, default=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    opening_balance = Column(Numeric(14, 2), default=0)
    current_balance = Column(Numeric(14, 2), default=0)   # Updated on journal post
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    children = relationship(
        "ChartOfAccountModel",
        foreign_keys="[ChartOfAccountModel.parent_id]",
        lazy="select",
    )
    journal_lines = relationship("JournalLineModel", back_populates="account")


# ── Journal Engine ────────────────────────────────────────────────────────────

class JournalEntryModel(Base):
    """
    Double-entry accounting journal.
    Every financial event (fee, payment, payroll, inventory, etc.)
    produces a JournalEntry with balanced debit/credit lines.
    Immutable once POSTED.
    """
    __tablename__ = "finance_journal_entries"

    id = Column(String, primary_key=True, default=_uuid)
    entry_number = Column(String(40), unique=True, nullable=False)
    fiscal_period_id = Column(String, ForeignKey("finance_fiscal_periods.id"), nullable=True, index=True)
    entry_date = Column(Date, nullable=False)
    description = Column(String(300), nullable=False)
    status = Column(SAEnum(JournalEntryStatus), default=JournalEntryStatus.DRAFT)
    source_module = Column(String(40), nullable=True)   # FEES / INVENTORY / PAYROLL / MANUAL
    source_reference = Column(String(80), nullable=True)  # PO ID / Invoice ID etc.
    source_event_type = Column(String(60), nullable=True) # FinancialEventType
    total_debit = Column(Numeric(14, 2), default=0)
    total_credit = Column(Numeric(14, 2), default=0)
    is_reversing = Column(Boolean, default=False)
    reversed_by = Column(String, nullable=True)        # Journal entry ID of reversal
    posted_by = Column(String, nullable=True)
    posted_at = Column(DateTime, nullable=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    lines = relationship("JournalLineModel", back_populates="journal_entry")


class JournalLineModel(Base):
    """Individual debit/credit line in a journal entry."""
    __tablename__ = "finance_journal_lines"

    id = Column(String, primary_key=True, default=_uuid)
    journal_entry_id = Column(String, ForeignKey("finance_journal_entries.id"), nullable=False, index=True)
    account_id = Column(String, ForeignKey("finance_chart_of_accounts.id"), nullable=False, index=True)
    description = Column(String(200), nullable=True)
    debit_amount = Column(Numeric(14, 2), default=0)
    credit_amount = Column(Numeric(14, 2), default=0)
    reference = Column(String(80), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    journal_entry = relationship("JournalEntryModel", back_populates="lines")
    account = relationship("ChartOfAccountModel", back_populates="journal_lines")


# ── Accounts Receivable ───────────────────────────────────────────────────────

class ARInvoiceModel(Base):
    """
    Accounts Receivable invoice (extended fee invoice for enterprise use).
    Supports multi-line invoices, discounts, tax, and partial payments.
    Linked to JournalEntry on posting.
    """
    __tablename__ = "finance_ar_invoices"

    id = Column(String, primary_key=True, default=_uuid)
    invoice_number = Column(String(40), unique=True, nullable=False)
    debtor_id = Column(String, nullable=False)            # student_id / parent_id
    debtor_type = Column(String(20), nullable=False)      # STUDENT / PARENT / OTHER
    fiscal_period_id = Column(String, ForeignKey("finance_fiscal_periods.id"), nullable=True, index=True)
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(SAEnum(InvoiceStatus), default=InvoiceStatus.DRAFT)
    subtotal = Column(Numeric(12, 2), default=0)
    discount_amount = Column(Numeric(12, 2), default=0)
    tax_amount = Column(Numeric(12, 2), default=0)
    total_amount = Column(Numeric(12, 2), default=0)
    amount_paid = Column(Numeric(12, 2), default=0)
    amount_outstanding = Column(Numeric(12, 2), default=0)
    notes = Column(Text, nullable=True)
    journal_entry_id = Column(String, ForeignKey("finance_journal_entries.id"), nullable=True, index=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    line_items = relationship("ARInvoiceLineModel", back_populates="invoice")
    payments = relationship("ARPaymentModel", back_populates="invoice")


class ARInvoiceLineModel(Base):
    """Line item in an AR invoice (fee head, tax, discount per line)."""
    __tablename__ = "finance_ar_invoice_lines"

    id = Column(String, primary_key=True, default=_uuid)
    invoice_id = Column(String, ForeignKey("finance_ar_invoices.id"), nullable=False, index=True)
    fee_category_id = Column(String, nullable=True)    # Link to legacy FeeCategoryDB
    description = Column(String(200), nullable=False)
    quantity = Column(Numeric(8, 2), default=1)
    unit_amount = Column(Numeric(12, 2), nullable=False)
    discount_amount = Column(Numeric(12, 2), default=0)
    tax_amount = Column(Numeric(12, 2), default=0)
    line_total = Column(Numeric(12, 2), default=0)
    account_id = Column(String, ForeignKey("finance_chart_of_accounts.id"), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    invoice = relationship("ARInvoiceModel", back_populates="line_items")


class ARPaymentModel(Base):
    """
    Payment receipt against an AR invoice.
    Immutable. Linked to journal entry on posting.
    """
    __tablename__ = "finance_ar_payments"

    id = Column(String, primary_key=True, default=_uuid)
    payment_number = Column(String(40), unique=True, nullable=False)
    invoice_id = Column(String, ForeignKey("finance_ar_invoices.id"), nullable=False, index=True)
    payment_date = Column(Date, nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    payment_method = Column(SAEnum(PaymentMethod), nullable=False)
    status = Column(SAEnum(PaymentStatus), default=PaymentStatus.COMPLETED)
    transaction_reference = Column(String(80), nullable=True)  # UTR / cheque no.
    bank_account_id = Column(String, ForeignKey("finance_bank_accounts.id"), nullable=True, index=True)
    received_by = Column(String, nullable=True)
    journal_entry_id = Column(String, ForeignKey("finance_journal_entries.id"), nullable=True, index=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    invoice = relationship("ARInvoiceModel", back_populates="payments")


# ── Accounts Payable ──────────────────────────────────────────────────────────

class APBillModel(Base):
    """
    Accounts Payable bill against a vendor.
    Linked to Inventory PO via source_reference.
    """
    __tablename__ = "finance_ap_bills"

    id = Column(String, primary_key=True, default=_uuid)
    bill_number = Column(String(40), unique=True, nullable=False)
    vendor_id = Column(String, nullable=False)             # Inventory VendorModel ID
    vendor_name = Column(String(200), nullable=True)
    fiscal_period_id = Column(String, ForeignKey("finance_fiscal_periods.id"), nullable=True, index=True)
    bill_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(SAEnum(InvoiceStatus), default=InvoiceStatus.DRAFT)
    subtotal = Column(Numeric(12, 2), default=0)
    tax_amount = Column(Numeric(12, 2), default=0)
    total_amount = Column(Numeric(12, 2), default=0)
    amount_paid = Column(Numeric(12, 2), default=0)
    amount_outstanding = Column(Numeric(12, 2), default=0)
    source_reference = Column(String(80), nullable=True)    # PO number / GRN number
    source_module = Column(String(30), nullable=True)       # INVENTORY / MANUAL
    journal_entry_id = Column(String, ForeignKey("finance_journal_entries.id"), nullable=True, index=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    payments = relationship("APPaymentModel", back_populates="bill")


class APPaymentModel(Base):
    """Outbound payment against a vendor bill."""
    __tablename__ = "finance_ap_payments"

    id = Column(String, primary_key=True, default=_uuid)
    payment_number = Column(String(40), unique=True, nullable=False)
    bill_id = Column(String, ForeignKey("finance_ap_bills.id"), nullable=False, index=True)
    payment_date = Column(Date, nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    payment_method = Column(SAEnum(PaymentMethod), nullable=False)
    transaction_reference = Column(String(80), nullable=True)
    bank_account_id = Column(String, ForeignKey("finance_bank_accounts.id"), nullable=True, index=True)
    paid_by = Column(String, nullable=True)
    journal_entry_id = Column(String, ForeignKey("finance_journal_entries.id"), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    bill = relationship("APBillModel", back_populates="payments")


# ── Bank & Cash ───────────────────────────────────────────────────────────────

class BankAccountModel(Base):
    """School bank account / cash ledger."""
    __tablename__ = "finance_bank_accounts"

    id = Column(String, primary_key=True, default=_uuid)
    account_name = Column(String(120), nullable=False)
    account_number = Column(String(40), nullable=True)
    bank_name = Column(String(100), nullable=True)
    ifsc_code = Column(String(20), nullable=True)
    account_type = Column(String(20), default="SAVINGS")   # SAVINGS / CURRENT / CASH
    currency = Column(String(5), default="INR")
    opening_balance = Column(Numeric(14, 2), default=0)
    current_balance = Column(Numeric(14, 2), default=0)
    gl_account_id = Column(String, ForeignKey("finance_chart_of_accounts.id"), nullable=True, index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    transactions = relationship("BankTransactionModel", back_populates="bank_account")


class BankTransactionModel(Base):
    """Individual bank credit/debit transaction. Supports bank reconciliation."""
    __tablename__ = "finance_bank_transactions"

    id = Column(String, primary_key=True, default=_uuid)
    bank_account_id = Column(String, ForeignKey("finance_bank_accounts.id"), nullable=False, index=True)
    transaction_date = Column(Date, nullable=False)
    value_date = Column(Date, nullable=True)
    transaction_type = Column(SAEnum(BankTransactionType), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    description = Column(String(300), nullable=True)
    reference = Column(String(80), nullable=True)          # UTR / cheque no.
    reconciliation_status = Column(SAEnum(ReconciliationStatus),
                                   default=ReconciliationStatus.UNRECONCILED)
    reconciled_journal_id = Column(String, ForeignKey("finance_journal_entries.id"), nullable=True, index=True)
    reconciled_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    bank_account = relationship("BankAccountModel", back_populates="transactions")


# ── Budget ────────────────────────────────────────────────────────────────────

class BudgetModel(Base):
    """
    Annual/period budget allocation per department/cost centre.
    Tracks allocated vs. actual spend (actuals pulled from journal entries).
    """
    __tablename__ = "finance_budgets"

    id = Column(String, primary_key=True, default=_uuid)
    budget_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    fiscal_year_id = Column(String, ForeignKey("finance_fiscal_years.id"), nullable=False, index=True)
    department = Column(String(80), nullable=True)
    total_allocated = Column(Numeric(14, 2), default=0)
    total_spent = Column(Numeric(14, 2), default=0)
    total_committed = Column(Numeric(14, 2), default=0)  # Open POs
    balance = Column(Numeric(14, 2), default=0)
    status = Column(SAEnum(BudgetStatus), default=BudgetStatus.DRAFT)
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    line_items = relationship("BudgetLineModel", back_populates="budget")


class BudgetLineModel(Base):
    """Per-account budget allocation within a budget."""
    __tablename__ = "finance_budget_lines"

    id = Column(String, primary_key=True, default=_uuid)
    budget_id = Column(String, ForeignKey("finance_budgets.id"), nullable=False, index=True)
    account_id = Column(String, ForeignKey("finance_chart_of_accounts.id"), nullable=True, index=True)
    description = Column(String(200), nullable=False)
    amount_allocated = Column(Numeric(12, 2), default=0)
    amount_spent = Column(Numeric(12, 2), default=0)
    amount_committed = Column(Numeric(12, 2), default=0)
    balance = Column(Numeric(12, 2), default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    budget = relationship("BudgetModel", back_populates="line_items")


# ── Tax Configuration ─────────────────────────────────────────────────────────

class TaxConfigModel(Base):
    """School tax configuration (GST, TDS, etc.)."""
    __tablename__ = "finance_tax_configs"

    id = Column(String, primary_key=True, default=_uuid)
    tax_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(80), nullable=False)
    tax_type = Column(SAEnum(TaxType), nullable=False)
    rate = Column(Float, nullable=False)              # percentage
    is_compound = Column(Boolean, default=False)
    applies_to = Column(String(60), nullable=True)    # FEES / INVENTORY / ALL
    gl_account_id = Column(String, ForeignKey("finance_chart_of_accounts.id"), nullable=True, index=True)
    is_active = Column(Boolean, default=True)
    effective_from = Column(Date, nullable=True)
    effective_to = Column(Date, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ── Payroll ───────────────────────────────────────────────────────────────────

class PayrollRunModel(Base):
    """
    Payroll processing run for a fiscal period.
    Lifecycle: DRAFT → PROCESSED → APPROVED → DISBURSED.
    On DISBURSED, generates JournalEntry (Dr Salary Expense / Cr Bank).
    """
    __tablename__ = "finance_payroll_runs"

    id = Column(String, primary_key=True, default=_uuid)
    run_number = Column(String(30), unique=True, nullable=False)
    fiscal_period_id = Column(String, ForeignKey("finance_fiscal_periods.id"), nullable=True, index=True)
    pay_period_start = Column(Date, nullable=False)
    pay_period_end = Column(Date, nullable=False)
    payment_date = Column(Date, nullable=True)
    status = Column(SAEnum(PayrollStatus), default=PayrollStatus.DRAFT)
    total_gross = Column(Numeric(14, 2), default=0)
    total_deductions = Column(Numeric(14, 2), default=0)
    total_net = Column(Numeric(14, 2), default=0)
    total_employer_pf = Column(Numeric(12, 2), default=0)
    processed_by = Column(String, nullable=True)
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    journal_entry_id = Column(String, ForeignKey("finance_journal_entries.id"), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    payslips = relationship("PayslipModel", back_populates="payroll_run")


class PayslipModel(Base):
    """Individual staff payslip within a payroll run."""
    __tablename__ = "finance_payslips"

    id = Column(String, primary_key=True, default=_uuid)
    payroll_run_id = Column(String, ForeignKey("finance_payroll_runs.id"), nullable=False, index=True)
    staff_id = Column(String, nullable=False)
    staff_name = Column(String(120), nullable=True)
    basic_salary = Column(Numeric(12, 2), default=0)
    hra = Column(Numeric(12, 2), default=0)
    da = Column(Numeric(12, 2), default=0)
    special_allowance = Column(Numeric(12, 2), default=0)
    gross_salary = Column(Numeric(12, 2), default=0)
    pf_employee = Column(Numeric(12, 2), default=0)
    pf_employer = Column(Numeric(12, 2), default=0)
    esi_employee = Column(Numeric(12, 2), default=0)
    tds = Column(Numeric(12, 2), default=0)
    other_deductions = Column(Numeric(12, 2), default=0)
    total_deductions = Column(Numeric(12, 2), default=0)
    net_salary = Column(Numeric(12, 2), default=0)
    payment_method = Column(SAEnum(PaymentMethod), nullable=True)
    bank_reference = Column(String(80), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    payroll_run = relationship("PayrollRunModel", back_populates="payslips")


# ── Financial Event Inbox ─────────────────────────────────────────────────────

class FinancialEventModel(Base):
    """
    Cross-domain financial event consumer.
    CTO directive: Inventory, Library, Hostel, Transport publish domain events;
    Finance validates and posts journal entries. This table is the event inbox.
    """
    __tablename__ = "finance_financial_events"

    id = Column(String, primary_key=True, default=_uuid)
    event_type = Column(SAEnum(FinancialEventType), nullable=False)
    source_module = Column(String(40), nullable=False)   # INVENTORY / LIBRARY / HOSTEL / etc.
    source_reference = Column(String(80), nullable=True) # PO_ID / LOAN_ID / etc.
    amount = Column(Numeric(14, 2), nullable=True)
    payload = Column(Text, nullable=True)                # JSON payload
    is_processed = Column(Boolean, default=False)
    journal_entry_id = Column(String, ForeignKey("finance_journal_entries.id"), nullable=True, index=True)
    processed_at = Column(DateTime, nullable=True)
    processing_error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
