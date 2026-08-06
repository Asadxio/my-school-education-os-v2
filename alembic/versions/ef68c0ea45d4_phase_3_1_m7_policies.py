"""phase_3_1_m7_policies

Revision ID: ef68c0ea45d4
Revises: e5f1a9d4c208
Create Date: 2026-08-04

Milestone 7 — Policies Engine
  NEW: academics_grading_scales
  NEW: academics_grading_scale_rules
  NEW: academics_promotion_policies
  NEW: academics_attendance_policies
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'ef68c0ea45d4'
down_revision: Union[str, Sequence[str], None] = 'e5f1a9d4c208'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _audit_cols():
    return [
        sa.Column('tenant_id',   sa.String(), nullable=False, index=True),
        sa.Column('created_at',  sa.DateTime(), nullable=False),
        sa.Column('updated_at',  sa.DateTime(), nullable=False),
        sa.Column('created_by',  sa.String(), nullable=False),
        sa.Column('updated_by',  sa.String(), nullable=False),
        sa.Column('deleted_at',  sa.DateTime(), nullable=True),
        sa.Column('deleted_by',  sa.String(), nullable=True),
        sa.Column('is_deleted',  sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version',     sa.Integer(), nullable=False, server_default='1'),
    ]


def upgrade() -> None:
    # ── academics_grading_scales ─────────────────────────────────────────────
    op.create_table(
        'academics_grading_scales',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('name',             sa.String(), nullable=False),
        sa.Column('description',      sa.String(), nullable=True),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'academic_year_id', 'name', name='uq_grading_scale_year_name'),
    )
    op.create_index('ix_gs_tenant_year', 'academics_grading_scales', ['tenant_id', 'academic_year_id'])

    # ── academics_grading_scale_rules ────────────────────────────────────────
    op.create_table(
        'academics_grading_scale_rules',
        sa.Column('id',               sa.String(), primary_key=True),
        sa.Column('grading_scale_id', sa.String(), nullable=False),
        sa.Column('grade_letter',     sa.String(), nullable=False),
        sa.Column('min_score',        sa.Float(), nullable=False),
        sa.Column('max_score',        sa.Float(), nullable=False),
        sa.Column('grade_point',      sa.Float(), nullable=False),
        sa.Column('is_passing',       sa.Boolean(), nullable=False, server_default='1'),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['grading_scale_id'], ['academics_grading_scales.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'grading_scale_id', 'grade_letter', name='uq_grading_scale_rule_letter'),
    )
    op.create_index('ix_gsr_tenant_scale', 'academics_grading_scale_rules', ['tenant_id', 'grading_scale_id'])

    # ── academics_promotion_policies ──────────────────────────────────────────
    op.create_table(
        'academics_promotion_policies',
        sa.Column('id',                        sa.String(), primary_key=True),
        sa.Column('academic_year_id',          sa.String(), nullable=False),
        sa.Column('name',                      sa.String(), nullable=False),
        sa.Column('min_cgpa',                  sa.Float(), nullable=True),
        sa.Column('min_attendance_percentage', sa.Float(), nullable=True),
        sa.Column('max_failed_subjects',       sa.Integer(), nullable=True),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'academic_year_id', 'name', name='uq_promotion_policy_year_name'),
    )
    op.create_index('ix_pp_tenant_year', 'academics_promotion_policies', ['tenant_id', 'academic_year_id'])

    # ── academics_attendance_policies ─────────────────────────────────────────
    op.create_table(
        'academics_attendance_policies',
        sa.Column('id',                         sa.String(), primary_key=True),
        sa.Column('academic_year_id',           sa.String(), nullable=False),
        sa.Column('name',                       sa.String(), nullable=False),
        sa.Column('minimum_attendance_percent', sa.Float(), nullable=False),
        sa.Column('warn_attendance_percent',    sa.Float(), nullable=True),
        sa.Column('allow_medical_leaves',       sa.Boolean(), nullable=False, server_default='1'),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'academic_year_id', 'name', name='uq_attendance_policy_year_name'),
    )
    op.create_index('ix_ap_tenant_year', 'academics_attendance_policies', ['tenant_id', 'academic_year_id'])


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_ap_tenant_year")
    op.drop_table('academics_attendance_policies')

    op.execute("DROP INDEX IF EXISTS ix_pp_tenant_year")
    op.drop_table('academics_promotion_policies')

    op.execute("DROP INDEX IF EXISTS ix_gsr_tenant_scale")
    op.drop_table('academics_grading_scale_rules')

    op.execute("DROP INDEX IF EXISTS ix_gs_tenant_year")
    op.drop_table('academics_grading_scales')
