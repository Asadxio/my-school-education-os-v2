"""
Phase 3E-E: Finance Management Engine – REST API (38 endpoints)
Prefix: /finance  (complements existing /api/v1/finance prefix)
"""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from decimal import Decimal
from sqlalchemy.orm import Session

from src.shared.events.outbox import SessionLocal
from src.domain.finance.application.finance_service import FinanceService
from src.domain.finance.infrastructure.models import PaymentMethod as PMEnum, ARInvoiceModel
from src.domain.finance.application.reports import generate_invoice_pdf, generate_ar_summary_excel
from src.shared.auth.dependencies import require_role

router = APIRouter(prefix="/finance/v2", tags=["Finance Engine"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_svc(db: Session = Depends(get_db), claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))) -> FinanceService:
    return FinanceService(db)


# ── Pydantic Schemas ──────────────────────────────────────────────────────────

class FiscalYearCreate(BaseModel):
    name: str
    start_date: date
    end_date: date

class FiscalYearResponse(BaseModel):
    id: str; name: str; start_date: date; end_date: date
    is_active: bool; is_closed: bool
    class Config: from_attributes = True

class FiscalPeriodCreate(BaseModel):
    fiscal_year_id: str; name: str; period_number: int
    start_date: date; end_date: date

class FiscalPeriodResponse(BaseModel):
    id: str; fiscal_year_id: str; name: str
    period_number: int; start_date: date; end_date: date; status: str
    class Config: from_attributes = True

class CloseRequest(BaseModel):
    closed_by: str

class AccountCreate(BaseModel):
    account_code: str; name: str
    account_type: str   # ASSET / LIABILITY / EQUITY / INCOME / EXPENSE
    account_nature: str  # DEBIT / CREDIT
    parent_id: Optional[str] = None
    is_control_account: bool = False
    is_bank_account: bool = False
    description: Optional[str] = None
    opening_balance: float = 0.0

class AccountResponse(BaseModel):
    id: str; account_code: str; name: str
    account_type: str; account_nature: str
    current_balance: Optional[float]; is_active: bool
    class Config: from_attributes = True

class JournalLineInput(BaseModel):
    account_id: str; description: Optional[str] = None
    debit_amount: float = 0.0; credit_amount: float = 0.0

class JournalEntryCreate(BaseModel):
    entry_number: str; entry_date: date; description: str
    lines: List[JournalLineInput]
    source_module: Optional[str] = None
    source_reference: Optional[str] = None
    fiscal_period_id: Optional[str] = None
    created_by: Optional[str] = None

class PostRequest(BaseModel):
    posted_by: str

class ReverseRequest(BaseModel):
    reversal_date: date; posted_by: str

class JournalEntryResponse(BaseModel):
    id: str; entry_number: str; entry_date: date
    description: str; status: str
    total_debit: Optional[float]; total_credit: Optional[float]
    source_module: Optional[str]; source_reference: Optional[str]
    class Config: from_attributes = True

class ARLineInput(BaseModel):
    description: str; unit_amount: float
    quantity: float = 1.0
    discount_amount: float = 0.0; tax_amount: float = 0.0
    fee_category_id: Optional[str] = None; account_id: Optional[str] = None

class ARInvoiceCreate(BaseModel):
    invoice_number: str; debtor_id: str; debtor_type: str
    invoice_date: date; due_date: date
    fiscal_period_id: Optional[str] = None
    notes: Optional[str] = None; created_by: Optional[str] = None
    line_items: List[ARLineInput]

class ARPaymentCreate(BaseModel):
    payment_number: str; amount: float; payment_date: date
    payment_method: str; transaction_reference: Optional[str] = None
    bank_account_id: Optional[str] = None; received_by: Optional[str] = None

class ARInvoiceResponse(BaseModel):
    id: str; invoice_number: str; debtor_id: str; debtor_type: str
    invoice_date: date; due_date: date; status: str
    total_amount: Optional[float]; amount_paid: Optional[float]; amount_outstanding: Optional[float]
    class Config: from_attributes = True

