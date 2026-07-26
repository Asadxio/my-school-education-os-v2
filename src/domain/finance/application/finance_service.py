"""
Phase 3E-E: Finance Management Engine – Service Layer
Engines:
  - ChartOfAccountsEngine    (COA management)
  - JournalEngine            (double-entry posting, reversal)
  - AREngine                 (invoicing, payment, aging)
  - APEngine                 (bills, vendor payments)
  - BankEngine               (bank accounts, transactions, reconciliation)
  - BudgetEngine             (allocation, spend tracking)
  - PayrollEngine            (run, payslip, disburse → journal)
  - TaxEngine                (tax config management)
  - FinancialEventEngine     (cross-domain event consumer)
  - ReportingEngine          (trial balance, P&L, balance sheet summary)
  - FiscalEngine             (fiscal year/period open/close)
"""

import json
from datetime import datetime, date
from decimal import Decimal
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, func

from src.domain.finance.infrastructure.models import (
    FiscalYearModel, FiscalPeriodModel,
    ChartOfAccountModel, JournalEntryModel, JournalLineModel,
    ARInvoiceModel, ARInvoiceLineModel, ARPaymentModel,
    APBillModel, APPaymentModel,
    BankAccountModel, BankTransactionModel,
    BudgetModel, BudgetLineModel,
    TaxConfigModel, PayrollRunModel, PayslipModel,
    FinancialEventModel,
    AccountType, AccountNature, JournalEntryStatus,
    InvoiceStatus, PaymentStatus, BudgetStatus,
    FiscalPeriodStatus, BankTransactionType, ReconciliationStatus,
    PayrollStatus, FinancialEventType, PaymentMethod,
)


