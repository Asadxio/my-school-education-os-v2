"""
tests/test_policies_engine.py
Milestone 7 — Policies Engine automated test suite
"""
import pytest
from datetime import datetime, UTC
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.shared.events.outbox import Base, OutboxMessage
from src.domain.academics.infrastructure.models import (
    AcademicYearDB, GradingScaleDB, GradingScaleRuleDB,
    PromotionPolicyDB, AttendancePolicyDB
)
from src.domain.academics.application.schemas import (
    GradingScaleCreate, GradingScaleUpdate,
    GradingScaleRuleCreate, GradingScaleRuleUpdate,
    PromotionPolicyCreate, PromotionPolicyUpdate,
    AttendancePolicyCreate, AttendancePolicyUpdate
)
from src.domain.academics.application.services import (
    GradingScaleService, PromotionPolicyService, AttendancePolicyService
)
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext, UserContext


@pytest.fixture(scope="module")
def engine():
    e = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(e)
    return e


@pytest.fixture(scope="function")
def session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    Session = sessionmaker(bind=connection)
    s = Session()
    yield s
    s.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(autouse=True)
def set_tenant():
    t_token = TenantContext.set_tenant_id("tenant-policy-001")
    u_token = UserContext.set_user_id("user-policy-admin")
    yield
    TenantContext.reset_tenant_id(t_token)
    UserContext.reset_user_id(u_token)


@pytest.fixture
def academic_year(session):
    now = datetime.now(UTC).replace(tzinfo=None)
    yr = AcademicYearDB(
        id="year-policy-2026", tenant_id="tenant-policy-001", name="2026-27",
        start_date=datetime(2026, 4, 1), end_date=datetime(2027, 3, 31),
        is_active=True, status="ACTIVE",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1,
    )
    session.add(yr)
    session.flush()
    return yr


@pytest.fixture
def uow(session):
    class _UOW(UnitOfWork):
        def __init__(self):
            self.session = session
        def __enter__(self):
            return self
        def __exit__(self, *a):
            pass
        def commit(self):
            session.flush()
        def rollback(self):
            pass
    return _UOW()


# ── TC-M7-01: Grading Scale CRUD ─────────────────────────────────────────────

def test_grading_scale_crud(session, uow, academic_year):
    svc = GradingScaleService(uow)
    dto = GradingScaleCreate(
        academic_year_id="year-policy-2026",
        name="Standard K-12 Scale",
        description="Core K-12 letter grading scale rules."
    )
    result = svc.create(dto)
    assert result.name == "Standard K-12 Scale"
    assert result.description == "Core K-12 letter grading scale rules."

    # Get
    fetched = svc.get(result.id)
    assert fetched.name == "Standard K-12 Scale"

    # Update
    updated = svc.update(result.id, GradingScaleUpdate(name="Updated Scale Name"))
    assert updated.name == "Updated Scale Name"

    # List
    scales = svc.list()
    assert len(scales) == 1

    # Delete
    svc.delete(result.id)
    with pytest.raises(ValueError, match="not found"):
        svc.get(result.id)


# ── TC-M7-02: Grading Scale Rules CRUD & Validation ──────────────────────────

def test_grading_scale_rules_crud_and_overlap(session, uow, academic_year):
    svc = GradingScaleService(uow)
    scale = svc.create(GradingScaleCreate(
        academic_year_id="year-policy-2026",
        name="Scale For Rules"
    ))

    # Add Passing Rule A (90.0 - 100.0)
    rule_a = svc.add_rule(GradingScaleRuleCreate(
        grading_scale_id=scale.id,
        grade_letter="A",
        min_score=90.0,
        max_score=100.0,
        grade_point=4.0,
        is_passing=True
    ))
    assert rule_a.grade_letter == "A"

    # Add Non-overlapping Rule B (80.0 - 89.9)
    rule_b = svc.add_rule(GradingScaleRuleCreate(
        grading_scale_id=scale.id,
        grade_letter="B",
        min_score=80.0,
        max_score=89.9,
        grade_point=3.0,
        is_passing=True
    ))
    assert rule_b.grade_letter == "B"

    # Attempt Overlapping Rule C (85.0 - 95.0) — Must throw ValueError
    with pytest.raises(ValueError, match="overlapping boundaries"):
        svc.add_rule(GradingScaleRuleCreate(
            grading_scale_id=scale.id,
            grade_letter="C",
            min_score=85.0,
            max_score=95.0,
            grade_point=2.5,
            is_passing=True
        ))

    # List Rules
    rules = svc.get_rules(scale.id)
    assert len(rules) == 2
    assert rules[0].grade_letter == "A"  # Sorted by min_score desc
    assert rules[1].grade_letter == "B"

    # Update Rule B to C (change letter and points, no overlap change)
    updated_b = svc.update_rule(rule_b.id, GradingScaleRuleUpdate(
        grade_letter="B+",
        grade_point=3.5
    ))
    assert updated_b.grade_letter == "B+"
    assert updated_b.grade_point == 3.5

    # Update Rule B+ to overlap A — Must fail
    with pytest.raises(ValueError, match="overlapping boundaries"):
        svc.update_rule(rule_b.id, GradingScaleRuleUpdate(
            min_score=85.0,
            max_score=95.0
        ))

    # Delete Rule
    svc.delete_rule(rule_a.id)
    rules_after = svc.get_rules(scale.id)
    assert len(rules_after) == 1