class ARPaymentResponse(BaseModel):
    id: str; payment_number: str; invoice_id: str
    amount: Optional[float]; payment_date: date; payment_method: str; status: str
    class Config: from_attributes = True

class APBillCreate(BaseModel):
    bill_number: str; vendor_id: str; vendor_name: Optional[str] = None
    bill_date: date; due_date: date
    subtotal: float; tax_amount: float = 0.0; total_amount: float
    source_reference: Optional[str] = None; source_module: Optional[str] = None
    fiscal_period_id: Optional[str] = None; notes: Optional[str] = None

class APPaymentCreate(BaseModel):
    payment_number: str; amount: float; payment_date: date
    payment_method: str; transaction_reference: Optional[str] = None
    bank_account_id: Optional[str] = None; paid_by: Optional[str] = None

class APBillResponse(BaseModel):
    id: str; bill_number: str; vendor_id: str; bill_date: date
    due_date: date; status: str; total_amount: Optional[float]
    amount_paid: Optional[float]; amount_outstanding: Optional[float]
    class Config: from_attributes = True

class BankAccountCreate(BaseModel):
    account_name: str; account_number: Optional[str] = None
    bank_name: Optional[str] = None; ifsc_code: Optional[str] = None
    account_type: str = "SAVINGS"; opening_balance: float = 0.0
    gl_account_id: Optional[str] = None

class BankTxnCreate(BaseModel):
    transaction_date: date; transaction_type: str
    amount: float; description: Optional[str] = None
    reference: Optional[str] = None

class ReconcileRequest(BaseModel):
    journal_entry_id: str

class BankAccountResponse(BaseModel):
    id: str; account_name: str; bank_name: Optional[str]
    account_number: Optional[str]; current_balance: Optional[float]; is_active: bool
    class Config: from_attributes = True

class BankTxnResponse(BaseModel):
    id: str; bank_account_id: str; transaction_date: date
    transaction_type: str; amount: Optional[float]
    reconciliation_status: str; description: Optional[str]
    class Config: from_attributes = True

class BudgetLineInput(BaseModel):
    description: str; amount_allocated: float; account_id: Optional[str] = None

class BudgetCreate(BaseModel):
    budget_code: str; name: str; fiscal_year_id: str
    department: Optional[str] = None
    line_items: List[BudgetLineInput]

class ApproveRequest(BaseModel):
    approved_by: str

class BudgetSpendRequest(BaseModel):
    description: str; amount: float

class BudgetResponse(BaseModel):
    id: str; budget_code: str; name: str; status: str
    total_allocated: Optional[float]; total_spent: Optional[float]; balance: Optional[float]
    class Config: from_attributes = True

class TaxConfigCreate(BaseModel):
    tax_code: str; name: str; tax_type: str; rate: float
    applies_to: Optional[str] = None; is_compound: bool = False

class TaxConfigResponse(BaseModel):
    id: str; tax_code: str; name: str; tax_type: str; rate: float; is_active: bool
    class Config: from_attributes = True

class PayslipInput(BaseModel):
    staff_id: str; staff_name: Optional[str] = None
    basic_salary: float = 0; hra: float = 0; da: float = 0
    special_allowance: float = 0; gross_salary: float
    pf_employee: float = 0; pf_employer: float = 0
    esi_employee: float = 0; tds: float = 0; other_deductions: float = 0
    total_deductions: float; payment_method: Optional[str] = None

class PayrollRunCreate(BaseModel):
    run_number: str; pay_period_start: date; pay_period_end: date
    fiscal_period_id: Optional[str] = None
    payslips: List[PayslipInput]

class DisburseRequest(BaseModel):
    salary_expense_account_id: str; bank_account_id: str
    entry_number: str; posted_by: str

class PayrollRunResponse(BaseModel):
    id: str; run_number: str; status: str
    pay_period_start: date; pay_period_end: date
    total_gross: Optional[float]; total_net: Optional[float]
    class Config: from_attributes = True

