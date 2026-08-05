"""
Phase 3.3 — Milestone 6: Finance & Fee Engine Hardening
Application Services Implementation

Features:
  - Multi-tenant RLS, OCC (Optimistic Concurrency Control), Soft Delete
  - Distributed Locking for concurrency control (Redis + in-memory fallback)
  - Transactional Outbox event publishing with standard envelope
  - Double-Entry Ledger (Balanced DEBIT / CREDIT, Append-Only, Reversals)
  - Sequential Gap-Safe Invoice Numbering
  - Deterministic Scholarship Precedence Engine
  - Installment Schedule Generator
  - Late Fee Engine (Grace period, fixed/percentage penalty, max cap)
  - Refund Approval Workflow (PENDING -> APPROVED -> COMPLETED with Reversals)
  - Write-Once Immutable Audit Logging
  - Analytics & Collection Dashboard Engine
  - Parent Portal Aggregations
"""

import json
import logging
import threading
import time
import uuid
from datetime import datetime, UTC, date, timedelta
from decimal import Decimal
from typing import List, Optional, Tuple, Dict, Any

from sqlalchemy import func, or_, and_, text, case
from sqlalchemy.orm import Session

from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.events.outbox import OutboxMessage
from src.shared.observability.middleware import get_request_id, get_correlation_id
from src.shared.unit_of_work import UnitOfWork

from src.domain.finance.infrastructure.models import (
    FeeCategoryDB, FeePlanDB, FeePlanItemDB, StudentFeePlanDB,
    FeeInvoiceDB, FeeInvoiceLineDB, FeeInstallmentDB, LateFeeRuleDB,
    ScholarshipDB, StudentScholarshipDB, FeePaymentDB, FeeRefundDB,
    FeeLedgerEntryDB, FeeAuditHistoryDB, FeeAssignmentDB, FeeInvoiceSequenceDB,
    FeeInvoiceStatus, FeePaymentStatus, FeePaymentMode, FeeRefundStatus,
    ScholarshipType, ScholarshipDiscountType, InstallmentFrequency, InstallmentStatus,
    LedgerEntryType, FeeAssignmentScope, SCHOLARSHIP_PRECEDENCE
)

logger = logging.getLogger("platform.finance")


# ── DISTRIBUTED LOCK ENGINE ───────────────────────────────────────────────────

_in_memory_locks: Dict[str, float] = {}
_in_memory_locks_mutex = threading.Lock()


def _get_distributed_lock(lock_key: str, expire_seconds: int = 30):
    from contextlib import contextmanager
    @contextmanager
    def _lock():
        redis_acquired = False
        in_memory_acquired = False
        try:
            from src.shared.caching.redis import redis_client
        except Exception:
            redis_client = None

        if redis_client:
            try:
                redis_acquired = bool(redis_client.set(lock_key, "1", nx=True, ex=expire_seconds))
            except Exception:
                redis_acquired = False

        if not redis_acquired:
            now = time.time()
            with _in_memory_locks_mutex:
                expired = [k for k, exp in _in_memory_locks.items() if exp < now]
                for k in expired:
                    del _in_memory_locks[k]
                if lock_key in _in_memory_locks:
                    in_memory_acquired = False
                else:
                    _in_memory_locks[lock_key] = now + expire_seconds
                    in_memory_acquired = True

        if not redis_acquired and not in_memory_acquired:
            raise RuntimeError(f"LOCK_CONTENTION: {lock_key}")
        try:
            yield
        finally:
            if redis_acquired:
                try:
                    redis_client.delete(lock_key)
                except Exception:
                    pass
            if in_memory_acquired:
                with _in_memory_locks_mutex:
                    _in_memory_locks.pop(lock_key, None)
    return _lock()


# ── OBSERVABILITY LOGGING & OUTBOX UTILITIES ─────────────────────────────────

def _log_finance_op(action: str, entity_name: str, entity_id: str, tenant_id: str, start_time: float, success: bool, error: Optional[str] = None):
    processing_time_ms = (time.perf_counter() - start_time) * 1000
    user_id = UserContext.get_user_id() or "system"
    correlation_id = get_correlation_id() or "unknown"
    request_id = get_request_id() or "unknown"

    log_payload = {
        "event": "finance_operation",
        "action": action,
        "entity": entity_name,
        "entity_id": entity_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "correlation_id": correlation_id,
        "request_id": request_id,
        "duration_ms": processing_time_ms,
        "status": "SUCCESS" if success else "FAILURE"
    }
    if error:
        log_payload["error"] = error
        logger.error(f"Finance operation failed: {action} on {entity_name}", extra=log_payload)
    else:
        logger.info(f"Finance operation succeeded: {action} on {entity_name}", extra=log_payload)


def _publish_outbox(session: Session, tenant_id: str, event_type: str, topic: str, payload_data: dict):
    event_id = str(uuid.uuid4())
    msg = OutboxMessage(
        id=event_id,
        topic=topic,
        event_type=event_type,
        payload={
            "event_id": event_id,
            "event_version": 1,
            "payload": {
                "tenant_id": tenant_id,
                **payload_data
            }
        }
    )
    session.add(msg)


def _record_audit(session: Session, tenant_id: str, entity_type: str, entity_id: str, action: str, previous_state: Optional[dict] = None, new_state: Optional[dict] = None, notes: Optional[str] = None):
    audit = FeeAuditHistoryDB(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        previous_state=json.dumps(previous_state) if previous_state else None,
        new_state=json.dumps(new_state) if new_state else None,
        changed_by=UserContext.get_user_id() or "system",
        changed_at=datetime.now(UTC).replace(tzinfo=None),
        correlation_id=get_correlation_id() or "unknown",
        notes=notes
    )
    session.add(audit)


# ── SEQUENTIAL INVOICE NUMBER GENERATOR ───────────────────────────────────────

