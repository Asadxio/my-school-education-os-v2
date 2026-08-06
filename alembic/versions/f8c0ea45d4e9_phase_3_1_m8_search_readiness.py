"""phase_3_1_m8_search_readiness

Revision ID: f8c0ea45d4e9
Revises: ea73f8a9a208
Create Date: 2026-08-04

Milestone 8 — Search & Analytics readiness indexes:
  GradingScaleDB     : +ix_gs_name
  PromotionPolicyDB  : +ix_pp_name
  AttendancePolicyDB : +ix_ap_name
"""

from typing import Sequence, Union
from alembic import op

revision: str = 'f8c0ea45d4e9'
down_revision: Union[str, Sequence[str], None] = 'ea73f8a9a208'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index('ix_gs_name', 'academics_grading_scales', ['tenant_id', 'name'])
    op.create_index('ix_pp_name', 'academics_promotion_policies', ['tenant_id', 'name'])
    op.create_index('ix_ap_name', 'academics_attendance_policies', ['tenant_id', 'name'])


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_ap_name")
    op.execute("DROP INDEX IF EXISTS ix_pp_name")
    op.execute("DROP INDEX IF EXISTS ix_gs_name")
