"""phase_3_1_academics_structure

Revision ID: f05d221b3540
Revises: e1b14b604db6
Create Date: 2026-08-04 21:07:47.599799

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'f05d221b3540'
down_revision: Union[str, Sequence[str], None] = 'e1b14b604db6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    
    # 1. Create academics_streams
    op.create_table('academics_streams',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('code', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academics_streams_is_deleted'), 'academics_streams', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_streams_tenant_id'), 'academics_streams', ['tenant_id'], unique=False)
    op.create_index('uq_academics_streams_tenant_name', 'academics_streams', ['tenant_id', 'name'], unique=True)
    op.create_index('uq_academics_streams_tenant_code', 'academics_streams', ['tenant_id', 'code'], unique=True)

    # 2. Create academics_houses
    op.create_table('academics_houses',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('color', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academics_houses_is_deleted'), 'academics_houses', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_houses_tenant_id'), 'academics_houses', ['tenant_id'], unique=False)
    op.create_index('uq_academics_houses_tenant_name', 'academics_houses', ['tenant_id', 'name'], unique=True)

    # 3. Refine unique index on academics_classes (Grade level names must be unique per tenant)
    # First, drop the old index/constraint uq_academics_classes_tenant_campus_name
    op.drop_index('uq_academics_classes_tenant_campus_name', table_name='academics_classes')
    # Add new unique index uq_academics_classes_tenant_name
    op.create_index('uq_academics_classes_tenant_name', 'academics_classes', ['tenant_id', 'name'], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    
    # 3. Revert academics_classes unique index
    op.drop_index('uq_academics_classes_tenant_name', table_name='academics_classes')
    op.create_index('uq_academics_classes_tenant_campus_name', 'academics_classes', ['tenant_id', 'campus_id', 'name'], unique=True)

    # 2. Revert academics_houses
    op.drop_index('uq_academics_houses_tenant_name', table_name='academics_houses')
    op.drop_index(op.f('ix_academics_houses_tenant_id'), table_name='academics_houses')
    op.drop_index(op.f('ix_academics_houses_is_deleted'), table_name='academics_houses')
    op.drop_table('academics_houses')

    # 1. Revert academics_streams
    op.drop_index('uq_academics_streams_tenant_code', table_name='academics_streams')
    op.drop_index('uq_academics_streams_tenant_name', table_name='academics_streams')
    op.drop_index(op.f('ix_academics_streams_tenant_id'), table_name='academics_streams')
    op.drop_index(op.f('ix_academics_streams_is_deleted'), table_name='academics_streams')
    op.drop_table('academics_streams')
