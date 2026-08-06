"""phase_3_1_m7_hardening_policies

Revision ID: ea73f8a9a208
Revises: ef68c0ea45d4
Create Date: 2026-08-04

M7 Hardening Pass — additive schema changes to policies:
  GradingScaleDB     : +status, +effective_from, +effective_to
  PromotionPolicyDB  : +status, +effective_from, +effective_to
  AttendancePolicyDB : +status, +effective_from, +effective_to
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'ea73f8a9a208'
down_revision: Union[str, Sequence[str], None] = 'ef68c0ea45d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. academics_grading_scales
    op.execute("ALTER TABLE academics_grading_scales ADD COLUMN status VARCHAR NOT NULL DEFAULT 'DRAFT'")
    op.execute("ALTER TABLE academics_grading_scales ADD COLUMN effective_from DATETIME")
    op.execute("ALTER TABLE academics_grading_scales ADD COLUMN effective_to DATETIME")
    op.create_index('ix_gs_status', 'academics_grading_scales', ['tenant_id', 'status'])

    # 2. academics_promotion_policies
    op.execute("ALTER TABLE academics_promotion_policies ADD COLUMN status VARCHAR NOT NULL DEFAULT 'DRAFT'")
    op.execute("ALTER TABLE academics_promotion_policies ADD COLUMN effective_from DATETIME")
    op.execute("ALTER TABLE academics_promotion_policies ADD COLUMN effective_to DATETIME")
    op.create_index('ix_pp_status', 'academics_promotion_policies', ['tenant_id', 'status'])

    # 3. academics_attendance_policies
    op.execute("ALTER TABLE academics_attendance_policies ADD COLUMN status VARCHAR NOT NULL DEFAULT 'DRAFT'")
    op.execute("ALTER TABLE academics_attendance_policies ADD COLUMN effective_from DATETIME")
    op.execute("ALTER TABLE academics_attendance_policies ADD COLUMN effective_to DATETIME")
    op.create_index('ix_ap_status', 'academics_attendance_policies', ['tenant_id', 'status'])


def downgrade() -> None:
    from sqlalchemy import text
    conn = op.get_bind()
    if conn.dialect.name == 'sqlite':
        # Drop columns via recreate since SQLite doesn't support DROP COLUMN easily in older versions/configurations
        # Drop academics_grading_scales columns
        conn.execute(text("""
            CREATE TABLE _gs_tmp AS
            SELECT id, academic_year_id, name, description,
                   tenant_id, created_at, updated_at, created_by, updated_by,
                   deleted_at, deleted_by, is_deleted, version
            FROM academics_grading_scales
        """))
        conn.execute(text("DROP TABLE academics_grading_scales"))
        conn.execute(text("ALTER TABLE _gs_tmp RENAME TO academics_grading_scales"))

        # Drop academics_promotion_policies columns
        conn.execute(text("""
            CREATE TABLE _pp_tmp AS
            SELECT id, academic_year_id, name, min_cgpa, min_attendance_percentage, max_failed_subjects,
                   tenant_id, created_at, updated_at, created_by, updated_by,
                   deleted_at, deleted_by, is_deleted, version
            FROM academics_promotion_policies
        """))
        conn.execute(text("DROP TABLE academics_promotion_policies"))
        conn.execute(text("ALTER TABLE _pp_tmp RENAME TO academics_promotion_policies"))

        # Drop academics_attendance_policies columns
        conn.execute(text("""
            CREATE TABLE _ap_tmp AS
            SELECT id, academic_year_id, name, minimum_attendance_percent, warn_attendance_percent, allow_medical_leaves,
                   tenant_id, created_at, updated_at, created_by, updated_by,
                   deleted_at, deleted_by, is_deleted, version
            FROM academics_attendance_policies
        """))
        conn.execute(text("DROP TABLE academics_attendance_policies"))
        conn.execute(text("ALTER TABLE _ap_tmp RENAME TO academics_attendance_policies"))
    else:
        op.execute("DROP INDEX IF EXISTS ix_ap_status")
        op.execute("ALTER TABLE academics_attendance_policies DROP COLUMN effective_to")
        op.execute("ALTER TABLE academics_attendance_policies DROP COLUMN effective_from")
        op.execute("ALTER TABLE academics_attendance_policies DROP COLUMN status")

        op.execute("DROP INDEX IF EXISTS ix_pp_status")
        op.execute("ALTER TABLE academics_promotion_policies DROP COLUMN effective_to")
        op.execute("ALTER TABLE academics_promotion_policies DROP COLUMN effective_from")
        op.execute("ALTER TABLE academics_promotion_policies DROP COLUMN status")

        op.execute("DROP INDEX IF EXISTS ix_gs_status")
        op.execute("ALTER TABLE academics_grading_scales DROP COLUMN effective_to")
        op.execute("ALTER TABLE academics_grading_scales DROP COLUMN effective_from")
        op.execute("ALTER TABLE academics_grading_scales DROP COLUMN status")