def _generate_invoice_number(session: Session, tenant_id: str, prefix: str = "INV", academic_year_id: Optional[str] = None) -> str:
    year_str = datetime.now(UTC).strftime("%Y")
    seq_record = session.query(FeeInvoiceSequenceDB).filter_by(
        tenant_id=tenant_id,
        prefix=prefix,
        academic_year_id=academic_year_id
    ).first()

    if not seq_record:
        seq_record = FeeInvoiceSequenceDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            prefix=prefix,
            academic_year_id=academic_year_id,
            last_sequence=1
        )
        session.add(seq_record)
        seq_num = 1
    else:
        seq_record.last_sequence += 1
        seq_num = seq_record.last_sequence

    session.flush()
    return f"{prefix}-{year_str}-{seq_num:06d}"


def _generate_payment_number(session: Session, tenant_id: str) -> str:
    year_str = datetime.now(UTC).strftime("%Y")
    count = session.query(func.count(FeePaymentDB.id)).filter_by(tenant_id=tenant_id).scalar() or 0
    return f"PAY-{year_str}-{(count + 1):06d}"


def _generate_refund_number(session: Session, tenant_id: str) -> str:
    year_str = datetime.now(UTC).strftime("%Y")
    count = session.query(func.count(FeeRefundDB.id)).filter_by(tenant_id=tenant_id).scalar() or 0
    return f"REF-{year_str}-{(count + 1):06d}"


def _check_fiscal_period_open(session: Session, tenant_id: str, target_date: Optional[date] = None) -> None:
    """Raises ValueError if target_date falls within a CLOSED fiscal period."""
    from src.domain.finance.infrastructure.models import FiscalPeriodModel, FiscalPeriodStatus
    chk_date = target_date or date.today()
    period = session.query(FiscalPeriodModel).filter(
        FiscalPeriodModel.start_date <= chk_date,
        FiscalPeriodModel.end_date >= chk_date
    ).first()
    if period and period.status == FiscalPeriodStatus.CLOSED:
        raise ValueError(
            f"Fiscal Period '{period.name}' is CLOSED. Financial transactions (invoices, payments, refunds, journals) are locked for this period. Contact Super Admin to reopen."
        )


# ── SCHOLARSHIP PRECEDENCE ENGINE ─────────────────────────────────────────────

class ScholarshipEngine:
    @staticmethod
    def calculate_discounts(gross_amount: Decimal, student_scholarships: List[Tuple[ScholarshipDB, StudentScholarshipDB]]) -> Tuple[Decimal, List[dict]]:
        sorted_specs = sorted(
            student_scholarships,
            key=lambda item: SCHOLARSHIP_PRECEDENCE.get(item[0].scholarship_type.value if hasattr(item[0].scholarship_type, "value") else str(item[0].scholarship_type), 99)
        )

        remaining_base = gross_amount
        total_discount = Decimal("0.00")
        applied_details = []

        for sch, st_sch in sorted_specs:
            if not sch.is_active:
                continue

            disc_amount = Decimal("0.00")
            val = Decimal(str(sch.discount_value))

            disc_type = sch.discount_type.value if hasattr(sch.discount_type, "value") else str(sch.discount_type)

            if disc_type == ScholarshipDiscountType.PERCENTAGE.value:
                disc_amount = (remaining_base * val) / Decimal("100.00")
            elif disc_type == ScholarshipDiscountType.FIXED.value:
                disc_amount = val

            if sch.max_discount_cap is not None:
                cap = Decimal(str(sch.max_discount_cap))
                if disc_amount > cap:
                    disc_amount = cap

            if disc_amount > remaining_base:
                disc_amount = remaining_base

            total_discount += disc_amount
            remaining_base -= disc_amount

            sch_type_str = sch.scholarship_type.value if hasattr(sch.scholarship_type, "value") else str(sch.scholarship_type)

            applied_details.append({
                "scholarship_id": sch.id,
                "scholarship_name": sch.name,
                "scholarship_type": sch_type_str,
                "applied_amount": float(disc_amount)
            })

            if remaining_base <= 0:
                break

        return total_discount, applied_details


# ── INSTALLMENT SCHEDULE GENERATOR ───────────────────────────────────────────

class FeeInstallmentService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def generate_schedule(
        self,
        fee_plan_id: str,
        frequency: str,
        total_amount: Decimal,
        start_date: date,
        academic_year_id: Optional[str] = None
    ) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()

        freq_enum = InstallmentFrequency(frequency)
        num_installments = 1
        months_step = 12

        if freq_enum == InstallmentFrequency.MONTHLY:
            num_installments = 12
            months_step = 1
        elif freq_enum == InstallmentFrequency.QUARTERLY:
            num_installments = 4
            months_step = 3
        elif freq_enum == InstallmentFrequency.HALF_YEARLY:
            num_installments = 2
            months_step = 6
        elif freq_enum == InstallmentFrequency.ANNUAL:
            num_installments = 1
            months_step = 12
        elif freq_enum == InstallmentFrequency.CUSTOM:
            num_installments = 1
            months_step = 12

        inst_amount = (total_amount / Decimal(num_installments)).quantize(Decimal("0.01"))
        remainder = total_amount - (inst_amount * Decimal(num_installments))

        res_list = []
        with self.uow:
            self.uow.session.query(FeeInstallmentDB).filter_by(
                tenant_id=tenant_id,
                fee_plan_id=fee_plan_id,
                status=InstallmentStatus.PENDING
            ).delete()

            curr_date = start_date
            for idx in range(1, num_installments + 1):
                amt = inst_amount + (remainder if idx == num_installments else Decimal("0.00"))
                inst = FeeInstallmentDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    fee_plan_id=fee_plan_id,
                    academic_year_id=academic_year_id,
                    installment_number=idx,
                    frequency=freq_enum,
                    due_date=curr_date,
                    amount=amt,
                    status=InstallmentStatus.PENDING,
                    description=f"Installment #{idx} ({freq_enum.value})"
                )
                self.uow.session.add(inst)
                res_list.append({
                    "id": inst.id,
                    "installment_number": idx,
                    "frequency": freq_enum.value,
                    "due_date": curr_date.isoformat(),
                    "amount": float(amt),
                    "status": "PENDING"
                })

                m = curr_date.month + months_step
                y = curr_date.year + (m - 1) // 12
                m = ((m - 1) % 12) + 1
                curr_date = date(y, m, min(curr_date.day, 28))

            self.uow.commit()

        _log_finance_op("generate_schedule", "FeeInstallment", fee_plan_id, tenant_id, start_time, True)
        return res_list

    def list_installments(self, fee_plan_id: str) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(FeeInstallmentDB).filter_by(
                tenant_id=tenant_id,
                fee_plan_id=fee_plan_id
            ).order_by(FeeInstallmentDB.installment_number.asc()).all()
            return [
                {
                    "id": i.id,
                    "installment_number": i.installment_number,
                    "frequency": i.frequency.value if hasattr(i.frequency, "value") else str(i.frequency),
                    "due_date": i.due_date.isoformat(),
                    "amount": float(i.amount),
                    "status": i.status.value if hasattr(i.status, "value") else str(i.status)
                } for i in items
            ]


