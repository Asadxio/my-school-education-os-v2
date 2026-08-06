"""phase_3_1_m10_archival_engine

Revision ID: 2b8f6c1234ea
Revises: 5f8c0ea45d4e
Create Date: 2026-08-04

Milestone 10 — Archival & Purging Engine (Hardened)
  NEW: academic_archived_records
  NEW: academic_retention_policies
  NEW: academic_purge_requests
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '2b8f6c1234ea'
down_revision: Union[str, Sequence[str], None] = '5f8c0ea45d4e'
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
    # 1. academic_archived_records
    op.create_table(
        'academic_archived_records',
        sa.Column('id',                   sa.String(), primary_key=True),
        sa.Column('entity_type',          sa.String(), nullable=False),
        sa.Column('entity_id',            sa.String(), nullable=False),
        sa.Column('original_data',        sa.JSON(), nullable=False),
        sa.Column('archived_at',          sa.DateTime(), nullable=False),
        sa.Column('archived_by',          sa.String(), nullable=False),
        sa.Column('retention_expires_at', sa.DateTime(), nullable=True),
        sa.Column('legal_hold',           sa.Boolean(), nullable=False, server_default='0'),
        
        # Hardened ledger integrity and legal hold fields (Item 1 / Item 6)
        sa.Column('archive_reason',        sa.String(), nullable=True),
        sa.Column('archive_source',        sa.String(), nullable=True),
        sa.Column('archive_version',       sa.Integer(), nullable=False, server_default='1'),
        sa.Column('checksum',              sa.String(), nullable=True),
        sa.Column('schema_version',        sa.String(), nullable=True),
        sa.Column('legal_hold_reason',     sa.String(), nullable=True),
        sa.Column('legal_hold_expires_at', sa.DateTime(), nullable=True),
        sa.Column('legal_hold_created_by', sa.String(), nullable=True),
        sa.Column('legal_hold_approved_by', sa.String(), nullable=True),
        sa.Column('legal_hold_notes',       sa.String(), nullable=True),
        *_audit_cols(),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'entity_type', 'entity_id', name='uq_archived_record'),
    )
    op.create_index('ix_ar_tenant_entity', 'academic_archived_records', ['tenant_id', 'entity_type', 'entity_id'])

    # 2. academic_retention_policies
    op.create_table(
        'academic_retention_policies',
        sa.Column('id',              sa.String(), primary_key=True),
        sa.Column('resource_type',    sa.String(), nullable=False),
        
        # Hardened retention granularity fields (Item 5)
        sa.Column('retention_unit',  sa.String(), nullable=False, server_default='YEARS'),
        sa.Column('retention_value', sa.Integer(), nullable=False, server_default='7'),
        
        sa.Column('is_active',       sa.Boolean(), nullable=False, server_default='1'),
        *_audit_cols(),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'resource_type', name='uq_retention_policy_resource'),
    )
    op.create_index('ix_rp_tenant_resource', 'academic_retention_policies', ['tenant_id', 'resource_type'])

    # 3. academic_purge_requests (Item 3)
    op.create_table(
        'academic_purge_requests',
        sa.Column('id',               sa.String(), primary_key=True),
        sa.Column('entity_type',      sa.String(), nullable=False),
        sa.Column('entity_id',        sa.String(), nullable=False),
        sa.Column('status',           sa.String(), nullable=False, server_default='PENDING'),
        sa.Column('reason',           sa.String(), nullable=False),
        sa.Column('operator_id',      sa.String(), nullable=False),
        sa.Column('approved_by',      sa.String(), nullable=True),
        sa.Column('approved_at',      sa.DateTime(), nullable=True),
        sa.Column('execution_job_id', sa.String(), nullable=True),
        *_audit_cols(),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_pr_tenant_entity', 'academic_purge_requests', ['tenant_id', 'entity_type', 'entity_id'])


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_pr_tenant_entity")
    op.drop_table('academic_purge_requests')

    op.execute("DROP INDEX IF EXISTS ix_rp_tenant_resource")
    op.drop_table('academic_retention_policies')

    op.execute("DROP INDEX IF EXISTS ix_ar_tenant_entity")
    op.drop_table('academic_archived_records')
