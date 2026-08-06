"""phase_3_1_m5_hardening_teacher_assignment

Revision ID: c7f3a8b2d091
Revises: 3e8b92f1a047
Create Date: 2026-08-04

M5 Hardening Pass — additive schema changes only (no tables dropped):
  ClassTeacherAssignmentDB   : +effective_from, +effective_to
  SubjectTeacherAssignmentDB : +effective_from, +effective_to, +is_substitute, +substitute_for_id
  TeacherWorkloadDB          : +workload_category
  TeacherAvailabilityDB      : +recurrence_type, +availability_type

Implementation note:
  Uses raw op.execute() for SQLite compatibility — batch_alter_table triggers FK
  reflection against tables not in the test schema (hr_employees). Raw ALTER TABLE
  ADD COLUMN avoids reflection entirely and is safe for additive-only changes.
  PostgreSQL deployments use the same ALTER TABLE ADD COLUMN syntax natively.
"""

from typing import Sequence, Union
from alembic import op

revision: str = 'c7f3a8b2d091'
down_revision: Union[str, Sequence[str], None] = '3e8b92f1a047'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── ClassTeacherAssignmentDB ─────────────────────────────────────────────
    op.execute("ALTER TABLE academics_class_teacher_assignments ADD COLUMN effective_from DATETIME")
    op.execute("ALTER TABLE academics_class_teacher_assignments ADD COLUMN effective_to   DATETIME")

    # ── SubjectTeacherAssignmentDB ───────────────────────────────────────────
    op.execute("ALTER TABLE academics_subject_teacher_assignments ADD COLUMN effective_from    DATETIME")
    op.execute("ALTER TABLE academics_subject_teacher_assignments ADD COLUMN effective_to      DATETIME")
    op.execute("ALTER TABLE academics_subject_teacher_assignments ADD COLUMN is_substitute     BOOLEAN NOT NULL DEFAULT 0")
    op.execute("ALTER TABLE academics_subject_teacher_assignments ADD COLUMN substitute_for_id VARCHAR")

    # ── TeacherWorkloadDB ────────────────────────────────────────────────────
    # Unique constraint change: (tenant, teacher, year) → (tenant, teacher, year, category)
    # SQLite: named constraints are unenforced; the model-level UniqueConstraint
    #         is the definitive source. PostgreSQL production deployments will apply
    #         a separate constraint migration during the production hardening sprint.
    op.execute("ALTER TABLE academics_teacher_workloads ADD COLUMN workload_category VARCHAR NOT NULL DEFAULT 'TEACHING_PERIODS'")

    # ── TeacherAvailabilityDB ────────────────────────────────────────────────
    op.execute("ALTER TABLE academics_teacher_availability ADD COLUMN recurrence_type   VARCHAR NOT NULL DEFAULT 'ONE_TIME'")
    op.execute("ALTER TABLE academics_teacher_availability ADD COLUMN availability_type VARCHAR NOT NULL DEFAULT 'SLOT'")


def downgrade() -> None:
    # SQLite does not support DROP COLUMN natively (added in SQLite 3.35.0 / 2021).
    # For SQLite test DB we use a workaround: recreate each table without the new columns.
    # PostgreSQL production: standard ALTER TABLE DROP COLUMN.
    conn = op.get_bind()
    dialect = conn.dialect.name

    if dialect == 'sqlite':
        _sqlite_drop_columns(conn)
    else:
        # PostgreSQL / standard SQL
        op.execute("ALTER TABLE academics_teacher_availability    DROP COLUMN availability_type")
        op.execute("ALTER TABLE academics_teacher_availability    DROP COLUMN recurrence_type")
        op.execute("ALTER TABLE academics_teacher_workloads       DROP COLUMN workload_category")
        op.execute("ALTER TABLE academics_subject_teacher_assignments DROP COLUMN substitute_for_id")
        op.execute("ALTER TABLE academics_subject_teacher_assignments DROP COLUMN is_substitute")
        op.execute("ALTER TABLE academics_subject_teacher_assignments DROP COLUMN effective_to")
        op.execute("ALTER TABLE academics_subject_teacher_assignments DROP COLUMN effective_from")
        op.execute("ALTER TABLE academics_class_teacher_assignments  DROP COLUMN effective_to")
        op.execute("ALTER TABLE academics_class_teacher_assignments  DROP COLUMN effective_from")


def _sqlite_drop_columns(conn) -> None:
    """SQLite-compatible column removal via table rebuild (SQLAlchemy 2.0 text() required)."""
    from sqlalchemy import text

    # academics_teacher_availability: remove recurrence_type, availability_type
    conn.execute(text("""
        CREATE TABLE _avail_tmp AS
        SELECT id, teacher_id, academic_year_id, day_of_week, period_number,
               availability_status, reason,
               tenant_id, created_at, updated_at, created_by, updated_by,
               deleted_at, deleted_by, is_deleted, version
        FROM academics_teacher_availability
    """))
    conn.execute(text("DROP TABLE academics_teacher_availability"))
    conn.execute(text("ALTER TABLE _avail_tmp RENAME TO academics_teacher_availability"))

    # academics_teacher_workloads: remove workload_category
    conn.execute(text("""
        CREATE TABLE _wl_tmp AS
        SELECT id, teacher_id, academic_year_id,
               total_periods_per_week, max_weekly_periods,
               tenant_id, created_at, updated_at, created_by, updated_by,
               deleted_at, deleted_by, is_deleted, version
        FROM academics_teacher_workloads
    """))
    conn.execute(text("DROP TABLE academics_teacher_workloads"))
    conn.execute(text("ALTER TABLE _wl_tmp RENAME TO academics_teacher_workloads"))

    # academics_subject_teacher_assignments: remove 4 hardening columns
    conn.execute(text("""
        CREATE TABLE _sta_tmp AS
        SELECT id, teacher_id, section_subject_id, academic_year_id,
               day_of_week, period_number, status, assigned_on, relieved_on, notes,
               tenant_id, created_at, updated_at, created_by, updated_by,
               deleted_at, deleted_by, is_deleted, version
        FROM academics_subject_teacher_assignments
    """))
    conn.execute(text("DROP TABLE academics_subject_teacher_assignments"))
    conn.execute(text("ALTER TABLE _sta_tmp RENAME TO academics_subject_teacher_assignments"))

    # academics_class_teacher_assignments: remove effective_from, effective_to
    conn.execute(text("""
        CREATE TABLE _cta_tmp AS
        SELECT id, teacher_id, section_id, academic_year_id, class_id,
               status, assigned_on, relieved_on, notes,
               tenant_id, created_at, updated_at, created_by, updated_by,
               deleted_at, deleted_by, is_deleted, version
        FROM academics_class_teacher_assignments
    """))
    conn.execute(text("DROP TABLE academics_class_teacher_assignments"))
    conn.execute(text("ALTER TABLE _cta_tmp RENAME TO academics_class_teacher_assignments"))