# ── LATE FEE SERVICE ──────────────────────────────────────────────────────────

class LateFeeService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_or_update_rule(self, fee_plan_id: str, grace_period_days: int, penalty_type: str, penalty_amount: float = 0.0, penalty_percentage: float = 0.0, max_penalty_cap: Optional[float] = None, description: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            rule = self.uow.session.query(LateFeeRuleDB).filter_by(
                tenant_id=tenant_id,
                fee_plan_id=fee_plan_id
            ).first()

            if not rule:
                rule = LateFeeRuleDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    fee_plan_id=fee_plan_id
                )
                self.uow.session.add(rule)

            rule.grace_period_days = grace_period_days
            rule.penalty_type = penalty_type
            rule.penalty_amount = Decimal(str(penalty_amount))
            rule.penalty_percentage = penalty_percentage
            rule.max_penalty_cap = Decimal(str(max_penalty_cap)) if max_penalty_cap is not None else None
            rule.description = description

            res = {
                "id": rule.id,
                "fee_plan_id": rule.fee_plan_id,
                "grace_period_days": rule.grace_period_days,
                "penalty_type": rule.penalty_type,
                "penalty_amount": float(rule.penalty_amount)
            }
            self.uow.commit()
            return res

    def calculate_late_fee(self, session: Session, tenant_id: str, fee_plan_id: str, due_date: date, outstanding_amount: Decimal) -> Decimal:
        today = date.today()
        if today <= due_date:
            return Decimal("0.00")

        rule = session.query(LateFeeRuleDB).filter_by(
            tenant_id=tenant_id,
            fee_plan_id=fee_plan_id
        ).first()

        if not rule:
            return Decimal("0.00")

        days_overdue = (today - due_date).days
        if days_overdue <= rule.grace_period_days:
            return Decimal("0.00")

        penalty = Decimal("0.00")
        if rule.penalty_type == "FIXED":
            penalty = Decimal(str(rule.penalty_amount))
        elif rule.penalty_type == "PERCENTAGE":
            penalty = (outstanding_amount * Decimal(str(rule.penalty_percentage))) / Decimal("100.00")

        if rule.max_penalty_cap is not None and penalty > Decimal(str(rule.max_penalty_cap)):
            penalty = Decimal(str(rule.max_penalty_cap))

        return penalty.quantize(Decimal("0.01"))


# ── SCHOLARSHIP SERVICE ───────────────────────────────────────────────────────