# ── TC-M7-03: Promotion Policy CRUD ──────────────────────────────────────────

def test_promotion_policy_crud(session, uow, academic_year):
    svc = PromotionPolicyService(uow)
    dto = PromotionPolicyCreate(
        academic_year_id="year-policy-2026",
        name="Standard Promotion Policy",
        min_cgpa=2.0,
        min_attendance_percentage=75.0,
        max_failed_subjects=2
    )
    result = svc.create(dto)
    assert result.name == "Standard Promotion Policy"
    assert result.min_cgpa == 2.0
    assert result.min_attendance_percentage == 75.0
    assert result.max_failed_subjects == 2

    # Get
    fetched = svc.get(result.id)
    assert fetched.name == "Standard Promotion Policy"

    # Update
    updated = svc.update(result.id, PromotionPolicyUpdate(
        name="Harder Promotion Policy",
        min_cgpa=2.5,
        min_attendance_percentage=80.0
    ))
    assert updated.name == "Harder Promotion Policy"
    assert updated.min_cgpa == 2.5
    assert updated.min_attendance_percentage == 80.0

    # List
    policies = svc.list()
    assert len(policies) == 1

    # Delete
    svc.delete(result.id)
    with pytest.raises(ValueError, match="not found"):
        svc.get(result.id)


# ── TC-M7-04: Attendance Policy CRUD ─────────────────────────────────────────

def test_attendance_policy_crud(session, uow, academic_year):
    svc = AttendancePolicyService(uow)
    dto = AttendancePolicyCreate(
        academic_year_id="year-policy-2026",
        name="K-12 Attendance Compliance",
        minimum_attendance_percent=75.0,
        warn_attendance_percent=80.0,
        allow_medical_leaves=True
    )
    result = svc.create(dto)
    assert result.name == "K-12 Attendance Compliance"
    assert result.minimum_attendance_percent == 75.0
    assert result.warn_attendance_percent == 80.0
    assert result.allow_medical_leaves is True

    # Get
    fetched = svc.get(result.id)
    assert fetched.name == "K-12 Attendance Compliance"

    # Update
    updated = svc.update(result.id, AttendancePolicyUpdate(
        name="Higher Attendance Requirement",
        minimum_attendance_percent=85.0
    ))
    assert updated.name == "Higher Attendance Requirement"
    assert updated.minimum_attendance_percent == 85.0

    # List
    policies = svc.list()
    assert len(policies) == 1

    # Delete
    svc.delete(result.id)
    with pytest.raises(ValueError, match="not found"):
        svc.get(result.id)


# ── TC-M7-05: Tenant Isolation for Policies ─────────────────────────────────

def test_policies_tenant_isolation(session, uow, academic_year):
    gs_svc = GradingScaleService(uow)
    scale = gs_svc.create(GradingScaleCreate(
        academic_year_id="year-policy-2026",
        name="Tenant A Scale"
    ))

    # Switch tenant
    TenantContext.set_tenant_id("tenant-policy-999")
    with pytest.raises(ValueError, match="not found"):
        gs_svc.get(scale.id)


# ── TC-M7-06: Outbox Events Emission ──────────────────────────────────────────

def test_policies_outbox_events(session, uow, academic_year):
    gs_svc = GradingScaleService(uow)
    before = session.query(OutboxMessage).count()

    scale = gs_svc.create(GradingScaleCreate(
        academic_year_id="year-policy-2026",
        name="Outbox Scale Test"
    ))

    after = session.query(OutboxMessage).count()
    assert after - before == 1

    msg = session.query(OutboxMessage).filter_by(event_type="GradingScaleCreated").first()
    assert msg is not None
    assert msg.payload["payload"]["tenant_id"] == "tenant-policy-001"
    assert msg.payload["payload"]["name"] == "Outbox Scale Test"