class FinancialEventCreate(BaseModel):
    event_type: str; source_module: str
    source_reference: Optional[str] = None
    amount: Optional[float] = None; payload: Optional[dict] = None

class FinancialEventResponse(BaseModel):
    id: str; event_type: str; source_module: str
    source_reference: Optional[str]; amount: Optional[float]
    is_processed: bool; processed_at: Optional[str]
    class Config: from_attributes = True


# ── Fiscal Year & Period ──────────────────────────────────────────────────────

@router.post("/fiscal-years", response_model=FiscalYearResponse, status_code=201)
def create_fiscal_year(payload: FiscalYearCreate, svc=Depends(get_svc)):
    return svc.create_fiscal_year(payload.model_dump())

@router.get("/fiscal-years", response_model=List[FiscalYearResponse])
def list_fiscal_years(svc=Depends(get_svc)):
    return svc.list_fiscal_years()

@router.post("/fiscal-years/{fy_id}/close", response_model=FiscalYearResponse)
def close_fiscal_year(fy_id: str, payload: CloseRequest, svc=Depends(get_svc)):
    try:
        return svc.close_fiscal_year(fy_id, payload.closed_by)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/fiscal-periods", response_model=FiscalPeriodResponse, status_code=201)
def create_fiscal_period(payload: FiscalPeriodCreate, svc=Depends(get_svc)):
    return svc.create_fiscal_period(payload.model_dump())

@router.post("/fiscal-periods/{period_id}/close", response_model=FiscalPeriodResponse)
def close_fiscal_period(period_id: str, payload: CloseRequest, svc=Depends(get_svc)):
    try:
        return svc.close_fiscal_period(period_id, payload.closed_by)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Chart of Accounts ─────────────────────────────────────────────────────────

@router.post("/accounts", response_model=AccountResponse, status_code=201)
def create_account(payload: AccountCreate, svc=Depends(get_svc)):
    return svc.create_account(payload.model_dump())

@router.get("/accounts", response_model=List[AccountResponse])
def list_accounts(account_type: Optional[str] = Query(None), svc=Depends(get_svc)):
    return svc.list_accounts(account_type)

@router.get("/accounts/{account_id}", response_model=AccountResponse)
def get_account(account_id: str, svc=Depends(get_svc)):
    obj = svc.get_account(account_id)
    if not obj:
        raise HTTPException(404, "Account not found")
    return obj


# ── Journal Engine ─────────────────────────────────────────────────────────────