class ScholarshipService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_scholarship(
        self,
        name: str,
        scholarship_type: str,
        discount_type: str,
        discount_value: float,
        max_discount_cap: Optional[float] = None,
        applicable_fee_category_id: Optional[str] = None,
        academic_year_id: Optional[str] = None,
        description: Optional[str] = None
    ) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            sch = ScholarshipDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name=name,
                scholarship_type=ScholarshipType(scholarship_type),
                discount_type=ScholarshipDiscountType(discount_type),
                discount_value=Decimal(str(discount_value)),
                max_discount_cap=Decimal(str(max_discount_cap)) if max_discount_cap is not None else None,
                applicable_fee_category_id=applicable_fee_category_id,
                academic_year_id=academic_year_id,
                description=description,
                is_active=True
            )
            self.uow.session.add(sch)
            res = {
                "id": sch.id,
                "name": sch.name,
                "scholarship_type": sch.scholarship_type.value,
                "discount_type": sch.discount_type.value,
                "discount_value": float(sch.discount_value),
                "is_active": sch.is_active
            }
            self.uow.commit()
            return res

    def assign_to_student(self, student_id: str, scholarship_id: str, academic_year_id: Optional[str] = None, notes: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            st_sch = StudentScholarshipDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                student_id=student_id,
                scholarship_id=scholarship_id,
                academic_year_id=academic_year_id,
                approved_by=UserContext.get_user_id() or "admin",
                notes=notes
            )
            self.uow.session.add(st_sch)

            _publish_outbox(self.uow.session, tenant_id, "ScholarshipApplied", "finance.scholarship", {
                "student_id": student_id,
                "scholarship_id": scholarship_id
            })

            res = {
                "id": st_sch.id,
                "student_id": st_sch.student_id,
                "scholarship_id": st_sch.scholarship_id
            }
            self.uow.commit()
            return res

    def list_student_scholarships(self, student_id: str) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            st_schs = self.uow.session.query(StudentScholarshipDB).filter_by(
                tenant_id=tenant_id,
                student_id=student_id
            ).all()
            sch_ids = [s.scholarship_id for s in st_schs]
            if not sch_ids:
                return []
            schs = self.uow.session.query(ScholarshipDB).filter(
                ScholarshipDB.tenant_id == tenant_id,
                ScholarshipDB.id.in_(sch_ids)
            ).all()
            return [
                {
                    "id": s.id,
                    "name": s.name,
                    "scholarship_type": s.scholarship_type.value if hasattr(s.scholarship_type, "value") else str(s.scholarship_type),
                    "discount_value": float(s.discount_value)
                } for s in schs
            ]

    def list_scholarships(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(ScholarshipDB).filter_by(tenant_id=tenant_id).all()
            return [
                {
                    "id": s.id,
                    "name": s.name,
                    "scholarship_type": s.scholarship_type.value if hasattr(s.scholarship_type, "value") else str(s.scholarship_type),
                    "discount_type": s.discount_type.value if hasattr(s.discount_type, "value") else str(s.discount_type),
                    "discount_value": float(s.discount_value)
                } for s in items
            ]


# ── FEE INVOICE SERVICE ───────────────────────────────────────────────────────

class FeeInvoiceService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def generate_invoice(
        self,
        student_id: str,
        fee_plan_id: Optional[str] = None,
        installment_id: Optional[str] = None,
        academic_year_id: Optional[str] = None,
        due_date: Optional[date] = None,
        custom_items: Optional[List[dict]] = None,
        notes: Optional[str] = None
    ) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"finance:invoice:{tenant_id}:{student_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                _check_fiscal_period_open(session, tenant_id)
                inv_number = _generate_invoice_number(session, tenant_id, "INV", academic_year_id)
                inv_due_date = due_date or (date.today() + timedelta(days=30))

                subtotal = Decimal("0.00")
                line_items_to_add = []

                if custom_items:
                    for item in custom_items:
                        qty = Decimal(str(item.get("quantity", 1)))
                        unit_amt = Decimal(str(item["unit_amount"]))
                        l_tot = qty * unit_amt
                        subtotal += l_tot
                        line_items_to_add.append({
                            "description": item.get("description", "Custom Fee Item"),
                            "fee_category_id": item.get("fee_category_id"),
                            "quantity": qty,
                            "unit_amount": unit_amt,
                            "line_total": l_tot
                        })
                elif fee_plan_id:
                    items = session.query(FeePlanItemDB).filter_by(
                        tenant_id=tenant_id,
                        fee_plan_id=fee_plan_id
                    ).all()
                    for item in items:
                        amt = Decimal(str(item.amount))
                        subtotal += amt
                        cat = session.query(FeeCategoryDB).get(item.fee_category_id)
                        cat_name = cat.name if cat else "Fee Item"
                        line_items_to_add.append({
                            "description": cat_name,
                            "fee_category_id": item.fee_category_id,
                            "quantity": Decimal("1.00"),
                            "unit_amount": amt,
                            "line_total": amt
                        })
                elif installment_id:
                    inst = session.query(FeeInstallmentDB).get(installment_id)
                    if not inst:
                        raise ValueError(f"Installment {installment_id} not found")
                    amt = Decimal(str(inst.amount))
                    subtotal += amt
                    line_items_to_add.append({
                        "description": inst.description or "Installment Fee",
                        "installment_id": installment_id,
                        "quantity": Decimal("1.00"),
                        "unit_amount": amt,
                        "line_total": amt
                    })

                st_schs = session.query(ScholarshipDB, StudentScholarshipDB).join(
                    StudentScholarshipDB, ScholarshipDB.id == StudentScholarshipDB.scholarship_id
                ).filter(
                    StudentScholarshipDB.tenant_id == tenant_id,
                    StudentScholarshipDB.student_id == student_id,
                    ScholarshipDB.is_active == True
                ).all()

                scholarship_discount, _ = ScholarshipEngine.calculate_discounts(subtotal, st_schs)

                total_amount = subtotal - scholarship_discount
                if total_amount < Decimal("0.00"):
                    total_amount = Decimal("0.00")

                invoice = FeeInvoiceDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    invoice_number=inv_number,
                    student_id=student_id,
                    academic_year_id=academic_year_id,
                    fee_plan_id=fee_plan_id,
                    installment_id=installment_id,
                    status=FeeInvoiceStatus.ISSUED,
                    invoice_date=date.today(),
                    due_date=inv_due_date,
                    subtotal=subtotal,
                    discount_amount=Decimal("0.00"),
                    scholarship_amount=scholarship_discount,
                    late_fee_amount=Decimal("0.00"),
                    tax_amount=Decimal("0.00"),
                    total_amount=total_amount,
                    amount_paid=Decimal("0.00"),
                    amount_outstanding=total_amount,
                    notes=notes
                )
                session.add(invoice)

                for line in line_items_to_add:
                    line_obj = FeeInvoiceLineDB(
                        id=str(uuid.uuid4()),
                        tenant_id=tenant_id,
                        invoice_id=invoice.id,
                        description=line["description"],
                        fee_category_id=line.get("fee_category_id"),
                        installment_id=line.get("installment_id"),
                        quantity=line["quantity"],
                        unit_amount=line["unit_amount"],
                        line_total=line["line_total"]
                    )
                    session.add(line_obj)

                _record_audit(session, tenant_id, "FeeInvoice", invoice.id, "GENERATED", new_state={
                    "invoice_number": inv_number,
                    "student_id": student_id,
                    "total_amount": float(total_amount)
                })

                _publish_outbox(session, tenant_id, "InvoiceGenerated", "finance.invoice", {
                    "invoice_id": invoice.id,
                    "invoice_number": inv_number,
                    "student_id": student_id,
                    "total_amount": float(total_amount)
                })

                res = {
                    "id": invoice.id,
                    "invoice_number": invoice.invoice_number,
                    "student_id": invoice.student_id,
                    "status": invoice.status.value,
                    "subtotal": float(invoice.subtotal),
                    "scholarship_amount": float(invoice.scholarship_amount),
                    "total_amount": float(invoice.total_amount),
                    "amount_paid": float(invoice.amount_paid),
                    "amount_outstanding": float(invoice.amount_outstanding),
                    "invoice_date": invoice.invoice_date.isoformat(),
                    "due_date": invoice.due_date.isoformat()
                }

                self.uow.commit()
                _log_finance_op("generate_invoice", "FeeInvoice", invoice.id, tenant_id, start_time, True)
                return res

    def get_invoice(self, invoice_id: str) -> Optional[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            inv = self.uow.session.query(FeeInvoiceDB).filter_by(
                tenant_id=tenant_id,
                id=invoice_id
            ).first()
            if not inv:
                return None
            return {
                "id": inv.id,
                "invoice_number": inv.invoice_number,
                "student_id": inv.student_id,
                "status": inv.status.value if hasattr(inv.status, "value") else str(inv.status),
                "subtotal": float(inv.subtotal),
                "scholarship_amount": float(inv.scholarship_amount),
                "total_amount": float(inv.total_amount),
                "amount_paid": float(inv.amount_paid),
                "amount_outstanding": float(inv.amount_outstanding),
                "invoice_date": inv.invoice_date.isoformat(),
                "due_date": inv.due_date.isoformat()
            }

    def list_invoices(
        self,
        student_id: Optional[str] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            q = self.uow.session.query(FeeInvoiceDB).filter_by(tenant_id=tenant_id)
            if student_id:
                q = q.filter(FeeInvoiceDB.student_id == student_id)
            if status:
                q = q.filter(FeeInvoiceDB.status == FeeInvoiceStatus(status))
            items = q.order_by(FeeInvoiceDB.created_at.desc()).offset(skip).limit(limit).all()
            return [
                {
                    "id": inv.id,
                    "invoice_number": inv.invoice_number,
                    "student_id": inv.student_id,
                    "status": inv.status.value if hasattr(inv.status, "value") else str(inv.status),
                    "total_amount": float(inv.total_amount),
                    "amount_outstanding": float(inv.amount_outstanding)
                } for inv in items
            ]

    def search_invoices(
        self,
        q: Optional[str] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[dict], int]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            query = self.uow.session.query(FeeInvoiceDB).filter_by(tenant_id=tenant_id)
            if status:
                query = query.filter(FeeInvoiceDB.status == FeeInvoiceStatus(status))
            if q:
                search_pattern = f"%{q}%"
                query = query.filter(
                    or_(
                        FeeInvoiceDB.invoice_number.ilike(search_pattern),
                        FeeInvoiceDB.student_id.ilike(search_pattern),
                        FeeInvoiceDB.notes.ilike(search_pattern)
                    )
                )
            total = query.count()
            items = query.order_by(FeeInvoiceDB.created_at.desc()).offset(skip).limit(limit).all()
            res_items = [
                {
                    "id": inv.id,
                    "invoice_number": inv.invoice_number,
                    "student_id": inv.student_id,
                    "status": inv.status.value if hasattr(inv.status, "value") else str(inv.status),
                    "total_amount": float(inv.total_amount),
                    "amount_outstanding": float(inv.amount_outstanding)
                } for inv in items
            ]
            return res_items, total

    def cancel_invoice(self, invoice_id: str, reason: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()

        with self.uow:
            invoice = self.uow.session.query(FeeInvoiceDB).filter_by(
                tenant_id=tenant_id,
                id=invoice_id
            ).first()

            if not invoice:
                raise ValueError(f"Invoice {invoice_id} not found")

            if invoice.amount_paid > Decimal("0.00"):
                raise ValueError("Cannot cancel an invoice with payments posted. Issue a refund instead.")

            prev_state = {"status": invoice.status.value}
            invoice.status = FeeInvoiceStatus.CANCELLED
            invoice.cancelled_reason = reason

            _record_audit(self.uow.session, tenant_id, "FeeInvoice", invoice.id, "CANCELLED", previous_state=prev_state, new_state={"status": "CANCELLED"})

            _publish_outbox(self.uow.session, tenant_id, "InvoiceCancelled", "finance.invoice", {
                "invoice_id": invoice.id,
                "invoice_number": invoice.invoice_number,
                "reason": reason
            })

            res = {
                "id": invoice.id,
                "invoice_number": invoice.invoice_number,
                "status": "CANCELLED",
                "reason": reason
            }
            self.uow.commit()
            _log_finance_op("cancel_invoice", "FeeInvoice", invoice.id, tenant_id, start_time, True)
            return res


# ── FEE PAYMENT SERVICE & DOUBLE-ENTRY LEDGER ────────────────────────────────

class FeePaymentService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def post_payment(
        self,
        invoice_id: str,
        amount: float,
        payment_mode: str,
        transaction_reference: Optional[str] = None,
        notes: Optional[str] = None,
        is_advance: bool = False
    ) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()

        pay_amt = Decimal(str(amount))
        if pay_amt <= Decimal("0.00"):
            raise ValueError("Payment amount must be strictly positive")

        lock_key = f"finance:payment:{tenant_id}:{invoice_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                _check_fiscal_period_open(session, tenant_id)
                invoice = session.query(FeeInvoiceDB).filter_by(
                    tenant_id=tenant_id,
                    id=invoice_id
                ).first()

                if not invoice:
                    raise ValueError(f"Invoice {invoice_id} not found")

                if invoice.status in (FeeInvoiceStatus.CANCELLED, FeeInvoiceStatus.WRITTEN_OFF):
                    raise ValueError(f"Cannot post payment against {invoice.status.value} invoice")

                if not is_advance and pay_amt > invoice.amount_outstanding:
                    raise ValueError(f"Payment amount ({pay_amt}) exceeds outstanding amount ({invoice.amount_outstanding})")

                pay_num = _generate_payment_number(session, tenant_id)

                payment = FeePaymentDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    payment_number=pay_num,
                    invoice_id=invoice.id,
                    student_id=invoice.student_id,
                    payment_date=date.today(),
                    amount=pay_amt,
                    payment_mode=FeePaymentMode(payment_mode),
                    status=FeePaymentStatus.COMPLETED,
                    transaction_reference=transaction_reference,
                    received_by=UserContext.get_user_id() or "cashier",
                    is_advance=is_advance,
                    notes=notes
                )
                session.add(payment)

                invoice.amount_paid += pay_amt
                invoice.amount_outstanding = invoice.total_amount - invoice.amount_paid

                if invoice.amount_outstanding <= Decimal("0.00"):
                    invoice.amount_outstanding = Decimal("0.00")
                    invoice.status = FeeInvoiceStatus.PAID
                else:
                    invoice.status = FeeInvoiceStatus.PARTIALLY_PAID

                txn_id = str(uuid.uuid4())
                dr_entry = FeeLedgerEntryDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    transaction_id=txn_id,
                    entry_type=LedgerEntryType.DEBIT,
                    student_id=invoice.student_id,
                    invoice_id=invoice.id,
                    payment_id=payment.id,
                    amount=pay_amt,
                    description=f"Fee Payment Received ({payment_mode}) - Ref {pay_num}",
                    entry_date=date.today(),
                    source_event="PaymentReceived",
                    academic_year_id=invoice.academic_year_id
                )
                cr_entry = FeeLedgerEntryDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    transaction_id=txn_id,
                    entry_type=LedgerEntryType.CREDIT,
                    student_id=invoice.student_id,
                    invoice_id=invoice.id,
                    payment_id=payment.id,
                    amount=pay_amt,
                    description=f"Fee Revenue Credit - Ref {pay_num}",
                    entry_date=date.today(),
                    source_event="PaymentReceived",
                    academic_year_id=invoice.academic_year_id
                )
                session.add(dr_entry)
                session.add(cr_entry)

                _record_audit(session, tenant_id, "FeePayment", payment.id, "POSTED", new_state={
                    "payment_number": pay_num,
                    "amount": float(pay_amt),
                    "mode": payment_mode
                })

                _publish_outbox(session, tenant_id, "PaymentReceived", "finance.payment", {
                    "payment_id": payment.id,
                    "payment_number": pay_num,
                    "invoice_id": invoice.id,
                    "student_id": invoice.student_id,
                    "amount": float(pay_amt)
                })

                _publish_outbox(session, tenant_id, "ReceiptGenerated", "finance.receipt", {
                    "payment_id": payment.id,
                    "receipt_number": pay_num,
                    "student_id": invoice.student_id,
                    "amount": float(pay_amt)
                })

                res = {
                    "id": payment.id,
                    "payment_number": payment.payment_number,
                    "invoice_id": payment.invoice_id,
                    "student_id": payment.student_id,
                    "amount": float(payment.amount),
                    "payment_mode": payment.payment_mode.value,
                    "status": payment.status.value,
                    "transaction_reference": payment.transaction_reference,
                    "payment_date": payment.payment_date.isoformat()
                }

                self.uow.commit()
                _log_finance_op("post_payment", "FeePayment", payment.id, tenant_id, start_time, True)
                return res

    def list_payments(self, invoice_id: Optional[str] = None, student_id: Optional[str] = None) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            q = self.uow.session.query(FeePaymentDB).filter_by(tenant_id=tenant_id)
            if invoice_id:
                q = q.filter(FeePaymentDB.invoice_id == invoice_id)
            if student_id:
                q = q.filter(FeePaymentDB.student_id == student_id)
            payments = q.order_by(FeePaymentDB.created_at.desc()).all()
            return [
                {
                    "id": p.id,
                    "payment_number": p.payment_number,
                    "invoice_id": p.invoice_id,
                    "student_id": p.student_id,
                    "amount": float(p.amount),
                    "payment_mode": p.payment_mode.value if hasattr(p.payment_mode, "value") else str(p.payment_mode),
                    "payment_date": p.payment_date.isoformat()
                } for p in payments
            ]


