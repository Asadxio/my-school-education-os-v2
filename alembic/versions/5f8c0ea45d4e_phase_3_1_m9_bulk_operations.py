"""phase_3_1_m9_bulk_operations

Revision ID: 5f8c0ea45d4e
Revises: f8c0ea45d4e9
Create Date: 2026-08-04

Milestone 9 — Bulk Operations Engine
  NEW: academic_bulk_jobs
  NEW: academic_bulk_job_items
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '5f8c0ea45d4e'
down_revision: Union[str, Sequence[str], None] = 'f8c0ea45d4e9'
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
    # 1. academic_bulk_jobs
    op.create_table(
        'academic_bulk_jobs',
        sa.Column('id',                sa.String(), primary_key=True),
        sa.Column('operation_type',    sa.String(), nullable=False),
        sa.Column('total_records',     sa.Integer(), nullable=False, server_default='0'),
        sa.Column('processed_records', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('failed_records',    sa.Integer(), nullable=False, server_default='0'),
        sa.Column('skipped_records',   sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status',            sa.String(), nullable=False, server_default='QUEUED'),
        sa.Column('started_at',        sa.DateTime(), nullable=True),
        sa.Column('completed_at',      sa.DateTime(), nullable=True),
        sa.Column('duration_ms',       sa.Integer(), nullable=True),
        sa.Column('error_message',     sa.String(), nullable=True),
        sa.Column('concurrency_key',   sa.String(), nullable=True),
        sa.Column('idempotency_key',   sa.String(), nullable=True),
        sa.Column('payload_data',      sa.JSON(), nullable=True),
        sa.Column('response_cache',    sa.JSON(), nullable=True),
        *_audit_cols(),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'idempotency_key', name='uq_bulk_job_idempotency'),
    )
    op.create_index('ix_bj_tenant_concurrency', 'academic_bulk_jobs', ['tenant_id', 'concurrency_key'])
    op.create_index('ix_bj_tenant_status',      'academic_bulk_jobs', ['tenant_id', 'status'])
    op.create_index('ix_bj_tenant_idempotency', 'academic_bulk_jobs', ['tenant_id', 'idempotency_key'])

    # 2. academic_bulk_job_items
    op.create_table(
        'academic_bulk_job_items',
        sa.Column('id',             sa.String(), primary_key=True),
        sa.Column('job_id',         sa.String(), nullable=False),
        sa.Column('record_key',     sa.String(), nullable=False),
        sa.Column('status',         sa.String(), nullable=False, server_default='QUEUED'),
        sa.Column('record_payload', sa.JSON(), nullable=True),
        sa.Column('error_message',  sa.String(), nullable=True),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['job_id'], ['academic_bulk_jobs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'job_id', 'record_key', name='uq_bulk_job_item_key'),
    )
    op.create_index('ix_bji_tenant_job', 'academic_bulk_job_items', ['tenant_id', 'job_id'])
    op.create_index('ix_bji_tenant_key', 'academic_bulk_job_items', ['tenant_id', 'job_id', 'record_key'])


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_bji_tenant_key")
    op.execute("DROP INDEX IF EXISTS ix_bji_tenant_job")
    op.drop_table('academic_bulk_job_items')

    op.execute("DROP INDEX IF EXISTS ix_bj_tenant_idempotency")
    op.execute("DROP INDEX IF EXISTS ix_bj_tenant_status")
    op.execute("DROP INDEX IF EXISTS ix_bj_tenant_concurrency")
    op.drop_table('academic_bulk_jobs')
