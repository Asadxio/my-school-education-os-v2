"""update_hostel_tables

Revision ID: 2604418c8698
Revises: a80f7f7052b1
Create Date: 2026-07-30 00:29:57.934261

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '2604418c8698'
down_revision: Union[str, Sequence[str], None] = 'a80f7f7052b1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create hostel_buildings table first
    op.create_table(
        'hostel_buildings',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('building_code', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('gender_type', sa.String(length=10), nullable=False),
        sa.Column('total_floors', sa.Integer(), nullable=True, server_default='1'),
        sa.Column('total_capacity', sa.Integer(), nullable=False),
        sa.Column('warden_id', sa.String(), nullable=True),
        sa.Column('opening_date', sa.Date(), nullable=True),
        sa.Column('emergency_contact', sa.String(length=200), nullable=True),
        sa.Column('fire_safety_cert_expiry', sa.Date(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True, server_default='true'),
        sa.Column('tenant_id', sa.String(), nullable=False, server_default='default'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('building_code')
    )
    
    # Create Index on tenant_id
    op.create_index('ix_hostel_buildings_tenant_id', 'hostel_buildings', ['tenant_id'], unique=False)

    # 2. Create Enums
    roomcategory_enum = postgresql.ENUM('SINGLE', 'DOUBLE', 'TRIPLE', 'DORMITORY', name='roomcategory', create_type=False)
    maintenancestatus_enum = postgresql.ENUM('OPERATIONAL', 'UNDER_MAINTENANCE', 'CLOSED', name='maintenancestatus', create_type=False)
    bedstatus_enum = postgresql.ENUM('AVAILABLE', 'OCCUPIED', 'RESERVED', 'MAINTENANCE', name='bedstatus', create_type=False)
    allocationstatus_enum = postgresql.ENUM('ACTIVE', 'TRANSFERRED', 'VACATED', 'CANCELLED', name='allocationstatus', create_type=False)
    
    try:
        roomcategory_enum.create(op.get_bind(), checkfirst=True)
        maintenancestatus_enum.create(op.get_bind(), checkfirst=True)
        bedstatus_enum.create(op.get_bind(), checkfirst=True)
        allocationstatus_enum.create(op.get_bind(), checkfirst=True)
    except Exception:
        pass

    # 3. Update hostel_rooms table
    with op.batch_alter_table('hostel_rooms', schema=None) as batch_op:
        batch_op.add_column(sa.Column('building_id', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('floor', sa.Integer(), nullable=True, server_default='1'))
        batch_op.add_column(sa.Column('room_category', sa.Enum('SINGLE', 'DOUBLE', 'TRIPLE', 'DORMITORY', name='roomcategory'), nullable=True))
        batch_op.add_column(sa.Column('occupancy_limit', sa.Integer(), nullable=True, server_default='2'))
        batch_op.add_column(sa.Column('current_occupancy', sa.Integer(), nullable=True, server_default='0'))
        batch_op.add_column(sa.Column('maintenance_status', sa.Enum('OPERATIONAL', 'UNDER_MAINTENANCE', 'CLOSED', name='maintenancestatus'), nullable=True))
        batch_op.add_column(sa.Column('accessibility_enabled', sa.Boolean(), nullable=True, server_default='false'))
        batch_op.add_column(sa.Column('has_attached_bathroom', sa.Boolean(), nullable=True, server_default='false'))
        batch_op.add_column(sa.Column('has_ac', sa.Boolean(), nullable=True, server_default='false'))
        batch_op.add_column(sa.Column('monthly_fee', sa.Numeric(10, 2), nullable=True, server_default='0.00'))
        batch_op.add_column(sa.Column('is_active', sa.Boolean(), nullable=True, server_default='true'))
        batch_op.drop_column('capacity')
        
        # Add foreign key constraint
        batch_op.create_foreign_key('fk_hostel_rooms_building_id', 'hostel_buildings', ['building_id'], ['id'])

    # 4. Update hostel_beds table
    with op.batch_alter_table('hostel_beds', schema=None) as batch_op:
        batch_op.add_column(sa.Column('status', sa.Enum('AVAILABLE', 'OCCUPIED', 'RESERVED', 'MAINTENANCE', name='bedstatus'), nullable=True))
        batch_op.add_column(sa.Column('is_active', sa.Boolean(), nullable=True, server_default='true'))
        try:
            batch_op.drop_column('is_occupied')
        except Exception:
            pass

    # 5. Update hostel_messes table
    with op.batch_alter_table('hostel_messes', schema=None) as batch_op:
        batch_op.add_column(sa.Column('building_id', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('capacity', sa.Integer(), nullable=True, server_default='100'))
        batch_op.add_column(sa.Column('is_active', sa.Boolean(), nullable=True, server_default='true'))
        batch_op.create_foreign_key('fk_hostel_messes_building_id', 'hostel_buildings', ['building_id'], ['id'])

    # 6. Update hostel_allocations table
    with op.batch_alter_table('hostel_allocations', schema=None) as batch_op:
        batch_op.add_column(sa.Column('academic_session', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('status', sa.Enum('ACTIVE', 'TRANSFERRED', 'VACATED', 'CANCELLED', name='allocationstatus'), nullable=True))
        batch_op.add_column(sa.Column('allocated_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('allocated_by', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('vacated_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('notes', sa.Text(), nullable=True))


def downgrade() -> None:
    pass