# ── FEE REFUND SERVICE ────────────────────────────────────────────────────────

class FeeRefundService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def initiate_refund(self, invoice_id: str, refund_amount: float, reason: str, payment_id: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()

        ref_amt = Decimal(str(refund_amount))
        if ref_amt <= Decimal("0.00"):
            raise ValueError("Refund amount must be strictly positive")

        with self.uow:
            session = self.uow.session
            invoice = session.query(FeeInvoiceDB).filter_by(
                tenant_id=tenant_id,
                id=invoice_id
            ).first()

            if not invoice:
                raise ValueError(f"Invoice {invoice_id} not found")

            if ref_amt > invoice.amount_paid:
                raise ValueError(f"Refund amount ({ref_amt}) cannot exceed paid amount ({invoice.amount_paid})")

            ref_num = _generate_refund_number(session, tenant_id)

            refund = FeeRefundDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                refund_number=ref_num,
                invoice_id=invoice.id,
                payment_id=payment_id,
                student_id=invoice.student_id,
                refund_amount=ref_amt,
                status=FeeRefundStatus.PENDING,
                reason=reason
            )
            session.add(refund)

            _record_audit(session, tenant_id, "FeeRefund", refund.id, "INITIATED", new_state={
                "refund_number": ref_num,
                "amount": float(ref_amt)
            })

            _publish_outbox(session, tenant_id, "RefundInitiated", "finance.refund", {
                "refund_id": refund.id,
                "refund_number": ref_num,
                "amount": float(ref_amt)
            })

            res = {
                "id": refund.id,
                "refund_number": refund.refund_number,
                "invoice_id": refund.invoice_id,
                "student_id": refund.student_id,
                "refund_amount": float(refund.refund_amount),
                "status": refund.status.value
            }
            self.uow.commit()
            _log_finance_op("initiate_refund", "FeeRefund", refund.id, tenant_id, start_time, True)
            return res

    def approve_refund(self, refund_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        lock_key = f"finance:refund:{tenant_id}:{refund_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                refund = session.query(FeeRefundDB).filter_by(
                    tenant_id=tenant_id,
                    id=refund_id
                ).first()

                if not refund:
                    raise ValueError(f"Refund {refund_id} not found")

                if refund.status != FeeRefundStatus.PENDING:
                    raise ValueError(f"Refund is in status {refund.status.value}, expected PENDING")

                refund.status = FeeRefundStatus.APPROVED
                refund.approved_by = UserContext.get_user_id() or "approver"
                refund.approved_at = datetime.now(UTC).replace(tzinfo=None)

                _record_audit(session, tenant_id, "FeeRefund", refund.id, "APPROVED")

                _publish_outbox(session, tenant_id, "RefundApproved", "finance.refund", {
                    "refund_id": refund.id,
                    "refund_number": refund.refund_number
                })

                res = {
                    "id": refund.id,
                    "refund_number": refund.refund_number,
                    "status": "APPROVED",
                    "approved_by": refund.approved_by
                }
                self.uow.commit()
                return res

    def complete_refund(self, refund_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        lock_key = f"finance:refund:{tenant_id}:{refund_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                refund = session.query(FeeRefundDB).filter_by(
                    tenant_id=tenant_id,
                    id=refund_id
                ).first()

                if not refund:
                    raise ValueError(f"Refund {refund_id} not found")

                if refund.status != FeeRefundStatus.APPROVED:
                    raise ValueError(f"Refund must be APPROVED before completion. Current status: {refund.status.value}")

                refund.status = FeeRefundStatus.COMPLETED
                refund.completed_at = datetime.now(UTC).replace(tzinfo=None)

                invoice = session.query(FeeInvoiceDB).get(refund.invoice_id)
                if invoice:
                    invoice.amount_paid -= refund.refund_amount
                    invoice.amount_outstanding = invoice.total_amount - invoice.amount_paid
                    if invoice.amount_outstanding > Decimal("0.00") and invoice.status == FeeInvoiceStatus.PAID:
                        invoice.status = FeeInvoiceStatus.PARTIALLY_PAID

                txn_id = str(uuid.uuid4())
                rev_dr = FeeLedgerEntryDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    transaction_id=txn_id,
                    entry_type=LedgerEntryType.DEBIT,
                    student_id=refund.student_id,
                    invoice_id=refund.invoice_id,
                    refund_id=refund.id,
                    amount=refund.refund_amount,
                    description=f"Refund Reversal Debit - Ref {refund.refund_number}",
                    entry_date=date.today(),
                    source_event="RefundCompleted",
                    is_reversal=True
                )
                rev_cr = FeeLedgerEntryDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    transaction_id=txn_id,
                    entry_type=LedgerEntryType.CREDIT,
                    student_id=refund.student_id,
                    invoice_id=refund.invoice_id,
                    refund_id=refund.id,
                    amount=refund.refund_amount,
                    description=f"Refund Cash Output Credit - Ref {refund.refund_number}",
                    entry_date=date.today(),
                    source_event="RefundCompleted",
                    is_reversal=True
                )
                session.add(rev_dr)
                session.add(rev_cr)

                refund.reversal_ledger_entry_id = rev_dr.id

                _record_audit(session, tenant_id, "FeeRefund", refund.id, "COMPLETED")

                _publish_outbox(session, tenant_id, "RefundCompleted", "finance.refund", {
                    "refund_id": refund.id,
                    "refund_number": refund.refund_number,
                    "amount": float(refund.refund_amount)
                })

                res = {
                    "id": refund.id,
                    "refund_number": refund.refund_number,
                    "status": "COMPLETED",
                    "reversal_ledger_entry_id": rev_dr.id
                }
                self.uow.commit()
                return res