@router.post("/journals", response_model=JournalEntryResponse, status_code=201)
def create_journal(payload: JournalEntryCreate, svc=Depends(get_svc)):
    try:
        return svc.create_journal_entry(
            entry_number=payload.entry_number,
            entry_date=payload.entry_date,
            description=payload.description,
            lines=[l.model_dump() for l in payload.lines],
            source_module=payload.source_module,
            source_reference=payload.source_reference,
            fiscal_period_id=payload.fiscal_period_id,
            created_by=payload.created_by,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.get("/journals", response_model=List[JournalEntryResponse])
def list_journals(status: Optional[str] = Query(None), svc=Depends(get_svc)):
    return svc.list_journal_entries(status)

@router.post("/journals/{entry_id}/post", response_model=JournalEntryResponse)
def post_journal(entry_id: str, payload: PostRequest, svc=Depends(get_svc)):
    try:
        return svc.post_journal_entry(entry_id, payload.posted_by)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/journals/{entry_id}/reverse", response_model=JournalEntryResponse)
def reverse_journal(entry_id: str, payload: ReverseRequest, svc=Depends(get_svc)):
    try:
        return svc.reverse_journal_entry(entry_id, payload.reversal_date, payload.posted_by)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Accounts Receivable ───────────────────────────────────────────────────────

@router.post("/ar/invoices", response_model=ARInvoiceResponse, status_code=201)
def create_ar_invoice(payload: ARInvoiceCreate, svc=Depends(get_svc)):
    data = payload.model_dump(exclude={"line_items"})
    lines = [l.model_dump() for l in payload.line_items]
    return svc.create_ar_invoice(data, lines)

@router.get("/ar/invoices", response_model=List[ARInvoiceResponse])
def list_ar_invoices(
    debtor_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    svc=Depends(get_svc),
):
    return svc.list_ar_invoices(debtor_id, status)

@router.post("/ar/invoices/{invoice_id}/issue", response_model=ARInvoiceResponse)
def issue_ar_invoice(invoice_id: str, svc=Depends(get_svc)):
    try:
        return svc.issue_ar_invoice(invoice_id)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/ar/invoices/{invoice_id}/pay", response_model=ARPaymentResponse, status_code=201)
def record_payment(invoice_id: str, payload: ARPaymentCreate, svc=Depends(get_svc)):
    try:
        return svc.record_ar_payment(invoice_id, payload.model_dump())
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.get("/ar/aging")
def ar_aging(svc=Depends(get_svc)):
    return svc.get_ar_aging()


# ── Accounts Payable ──────────────────────────────────────────────────────────

@router.post("/ap/bills", response_model=APBillResponse, status_code=201)
def create_ap_bill(payload: APBillCreate, svc=Depends(get_svc)):
    return svc.create_ap_bill(payload.model_dump())

@router.get("/ap/bills", response_model=List[APBillResponse])
def list_ap_bills(status: Optional[str] = Query(None), svc=Depends(get_svc)):
    return svc.list_ap_bills(status)

@router.post("/ap/bills/{bill_id}/pay", response_model=dict, status_code=201)
def pay_ap_bill(bill_id: str, payload: APPaymentCreate, svc=Depends(get_svc)):
    try:
        payment = svc.pay_ap_bill(bill_id, payload.model_dump())
        return {"id": payment.id, "payment_number": payment.payment_number, "amount": float(payment.amount)}
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Bank & Cash ───────────────────────────────────────────────────────────────

@router.post("/bank-accounts", response_model=BankAccountResponse, status_code=201)
def create_bank_account(payload: BankAccountCreate, svc=Depends(get_svc)):
    return svc.create_bank_account(payload.model_dump())

@router.get("/bank-accounts", response_model=List[BankAccountResponse])
def list_bank_accounts(svc=Depends(get_svc)):
    from src.domain.finance.infrastructure.models import BankAccountModel
    return svc.db.query(BankAccountModel).filter(BankAccountModel.is_active == True).all()

@router.post("/bank-accounts/{account_id}/transactions", response_model=BankTxnResponse, status_code=201)
def record_bank_txn(account_id: str, payload: BankTxnCreate, svc=Depends(get_svc)):
    try:
        return svc.record_bank_transaction(account_id, payload.model_dump())
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.get("/bank-accounts/{account_id}/transactions", response_model=List[BankTxnResponse])
def list_bank_txns(account_id: str, svc=Depends(get_svc)):
    return svc.list_bank_transactions(account_id)

@router.post("/bank-transactions/{txn_id}/reconcile", response_model=BankTxnResponse)
def reconcile_txn(txn_id: str, payload: ReconcileRequest, svc=Depends(get_svc)):
    try:
        return svc.reconcile_bank_transaction(txn_id, payload.journal_entry_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Budget ────────────────────────────────────────────────────────────────────

@router.post("/budgets", response_model=BudgetResponse, status_code=201)
def create_budget(payload: BudgetCreate, svc=Depends(get_svc)):
    data = payload.model_dump(exclude={"line_items"})
    lines = [l.model_dump() for l in payload.line_items]
    return svc.create_budget(data, lines)

@router.get("/budgets", response_model=List[BudgetResponse])
def list_budgets(svc=Depends(get_svc)):
    return svc.list_budgets()

@router.post("/budgets/{budget_id}/approve", response_model=BudgetResponse)
def approve_budget(budget_id: str, payload: ApproveRequest, svc=Depends(get_svc)):
    try:
        return svc.approve_budget(budget_id, payload.approved_by)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/budgets/{budget_id}/spend", response_model=BudgetResponse)
def record_spend(budget_id: str, payload: BudgetSpendRequest, svc=Depends(get_svc)):
    try:
        return svc.record_budget_spend(budget_id, payload.description, payload.amount)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Tax Configuration ─────────────────────────────────────────────────────────

@router.post("/tax-configs", response_model=TaxConfigResponse, status_code=201)
def create_tax_config(payload: TaxConfigCreate, svc=Depends(get_svc)):
    return svc.create_tax_config(payload.model_dump())

@router.get("/tax-configs", response_model=List[TaxConfigResponse])
def list_tax_configs(svc=Depends(get_svc)):
    return svc.list_tax_configs()


# ── Payroll ───────────────────────────────────────────────────────────────────

@router.post("/payroll/runs", response_model=PayrollRunResponse, status_code=201)
def create_payroll_run(payload: PayrollRunCreate, svc=Depends(get_svc)):
    data = payload.model_dump(exclude={"payslips"})
    payslips = [p.model_dump() for p in payload.payslips]
    return svc.create_payroll_run(data, payslips)

@router.get("/payroll/runs", response_model=List[PayrollRunResponse])
def list_payroll_runs(svc=Depends(get_svc)):
    return svc.list_payroll_runs()

@router.post("/payroll/runs/{run_id}/process", response_model=PayrollRunResponse)
def process_payroll(run_id: str, svc=Depends(get_svc)):
    try:
        return svc.process_payroll_run(run_id)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/payroll/runs/{run_id}/approve", response_model=PayrollRunResponse)
def approve_payroll(run_id: str, payload: ApproveRequest, svc=Depends(get_svc)):
    try:
        return svc.approve_payroll_run(run_id, payload.approved_by)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/payroll/runs/{run_id}/disburse", response_model=PayrollRunResponse)
def disburse_payroll(run_id: str, payload: DisburseRequest, svc=Depends(get_svc)):
    try:
        return svc.disburse_payroll(
            run_id=run_id,
            salary_expense_account_id=payload.salary_expense_account_id,
            bank_account_id=payload.bank_account_id,
            entry_number=payload.entry_number,
            posted_by=payload.posted_by,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Financial Events ──────────────────────────────────────────────────────────

@router.post("/events", response_model=FinancialEventResponse, status_code=201)
def ingest_event(payload: FinancialEventCreate, svc=Depends(get_svc)):
    return svc.ingest_financial_event(
        event_type=payload.event_type,
        source_module=payload.source_module,
        source_reference=payload.source_reference,
        amount=payload.amount,
        payload=payload.payload,
    )

@router.get("/events/pending", response_model=List[FinancialEventResponse])
def pending_events(svc=Depends(get_svc)):
    return svc.list_pending_events()

@router.post("/events/{event_id}/process", response_model=FinancialEventResponse)
def process_event(event_id: str, journal_entry_id: Optional[str] = Query(None), svc=Depends(get_svc)):
    try:
        return svc.process_financial_event(event_id, journal_entry_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Reporting ─────────────────────────────────────────────────────────────────

@router.get("/reports/trial-balance")
def trial_balance(svc=Depends(get_svc)):
    return svc.get_trial_balance()

@router.get("/reports/income-expense")
def income_expense(svc=Depends(get_svc)):
    return svc.get_income_expense_summary()

@router.get("/reports/ar-summary")
def ar_summary(svc=Depends(get_svc)):
    return svc.get_ar_summary()

@router.get("/reports/invoices/{invoice_id}/pdf")
def export_invoice_pdf(invoice_id: str, svc=Depends(get_svc)):
    try:
        invoice = svc._get_ar_invoice(invoice_id)
        pdf_buf = generate_invoice_pdf(invoice)
        return StreamingResponse(
            pdf_buf,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=invoice_{invoice.invoice_number}.pdf"}
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/reports/ar-summary/excel")
def export_ar_summary_excel(svc=Depends(get_svc)):
    try:
        invoices = svc.db.query(ARInvoiceModel).all()
        excel_buf = generate_ar_summary_excel(invoices)
        return StreamingResponse(
            excel_buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=ar_summary.xlsx"}
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