class FinanceService:
    def __init__(self, db: Session):
        self.db = db

    # ── Fiscal Engine ──────────────────────────────────────────────────────

    def create_fiscal_year(self, data: Dict[str, Any]) -> FiscalYearModel:
        fy = FiscalYearModel(**data)
        self.db.add(fy)
        self.db.commit()
        self.db.refresh(fy)
        return fy

    def get_fiscal_year(self, fy_id: str) -> Optional[FiscalYearModel]:
        return self.db.query(FiscalYearModel).filter(FiscalYearModel.id == fy_id).first()

    def list_fiscal_years(self) -> List[FiscalYearModel]:
        return self.db.query(FiscalYearModel).order_by(FiscalYearModel.start_date.desc()).all()

    def close_fiscal_year(self, fy_id: str, closed_by: str) -> FiscalYearModel:
        fy = self.get_fiscal_year(fy_id)
        if not fy:
            raise ValueError("Fiscal year not found")
        if fy.is_closed:
            raise ValueError("Fiscal year is already closed")
        # Close all open periods
        periods = self.db.query(FiscalPeriodModel).filter(
            FiscalPeriodModel.fiscal_year_id == fy_id,
            FiscalPeriodModel.status == FiscalPeriodStatus.OPEN
        ).all()
        for p in periods:
            p.status = FiscalPeriodStatus.CLOSED
            p.closed_at = datetime.utcnow()
            p.closed_by = closed_by
        fy.is_closed = True
        fy.is_active = False
        fy.closed_at = datetime.utcnow()
        fy.closed_by = closed_by
        self.db.commit()
        self.db.refresh(fy)
        return fy

    def create_fiscal_period(self, data: Dict[str, Any]) -> FiscalPeriodModel:
        p = FiscalPeriodModel(**data)
        self.db.add(p)
        self.db.commit()
        self.db.refresh(p)
        return p

    def close_fiscal_period(self, period_id: str, closed_by: str) -> FiscalPeriodModel:
        p = self.db.query(FiscalPeriodModel).filter(FiscalPeriodModel.id == period_id).first()
        if not p:
            raise ValueError("Fiscal period not found")
        if p.status == FiscalPeriodStatus.CLOSED:
            raise ValueError("Period already closed")
        p.status = FiscalPeriodStatus.CLOSED
        p.closed_at = datetime.utcnow()
        p.closed_by = closed_by
        self.db.commit()
        self.db.refresh(p)
        return p

    # ── Chart of Accounts Engine ───────────────────────────────────────────

    def create_account(self, data: Dict[str, Any]) -> ChartOfAccountModel:
        acct = ChartOfAccountModel(**data)
        self.db.add(acct)
        self.db.commit()
        self.db.refresh(acct)
        return acct

    def get_account(self, account_id: str) -> Optional[ChartOfAccountModel]:
        return self.db.query(ChartOfAccountModel).filter(
            ChartOfAccountModel.id == account_id
        ).first()

    def get_account_by_code(self, code: str) -> Optional[ChartOfAccountModel]:
        return self.db.query(ChartOfAccountModel).filter(
            ChartOfAccountModel.account_code == code
        ).first()

    def list_accounts(self, account_type: Optional[str] = None) -> List[ChartOfAccountModel]:
        q = self.db.query(ChartOfAccountModel).filter(ChartOfAccountModel.is_active == True)
        if account_type:
            q = q.filter(ChartOfAccountModel.account_type == AccountType(account_type))
        return q.order_by(ChartOfAccountModel.account_code).all()

    # ── Journal Engine ─────────────────────────────────────────────────────

    def create_journal_entry(
        self,
        entry_number: str,
        entry_date: date,
        description: str,
        lines: List[Dict[str, Any]],
        source_module: Optional[str] = None,
        source_reference: Optional[str] = None,
        source_event_type: Optional[str] = None,
        fiscal_period_id: Optional[str] = None,
        created_by: Optional[str] = None,
    ) -> JournalEntryModel:
        """Create a double-entry journal with validation that debits == credits."""
        total_debit = Decimal("0")
        total_credit = Decimal("0")
        for line in lines:
            total_debit += Decimal(str(line.get("debit_amount", 0)))
            total_credit += Decimal(str(line.get("credit_amount", 0)))

        if abs(total_debit - total_credit) > Decimal("0.01"):
            raise ValueError(
                f"Journal entry is not balanced: DR={total_debit}, CR={total_credit}"
            )

        entry = JournalEntryModel(
            entry_number=entry_number,
            entry_date=entry_date,
            description=description,
            source_module=source_module,
            source_reference=source_reference,
            source_event_type=source_event_type,
            fiscal_period_id=fiscal_period_id,
            total_debit=total_debit,
            total_credit=total_credit,
            created_by=created_by,
            status=JournalEntryStatus.DRAFT,
        )
        self.db.add(entry)
        self.db.flush()

        for line in lines:
            jl = JournalLineModel(
                journal_entry_id=entry.id,
                account_id=line["account_id"],
                description=line.get("description"),
                debit_amount=Decimal(str(line.get("debit_amount", 0))),
                credit_amount=Decimal(str(line.get("credit_amount", 0))),
                reference=line.get("reference"),
            )
            self.db.add(jl)

        self.db.commit()
        self.db.refresh(entry)
        return entry

    def post_journal_entry(
        self, entry_id: str, posted_by: str
    ) -> JournalEntryModel:
        """Post a DRAFT journal entry and update CoA balances."""
        entry = self.db.query(JournalEntryModel).filter(
            JournalEntryModel.id == entry_id
        ).first()
        if not entry:
            raise ValueError("Journal entry not found")
        if entry.status != JournalEntryStatus.DRAFT:
            raise ValueError(f"Cannot post: entry is in state {entry.status}")

        # Update CoA current balances
        for line in entry.lines:
            acct = self.db.query(ChartOfAccountModel).filter(
                ChartOfAccountModel.id == line.account_id
            ).first()
            if acct:
                if acct.account_nature == AccountNature.DEBIT:
                    acct.current_balance = (
                        Decimal(str(acct.current_balance or 0))
                        + Decimal(str(line.debit_amount))
                        - Decimal(str(line.credit_amount))
                    )
                else:
                    acct.current_balance = (
                        Decimal(str(acct.current_balance or 0))
                        + Decimal(str(line.credit_amount))
                        - Decimal(str(line.debit_amount))
                    )

        entry.status = JournalEntryStatus.POSTED
        entry.posted_by = posted_by
        entry.posted_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def reverse_journal_entry(
        self, entry_id: str, reversal_date: date, posted_by: str
    ) -> JournalEntryModel:
        """Create and post a reversing journal entry."""
        original = self.db.query(JournalEntryModel).filter(
            JournalEntryModel.id == entry_id
        ).first()
        if not original:
            raise ValueError("Journal entry not found")
        if original.status != JournalEntryStatus.POSTED:
            raise ValueError("Only POSTED entries can be reversed")

        reversed_lines = []
        for line in original.lines:
            reversed_lines.append({
                "account_id": line.account_id,
                "description": f"Reversal: {line.description or ''}",
                "debit_amount": float(line.credit_amount),
                "credit_amount": float(line.debit_amount),
            })

        reversal = self.create_journal_entry(
            entry_number=f"REV-{original.entry_number}",
            entry_date=reversal_date,
            description=f"Reversal of {original.entry_number}: {original.description}",
            lines=reversed_lines,
            source_module=original.source_module,
            source_reference=original.source_reference,
            created_by=posted_by,
        )
        reversal = self.post_journal_entry(reversal.id, posted_by)
        original.status = JournalEntryStatus.REVERSED
        original.reversed_by = reversal.id
        self.db.commit()
        return reversal

    def list_journal_entries(
        self, status: Optional[str] = None, limit: int = 100
    ) -> List[JournalEntryModel]:
        q = self.db.query(JournalEntryModel)
        if status:
            q = q.filter(JournalEntryModel.status == JournalEntryStatus(status))
        return q.order_by(JournalEntryModel.entry_date.desc()).limit(limit).all()

    # ── AR Engine ──────────────────────────────────────────────────────────

    def create_ar_invoice(
        self,
        data: Dict[str, Any],
        line_items: List[Dict[str, Any]],
    ) -> ARInvoiceModel:
        invoice = ARInvoiceModel(**data)
        invoice.status = InvoiceStatus.DRAFT
        self.db.add(invoice)
        self.db.flush()

        subtotal = Decimal("0")
        tax_total = Decimal("0")
        discount_total = Decimal("0")

        for li in line_items:
            qty = Decimal(str(li.get("quantity", 1)))
            unit = Decimal(str(li["unit_amount"]))
            disc = Decimal(str(li.get("discount_amount", 0)))
            tax = Decimal(str(li.get("tax_amount", 0)))
            line_total = qty * unit - disc + tax
            line = ARInvoiceLineModel(
                invoice_id=invoice.id,
                fee_category_id=li.get("fee_category_id"),
                description=li["description"],
                quantity=qty,
                unit_amount=unit,
                discount_amount=disc,
                tax_amount=tax,
                line_total=line_total,
                account_id=li.get("account_id"),
            )
            self.db.add(line)
            subtotal += qty * unit
            discount_total += disc
            tax_total += tax

        invoice.subtotal = subtotal
        invoice.discount_amount = discount_total
        invoice.tax_amount = tax_total
        invoice.total_amount = subtotal - discount_total + tax_total
        invoice.amount_outstanding = invoice.total_amount
        self.db.commit()
        self.db.refresh(invoice)
        return invoice

    def issue_ar_invoice(self, invoice_id: str) -> ARInvoiceModel:
        invoice = self._get_ar_invoice(invoice_id)
        if invoice.status != InvoiceStatus.DRAFT:
            raise ValueError("Only DRAFT invoices can be issued")
        invoice.status = InvoiceStatus.ISSUED
        self.db.commit()
        self.db.refresh(invoice)
        return invoice

    def record_ar_payment(
        self,
        invoice_id: str,
        payment_data: Dict[str, Any],
    ) -> ARPaymentModel:
        invoice = self._get_ar_invoice(invoice_id)
        if invoice.status in [InvoiceStatus.PAID, InvoiceStatus.CANCELLED]:
            raise ValueError(f"Cannot pay invoice in state {invoice.status}")

        amount = Decimal(str(payment_data["amount"]))
        outstanding = Decimal(str(invoice.amount_outstanding))
        if amount > outstanding:
            raise ValueError(f"Payment {amount} exceeds outstanding {outstanding}")

        payment = ARPaymentModel(
            invoice_id=invoice_id,
            **{k: v for k, v in payment_data.items()},
        )
        self.db.add(payment)

        invoice.amount_paid = Decimal(str(invoice.amount_paid)) + amount
        invoice.amount_outstanding = outstanding - amount
        if invoice.amount_outstanding <= Decimal("0.01"):
            invoice.status = InvoiceStatus.PAID
        else:
            invoice.status = InvoiceStatus.PARTIALLY_PAID

        self.db.commit()
        self.db.refresh(payment)
        return payment

    def list_ar_invoices(
        self, debtor_id: Optional[str] = None, status: Optional[str] = None
    ) -> List[ARInvoiceModel]:
        q = self.db.query(ARInvoiceModel)
        if debtor_id:
            q = q.filter(ARInvoiceModel.debtor_id == debtor_id)
        if status:
            q = q.filter(ARInvoiceModel.status == InvoiceStatus(status))
        return q.order_by(ARInvoiceModel.invoice_date.desc()).all()

    def get_ar_aging(self) -> Dict[str, Any]:
        """AR aging buckets: current, 30/60/90+ days overdue."""
        today = date.today()
        invoices = self.db.query(ARInvoiceModel).filter(
            ARInvoiceModel.status.in_([InvoiceStatus.ISSUED, InvoiceStatus.PARTIALLY_PAID,
                                       InvoiceStatus.OVERDUE])
        ).all()
        buckets: Dict[str, float] = {"current": 0, "1_30": 0, "31_60": 0, "61_90": 0, "90_plus": 0}
        for inv in invoices:
            days = (today - inv.due_date).days if inv.due_date else 0
            amt = float(inv.amount_outstanding or 0)
            if days <= 0:
                buckets["current"] += amt
            elif days <= 30:
                buckets["1_30"] += amt
            elif days <= 60:
                buckets["31_60"] += amt
            elif days <= 90:
                buckets["61_90"] += amt
            else:
                buckets["90_plus"] += amt
        return buckets

    # ── AP Engine ──────────────────────────────────────────────────────────

    def create_ap_bill(
        self, data: Dict[str, Any]
    ) -> APBillModel:
        bill = APBillModel(**data)
        bill.amount_outstanding = bill.total_amount
        self.db.add(bill)
        self.db.commit()
        self.db.refresh(bill)
        return bill

    def pay_ap_bill(
        self, bill_id: str, payment_data: Dict[str, Any]
    ) -> APPaymentModel:
        bill = self.db.query(APBillModel).filter(APBillModel.id == bill_id).first()
        if not bill:
            raise ValueError("Bill not found")
        amount = Decimal(str(payment_data["amount"]))
        outstanding = Decimal(str(bill.amount_outstanding or 0))
        if amount > outstanding:
            raise ValueError("Payment exceeds outstanding amount")
        payment = APPaymentModel(bill_id=bill_id, **payment_data)
        self.db.add(payment)
        bill.amount_paid = Decimal(str(bill.amount_paid or 0)) + amount
        bill.amount_outstanding = outstanding - amount
        if bill.amount_outstanding <= Decimal("0.01"):
            bill.status = InvoiceStatus.PAID
        else:
            bill.status = InvoiceStatus.PARTIALLY_PAID
        self.db.commit()
        self.db.refresh(payment)
        return payment

    def list_ap_bills(self, status: Optional[str] = None) -> List[APBillModel]:
        q = self.db.query(APBillModel)
        if status:
            q = q.filter(APBillModel.status == InvoiceStatus(status))
        return q.order_by(APBillModel.due_date).all()

    # ── Bank Engine ────────────────────────────────────────────────────────

    def create_bank_account(self, data: Dict[str, Any]) -> BankAccountModel:
        acct = BankAccountModel(**data)
        acct.current_balance = acct.opening_balance or Decimal("0")
        self.db.add(acct)
        self.db.commit()
        self.db.refresh(acct)
        return acct

    def record_bank_transaction(
        self, bank_account_id: str, data: Dict[str, Any]
    ) -> BankTransactionModel:
        bank = self.db.query(BankAccountModel).filter(
            BankAccountModel.id == bank_account_id
        ).first()
        if not bank:
            raise ValueError("Bank account not found")
        txn = BankTransactionModel(bank_account_id=bank_account_id, **data)
        self.db.add(txn)
        amount = Decimal(str(data["amount"]))
        if data["transaction_type"] == "CREDIT":
            bank.current_balance = Decimal(str(bank.current_balance or 0)) + amount
        else:
            bank.current_balance = Decimal(str(bank.current_balance or 0)) - amount
        self.db.commit()
        self.db.refresh(txn)
        return txn

    def reconcile_bank_transaction(
        self, txn_id: str, journal_entry_id: str
    ) -> BankTransactionModel:
        txn = self.db.query(BankTransactionModel).filter(
            BankTransactionModel.id == txn_id
        ).first()
        if not txn:
            raise ValueError("Transaction not found")
        txn.reconciliation_status = ReconciliationStatus.RECONCILED
        txn.reconciled_journal_id = journal_entry_id
        txn.reconciled_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(txn)
        return txn

    def list_bank_transactions(
        self, bank_account_id: str, reconciled: Optional[bool] = None
    ) -> List[BankTransactionModel]:
        q = self.db.query(BankTransactionModel).filter(
            BankTransactionModel.bank_account_id == bank_account_id
        )
        if reconciled is False:
            q = q.filter(BankTransactionModel.reconciliation_status ==
                         ReconciliationStatus.UNRECONCILED)
        return q.order_by(BankTransactionModel.transaction_date.desc()).all()

    # ── Budget Engine ──────────────────────────────────────────────────────

    def create_budget(
        self,
        data: Dict[str, Any],
        line_items: List[Dict[str, Any]],
    ) -> BudgetModel:
        budget = BudgetModel(**data)
        budget.status = BudgetStatus.DRAFT
        self.db.add(budget)
        self.db.flush()

        total = Decimal("0")
        for li in line_items:
            allocated = Decimal(str(li["amount_allocated"]))
            bl = BudgetLineModel(
                budget_id=budget.id,
                account_id=li.get("account_id"),
                description=li["description"],
                amount_allocated=allocated,
                balance=allocated,
            )
            self.db.add(bl)
            total += allocated

        budget.total_allocated = total
        budget.balance = total
        self.db.commit()
        self.db.refresh(budget)
        return budget

    def approve_budget(self, budget_id: str, approved_by: str) -> BudgetModel:
        budget = self.db.query(BudgetModel).filter(BudgetModel.id == budget_id).first()
        if not budget:
            raise ValueError("Budget not found")
        if budget.status != BudgetStatus.DRAFT:
            raise ValueError("Only DRAFT budgets can be approved")
        budget.status = BudgetStatus.APPROVED
        budget.approved_by = approved_by
        budget.approved_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(budget)
        return budget

    def record_budget_spend(
        self,
        budget_id: str,
        description: str,
        amount: float,
    ) -> BudgetModel:
        """Record actual expenditure against a budget (called from Journal posting)."""
        budget = self.db.query(BudgetModel).filter(BudgetModel.id == budget_id).first()
        if not budget:
            raise ValueError("Budget not found")
        spend = Decimal(str(amount))
        budget.total_spent = Decimal(str(budget.total_spent or 0)) + spend
        budget.balance = Decimal(str(budget.total_allocated)) - Decimal(str(budget.total_spent))
        self.db.commit()
        self.db.refresh(budget)
        return budget

    def list_budgets(self) -> List[BudgetModel]:
        return self.db.query(BudgetModel).order_by(BudgetModel.created_at.desc()).all()

    # ── Tax Engine ─────────────────────────────────────────────────────────

    def create_tax_config(self, data: Dict[str, Any]) -> TaxConfigModel:
        tax = TaxConfigModel(**data)
        self.db.add(tax)
        self.db.commit()
        self.db.refresh(tax)
        return tax

    def list_tax_configs(self) -> List[TaxConfigModel]:
        return self.db.query(TaxConfigModel).filter(TaxConfigModel.is_active == True).all()

    # ── Payroll Engine ─────────────────────────────────────────────────────

    def create_payroll_run(
        self,
        data: Dict[str, Any],
        payslips: List[Dict[str, Any]],
    ) -> PayrollRunModel:
        run = PayrollRunModel(**data)
        run.status = PayrollStatus.DRAFT
        self.db.add(run)
        self.db.flush()

        total_gross = Decimal("0")
        total_deductions = Decimal("0")
        total_net = Decimal("0")
        total_employer_pf = Decimal("0")

        for ps in payslips:
            gross = Decimal(str(ps.get("gross_salary", 0)))
            deductions = Decimal(str(ps.get("total_deductions", 0)))
            net = gross - deductions
            payslip = PayslipModel(
                payroll_run_id=run.id,
                staff_id=ps["staff_id"],
                staff_name=ps.get("staff_name"),
                basic_salary=Decimal(str(ps.get("basic_salary", 0))),
                hra=Decimal(str(ps.get("hra", 0))),
                da=Decimal(str(ps.get("da", 0))),
                special_allowance=Decimal(str(ps.get("special_allowance", 0))),
                gross_salary=gross,
                pf_employee=Decimal(str(ps.get("pf_employee", 0))),
                pf_employer=Decimal(str(ps.get("pf_employer", 0))),
                esi_employee=Decimal(str(ps.get("esi_employee", 0))),
                tds=Decimal(str(ps.get("tds", 0))),
                other_deductions=Decimal(str(ps.get("other_deductions", 0))),
                total_deductions=deductions,
                net_salary=net,
                payment_method=PaymentMethod(ps["payment_method"]) if ps.get("payment_method") else None,
            )
            self.db.add(payslip)
            total_gross += gross
            total_deductions += deductions
            total_net += net
            total_employer_pf += Decimal(str(ps.get("pf_employer", 0)))

        run.total_gross = total_gross
        run.total_deductions = total_deductions
        run.total_net = total_net
        run.total_employer_pf = total_employer_pf
        self.db.commit()
        self.db.refresh(run)
        return run

    def approve_payroll_run(
        self, run_id: str, approved_by: str
    ) -> PayrollRunModel:
        run = self._get_payroll_run(run_id)
        if run.status != PayrollStatus.PROCESSED:
            raise ValueError("Only PROCESSED payroll runs can be approved")
        run.status = PayrollStatus.APPROVED
        run.approved_by = approved_by
        run.approved_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(run)
        return run

    def process_payroll_run(self, run_id: str) -> PayrollRunModel:
        run = self._get_payroll_run(run_id)
        if run.status != PayrollStatus.DRAFT:
            raise ValueError("Only DRAFT runs can be processed")
        run.status = PayrollStatus.PROCESSED
        run.processed_by = "SYSTEM"
        self.db.commit()
        self.db.refresh(run)
        return run

    def disburse_payroll(
        self,
        run_id: str,
        salary_expense_account_id: str,
        bank_account_id: str,
        entry_number: str,
        posted_by: str,
    ) -> PayrollRunModel:
        """
        Disburse payroll and generate journal:
        Dr  Salary Expense (gross)
        Cr  Bank / Cash      (net)
        Cr  PF Payable       (employee PF)
        Cr  TDS Payable      (TDS deducted)
        """
        run = self._get_payroll_run(run_id)
        if run.status != PayrollStatus.APPROVED:
            raise ValueError("Only APPROVED runs can be disbursed")

        lines = [
            {
                "account_id": salary_expense_account_id,
                "description": f"Payroll {run.run_number} - Gross",
                "debit_amount": float(run.total_gross),
                "credit_amount": 0,
            },
            {
                "account_id": bank_account_id,
                "description": f"Payroll {run.run_number} - Net disbursement",
                "debit_amount": 0,
                "credit_amount": float(run.total_net),
            },
            {
                "account_id": salary_expense_account_id,  # simplified — use PF payable in prod
                "description": f"Payroll {run.run_number} - PF & Deductions",
                "debit_amount": 0,
                "credit_amount": float(run.total_deductions),
            },
        ]

        entry = self.create_journal_entry(
            entry_number=entry_number,
            entry_date=date.today(),
            description=f"Payroll disbursement: {run.run_number}",
            lines=lines,
            source_module="PAYROLL",
            source_reference=run.id,
            source_event_type="PAYROLL_DISBURSED",
            created_by=posted_by,
        )
        self.post_journal_entry(entry.id, posted_by)
        run.status = PayrollStatus.DISBURSED
        run.payment_date = date.today()
        run.journal_entry_id = entry.id
        self.db.commit()
        self.db.refresh(run)
        return run

    def list_payroll_runs(self) -> List[PayrollRunModel]:
        return self.db.query(PayrollRunModel).order_by(
            PayrollRunModel.created_at.desc()
        ).all()

    # ── Financial Event Engine ─────────────────────────────────────────────

    def ingest_financial_event(
        self,
        event_type: str,
        source_module: str,
        source_reference: Optional[str],
        amount: Optional[float],
        payload: Optional[Dict[str, Any]],
    ) -> FinancialEventModel:
        """
        Receive a cross-domain financial event (from Inventory, Library, Hostel, etc.).
        Finance is the system of record — events are queued here for journal posting.
        """
        event = FinancialEventModel(
            event_type=FinancialEventType(event_type),
            source_module=source_module,
            source_reference=source_reference,
            amount=Decimal(str(amount)) if amount else None,
            payload=json.dumps(payload) if payload else None,
            is_processed=False,
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def process_financial_event(
        self,
        event_id: str,
        journal_entry_id: Optional[str] = None,
    ) -> FinancialEventModel:
        event = self.db.query(FinancialEventModel).filter(
            FinancialEventModel.id == event_id
        ).first()
        if not event:
            raise ValueError("Event not found")
        event.is_processed = True
        event.journal_entry_id = journal_entry_id
        event.processed_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(event)
        return event

    def list_pending_events(self) -> List[FinancialEventModel]:
        return self.db.query(FinancialEventModel).filter(
            FinancialEventModel.is_processed == False
        ).order_by(FinancialEventModel.created_at).all()

    # ── Reporting Engine ───────────────────────────────────────────────────

    def get_trial_balance(self) -> List[Dict[str, Any]]:
        """Trial balance: all COA accounts with debit/credit balances."""
        accounts = self.db.query(ChartOfAccountModel).filter(
            ChartOfAccountModel.is_active == True
        ).order_by(ChartOfAccountModel.account_code).all()
        rows = []
        total_debit = Decimal("0")
        total_credit = Decimal("0")
        for acct in accounts:
            balance = Decimal(str(acct.current_balance or 0))
            if acct.account_nature == AccountNature.DEBIT:
                dr = balance if balance >= 0 else Decimal("0")
                cr = abs(balance) if balance < 0 else Decimal("0")
            else:
                cr = balance if balance >= 0 else Decimal("0")
                dr = abs(balance) if balance < 0 else Decimal("0")
            if dr > 0 or cr > 0:
                rows.append({
                    "account_code": acct.account_code,
                    "account_name": acct.name,
                    "account_type": acct.account_type.value,
                    "debit": float(dr),
                    "credit": float(cr),
                })
                total_debit += dr
                total_credit += cr
        return {
            "rows": rows,
            "total_debit": float(total_debit),
            "total_credit": float(total_credit),
            "is_balanced": abs(total_debit - total_credit) <= Decimal("0.01"),
        }

    def get_income_expense_summary(self) -> Dict[str, Any]:
        """Simplified P&L: total income vs. total expenses from CoA balances."""
        accounts = self.db.query(ChartOfAccountModel).filter(
            ChartOfAccountModel.is_active == True,
            ChartOfAccountModel.account_type.in_([AccountType.INCOME, AccountType.EXPENSE]),
        ).all()
        total_income = Decimal("0")
        total_expense = Decimal("0")
        for acct in accounts:
            bal = Decimal(str(acct.current_balance or 0))
            if acct.account_type == AccountType.INCOME:
                total_income += bal
            else:
                total_expense += bal
        return {
            "total_income": float(total_income),
            "total_expense": float(total_expense),
            "net_surplus_deficit": float(total_income - total_expense),
        }

    def get_ar_summary(self) -> Dict[str, Any]:
        invoices = self.db.query(ARInvoiceModel).all()
        total_raised = sum(float(i.total_amount or 0) for i in invoices)
        total_collected = sum(float(i.amount_paid or 0) for i in invoices)
        total_outstanding = sum(float(i.amount_outstanding or 0) for i in invoices)
        return {
            "total_invoices": len(invoices),
            "total_raised": total_raised,
            "total_collected": total_collected,
            "total_outstanding": total_outstanding,
        }

    # ── Internal helpers ───────────────────────────────────────────────────

    def _get_ar_invoice(self, invoice_id: str) -> ARInvoiceModel:
        inv = self.db.query(ARInvoiceModel).filter(ARInvoiceModel.id == invoice_id).first()
        if not inv:
            raise ValueError(f"AR Invoice {invoice_id} not found")
        return inv

    def _get_payroll_run(self, run_id: str) -> PayrollRunModel:
        run = self.db.query(PayrollRunModel).filter(PayrollRunModel.id == run_id).first()
        if not run:
            raise ValueError(f"Payroll run {run_id} not found")
        return run