# ── FEE LEDGER SERVICE ────────────────────────────────────────────────────────

class FeeLedgerService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def list_entries(self, student_id: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            q = self.uow.session.query(FeeLedgerEntryDB).filter_by(tenant_id=tenant_id)
            if student_id:
                q = q.filter(FeeLedgerEntryDB.student_id == student_id)
            entries = q.order_by(FeeLedgerEntryDB.created_at.desc()).offset(skip).limit(limit).all()
            return [
                {
                    "id": e.id,
                    "transaction_id": e.transaction_id,
                    "entry_type": e.entry_type.value if hasattr(e.entry_type, "value") else str(e.entry_type),
                    "student_id": e.student_id,
                    "amount": float(e.amount),
                    "description": e.description,
                    "entry_date": e.entry_date.isoformat(),
                    "source_event": e.source_event,
                    "is_reversal": e.is_reversal
                } for e in entries
            ]

    def verify_ledger_balance(self, student_id: Optional[str] = None) -> Tuple[Decimal, Decimal, bool]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session
            q_dr = session.query(func.coalesce(func.sum(FeeLedgerEntryDB.amount), 0)).filter_by(
                tenant_id=tenant_id,
                entry_type=LedgerEntryType.DEBIT
            )
            q_cr = session.query(func.coalesce(func.sum(FeeLedgerEntryDB.amount), 0)).filter_by(
                tenant_id=tenant_id,
                entry_type=LedgerEntryType.CREDIT
            )
            if student_id:
                q_dr = q_dr.filter(FeeLedgerEntryDB.student_id == student_id)
                q_cr = q_cr.filter(FeeLedgerEntryDB.student_id == student_id)

            total_dr = Decimal(str(q_dr.scalar()))
            total_cr = Decimal(str(q_cr.scalar()))

            return total_dr, total_cr, (total_dr == total_cr)

    def audit_reconciliation(self) -> dict:
        """Comprehensive audit reconciliation of the double-entry fee ledger."""
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session
            total_dr, total_cr, is_balanced = self.verify_ledger_balance()

            total_entries = session.query(func.count(FeeLedgerEntryDB.id)).filter_by(tenant_id=tenant_id).scalar() or 0

            # Count orphan entries (entries not linked to invoice, payment, or refund)
            orphans = session.query(func.count(FeeLedgerEntryDB.id)).filter(
                FeeLedgerEntryDB.tenant_id == tenant_id,
                FeeLedgerEntryDB.invoice_id.is_(None),
                FeeLedgerEntryDB.payment_id.is_(None),
                FeeLedgerEntryDB.refund_id.is_(None)
            ).scalar() or 0

            # Check transaction_id group balance (every transaction_id must have net sum == 0 when DEBIT is + and CREDIT is -)
            # Find any transaction_id where DR_sum != CR_sum
            unbalanced_txns = session.query(
                FeeLedgerEntryDB.transaction_id
            ).filter_by(tenant_id=tenant_id).group_by(
                FeeLedgerEntryDB.transaction_id
            ).having(
                func.sum(
                    case((FeeLedgerEntryDB.entry_type == LedgerEntryType.DEBIT, FeeLedgerEntryDB.amount), else_=-FeeLedgerEntryDB.amount)
                ) != 0
            ).count()

            return {
                "tenant_id": tenant_id,
                "is_balanced": is_balanced,
                "total_debits": float(total_dr),
                "total_credits": float(total_cr),
                "total_ledger_entries": total_entries,
                "orphan_entries_count": orphans,
                "unbalanced_transactions_count": unbalanced_txns,
                "audit_timestamp": datetime.now(UTC).isoformat()
            }


# ── FEE ASSIGNMENT SERVICE ────────────────────────────────────────────────────

class FeeAssignmentService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def assign_fee_plan(self, fee_plan_id: str, scope: str, scope_id: str, academic_year_id: Optional[str] = None, notes: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            assign = FeeAssignmentDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                fee_plan_id=fee_plan_id,
                scope=FeeAssignmentScope(scope),
                scope_id=scope_id,
                academic_year_id=academic_year_id,
                assigned_by=UserContext.get_user_id() or "admin",
                notes=notes,
                is_active=True
            )
            self.uow.session.add(assign)

            _publish_outbox(self.uow.session, tenant_id, "FeeAssigned", "finance.assignment", {
                "assignment_id": assign.id,
                "fee_plan_id": fee_plan_id,
                "scope": scope,
                "scope_id": scope_id
            })

            res = {
                "id": assign.id,
                "fee_plan_id": assign.fee_plan_id,
                "scope": assign.scope.value,
                "scope_id": assign.scope_id
            }
            self.uow.commit()
            return res


# ── FEE ANALYTICS SERVICE ─────────────────────────────────────────────────────

class FeeAnalyticsService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def get_dashboard_metrics(self) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session

            expected = session.query(func.coalesce(func.sum(FeeInvoiceDB.total_amount), 0)).filter(
                FeeInvoiceDB.tenant_id == tenant_id,
                FeeInvoiceDB.status != FeeInvoiceStatus.CANCELLED
            ).scalar()

            collected = session.query(func.coalesce(func.sum(FeePaymentDB.amount), 0)).filter_by(
                tenant_id=tenant_id,
                status=FeePaymentStatus.COMPLETED
            ).scalar()

            pending = session.query(func.coalesce(func.sum(FeeInvoiceDB.amount_outstanding), 0)).filter(
                FeeInvoiceDB.tenant_id == tenant_id,
                FeeInvoiceDB.status.in_([FeeInvoiceStatus.ISSUED, FeeInvoiceStatus.PARTIALLY_PAID])
            ).scalar()

            overdue = session.query(func.coalesce(func.sum(FeeInvoiceDB.amount_outstanding), 0)).filter(
                FeeInvoiceDB.tenant_id == tenant_id,
                FeeInvoiceDB.status == FeeInvoiceStatus.OVERDUE,
                FeeInvoiceDB.due_date < date.today()
            ).scalar()

            refund_total = session.query(func.coalesce(func.sum(FeeRefundDB.refund_amount), 0)).filter_by(
                tenant_id=tenant_id,
                status=FeeRefundStatus.COMPLETED
            ).scalar()

            scholarship_total = session.query(func.coalesce(func.sum(FeeInvoiceDB.scholarship_amount), 0)).filter_by(
                tenant_id=tenant_id
            ).scalar()

            exp_dec = Decimal(str(expected))
            col_dec = Decimal(str(collected))
            pct = float((col_dec / exp_dec * Decimal("100.00")).quantize(Decimal("0.01"))) if exp_dec > Decimal("0.00") else 0.0

            return {
                "expected_collection": float(exp_dec),
                "collected": float(col_dec),
                "pending": float(Decimal(str(pending))),
                "overdue": float(Decimal(str(overdue))),
                "refund_total": float(Decimal(str(refund_total))),
                "scholarship_total": float(Decimal(str(scholarship_total))),
                "collection_percentage": pct
            }

    def get_daily_collection(self, target_date: Optional[date] = None) -> float:
        tenant_id = TenantContext.get_tenant_id()
        query_date = target_date or date.today()
        with self.uow:
            val = self.uow.session.query(func.coalesce(func.sum(FeePaymentDB.amount), 0)).filter_by(
                tenant_id=tenant_id,
                payment_date=query_date,
                status=FeePaymentStatus.COMPLETED
            ).scalar()
            return float(Decimal(str(val)))

    def get_monthly_collection(self, year: int, month: int) -> float:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            start_d = date(year, month, 1)
            if month == 12:
                end_d = date(year + 1, 1, 1) - timedelta(days=1)
            else:
                end_d = date(year, month + 1, 1) - timedelta(days=1)

            val = self.uow.session.query(func.coalesce(func.sum(FeePaymentDB.amount), 0)).filter(
                FeePaymentDB.tenant_id == tenant_id,
                FeePaymentDB.payment_date >= start_d,
                FeePaymentDB.payment_date <= end_d,
                FeePaymentDB.status == FeePaymentStatus.COMPLETED
            ).scalar()
            return float(Decimal(str(val)))


# ── PARENT PORTAL SERVICE ─────────────────────────────────────────────────────

class ParentPortalService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def get_student_portal_data(self, student_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session

            invoices = session.query(FeeInvoiceDB).filter_by(
                tenant_id=tenant_id,
                student_id=student_id
            ).order_by(FeeInvoiceDB.due_date.asc()).all()

            outstanding_total = sum(Decimal(str(inv.amount_outstanding)) for inv in invoices)

            payments = session.query(FeePaymentDB).filter_by(
                tenant_id=tenant_id,
                student_id=student_id
            ).order_by(FeePaymentDB.payment_date.desc()).all()

            next_due_invoice = session.query(FeeInvoiceDB).filter(
                FeeInvoiceDB.tenant_id == tenant_id,
                FeeInvoiceDB.student_id == student_id,
                FeeInvoiceDB.amount_outstanding > Decimal("0.00"),
                FeeInvoiceDB.status != FeeInvoiceStatus.CANCELLED
            ).order_by(FeeInvoiceDB.due_date.asc()).first()

            return {
                "student_id": student_id,
                "outstanding_fees": float(outstanding_total),
                "next_installment": {
                    "invoice_number": next_due_invoice.invoice_number,
                    "due_date": next_due_invoice.due_date.isoformat(),
                    "amount_due": float(next_due_invoice.amount_outstanding)
                } if next_due_invoice else None,
                "invoice_count": len(invoices),
                "payment_count": len(payments),
                "invoices": [
                    {
                        "id": inv.id,
                        "invoice_number": inv.invoice_number,
                        "due_date": inv.due_date.isoformat(),
                        "total_amount": float(inv.total_amount),
                        "amount_paid": float(inv.amount_paid),
                        "amount_outstanding": float(inv.amount_outstanding),
                        "status": inv.status.value if hasattr(inv.status, "value") else str(inv.status)
                    } for inv in invoices
                ],
                "recent_payments": [
                    {
                        "id": p.id,
                        "payment_number": p.payment_number,
                        "payment_date": p.payment_date.isoformat(),
                        "amount": float(p.amount),
                        "mode": p.payment_mode.value if hasattr(p.payment_mode, "value") else str(p.payment_mode)
                    } for p in payments[:5]
                ]
            }
