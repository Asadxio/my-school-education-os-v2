"""phase_3_1_academics_db_foundation

Revision ID: e1b14b604db6
Revises: ph33g1_hardening
Create Date: 2026-08-04 21:02:47.599799

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'e1b14b604db6'
down_revision: Union[str, Sequence[str], None] = 'ph33g1_hardening'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    
    # 1. academics_years
    op.add_column('academics_years', sa.Column('status', sa.String(), server_default='DRAFT', nullable=False))
    op.create_index('uq_academics_years_tenant_name', 'academics_years', ['tenant_id', 'name'], unique=True)

    # 2. academics_terms (AcademicTermDB)
    op.add_column('academics_terms', sa.Column('tenant_id', sa.String(), server_default='default', nullable=False))
    op.add_column('academics_terms', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('academics_terms', sa.Column('updated_at', sa.DateTime(), nullable=True))
    op.add_column('academics_terms', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('academics_terms', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('academics_terms', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('academics_terms', sa.Column('deleted_by', sa.String(), nullable=True))
    op.add_column('academics_terms', sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('academics_terms', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.create_index('uq_academics_terms_tenant_name', 'academics_terms', ['tenant_id', 'name'], unique=True)

    # 3. academics_sessions
    op.create_index('uq_academics_sessions_tenant_year_name', 'academics_sessions', ['tenant_id', 'academic_year_id', 'name'], unique=True)

    # 4. academics_campuses
    op.add_column('academics_campuses', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('academics_campuses', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('academics_campuses', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('academics_campuses', sa.Column('deleted_by', sa.String(), nullable=True))
    op.add_column('academics_campuses', sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('academics_campuses', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.create_index('uq_academics_campuses_tenant_name', 'academics_campuses', ['tenant_id', 'name'], unique=True)

    # 5. academics_classes
    op.add_column('academics_classes', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('academics_classes', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('academics_classes', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('academics_classes', sa.Column('deleted_by', sa.String(), nullable=True))
    op.add_column('academics_classes', sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('academics_classes', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.create_index('uq_academics_classes_tenant_campus_name', 'academics_classes', ['tenant_id', 'campus_id', 'name'], unique=True)

    # 6. academics_sections
    op.add_column('academics_sections', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('academics_sections', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('academics_sections', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('academics_sections', sa.Column('deleted_by', sa.String(), nullable=True))
    op.add_column('academics_sections', sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('academics_sections', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.create_index('uq_academics_sections_tenant_class_name', 'academics_sections', ['tenant_id', 'academic_class_id', 'name'], unique=True)

    # 7. academics_subjects
    op.add_column('academics_subjects', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('academics_subjects', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('academics_subjects', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('academics_subjects', sa.Column('deleted_by', sa.String(), nullable=True))
    op.add_column('academics_subjects', sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('academics_subjects', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.create_index('uq_academics_subjects_tenant_code', 'academics_subjects', ['tenant_id', 'code'], unique=True)

    # 8. academics_buildings
    op.add_column('academics_buildings', sa.Column('tenant_id', sa.String(), server_default='default', nullable=False))
    op.add_column('academics_buildings', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('academics_buildings', sa.Column('updated_at', sa.DateTime(), nullable=True))
    op.add_column('academics_buildings', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('academics_buildings', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('academics_buildings', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('academics_buildings', sa.Column('deleted_by', sa.String(), nullable=True))
    op.add_column('academics_buildings', sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('academics_buildings', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.create_index('uq_academics_buildings_tenant_campus_name', 'academics_buildings', ['tenant_id', 'campus_id', 'name'], unique=True)

    # 9. academics_blocks
    op.add_column('academics_blocks', sa.Column('tenant_id', sa.String(), server_default='default', nullable=False))
    op.add_column('academics_blocks', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('academics_blocks', sa.Column('updated_at', sa.DateTime(), nullable=True))
    op.add_column('academics_blocks', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('academics_blocks', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('academics_blocks', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('academics_blocks', sa.Column('deleted_by', sa.String(), nullable=True))
    op.add_column('academics_blocks', sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('academics_blocks', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.create_index('uq_academics_blocks_tenant_building_name', 'academics_blocks', ['tenant_id', 'building_id', 'name'], unique=True)

    # 10. academics_floors
    op.add_column('academics_floors', sa.Column('tenant_id', sa.String(), server_default='default', nullable=False))
    op.add_column('academics_floors', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('academics_floors', sa.Column('updated_at', sa.DateTime(), nullable=True))
    op.add_column('academics_floors', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('academics_floors', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('academics_floors', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('academics_floors', sa.Column('deleted_by', sa.String(), nullable=True))
    op.add_column('academics_floors', sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('academics_floors', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.create_index('uq_academics_floors_tenant_block_level', 'academics_floors', ['tenant_id', 'block_id', 'level'], unique=True)

    # 11. academics_room_locations
    op.add_column('academics_room_locations', sa.Column('tenant_id', sa.String(), server_default='default', nullable=False))
    op.add_column('academics_room_locations', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('academics_room_locations', sa.Column('updated_at', sa.DateTime(), nullable=True))
    op.add_column('academics_room_locations', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('academics_room_locations', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('academics_room_locations', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('academics_room_locations', sa.Column('deleted_by', sa.String(), nullable=True))
    op.add_column('academics_room_locations', sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('academics_room_locations', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.create_index('uq_academics_room_loc_tenant_floor_name', 'academics_room_locations', ['tenant_id', 'floor_id', 'name'], unique=True)

    # 12. Create academics_classrooms
    op.create_table('academics_classrooms',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('capacity', sa.Integer(), nullable=False),
        sa.Column('room_type', sa.String(), nullable=False),
        sa.Column('attributes', sa.JSON(), nullable=True),
        sa.Column('floor_id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['floor_id'], ['academics_floors.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'floor_id', 'name', name='uq_academics_classrooms_tenant_floor_name')
    )
    op.create_index(op.f('ix_academics_classrooms_is_deleted'), 'academics_classrooms', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_classrooms_tenant_id'), 'academics_classrooms', ['tenant_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    
    # 1. Drop classrooms
    op.drop_index(op.f('ix_academics_classrooms_tenant_id'), table_name='academics_classrooms')
    op.drop_index(op.f('ix_academics_classrooms_is_deleted'), table_name='academics_classrooms')
    op.drop_table('academics_classrooms')

    # 2. Revert academics_room_locations
    op.drop_index('uq_academics_room_loc_tenant_floor_name', table_name='academics_room_locations')
    op.drop_column('academics_room_locations', 'version')
    op.drop_column('academics_room_locations', 'is_deleted')
    op.drop_column('academics_room_locations', 'deleted_by')
    op.drop_column('academics_room_locations', 'deleted_at')
    op.drop_column('academics_room_locations', 'updated_by')
    op.drop_column('academics_room_locations', 'created_by')
    op.drop_column('academics_room_locations', 'updated_at')
    op.drop_column('academics_room_locations', 'created_at')
    op.drop_column('academics_room_locations', 'tenant_id')

    # 3. Revert academics_floors
    op.drop_index('uq_academics_floors_tenant_block_level', table_name='academics_floors')
    op.drop_column('academics_floors', 'version')
    op.drop_column('academics_floors', 'is_deleted')
    op.drop_column('academics_floors', 'deleted_by')
    op.drop_column('academics_floors', 'deleted_at')
    op.drop_column('academics_floors', 'updated_by')
    op.drop_column('academics_floors', 'created_by')
    op.drop_column('academics_floors', 'updated_at')
    op.drop_column('academics_floors', 'created_at')
    op.drop_column('academics_floors', 'tenant_id')

    # 4. Revert academics_blocks
    op.drop_index('uq_academics_blocks_tenant_building_name', table_name='academics_blocks')
    op.drop_column('academics_blocks', 'version')
    op.drop_column('academics_blocks', 'is_deleted')
    op.drop_column('academics_blocks', 'deleted_by')
    op.drop_column('academics_blocks', 'deleted_at')
    op.drop_column('academics_blocks', 'updated_by')
    op.drop_column('academics_blocks', 'created_by')
    op.drop_column('academics_blocks', 'updated_at')
    op.drop_column('academics_blocks', 'created_at')
    op.drop_column('academics_blocks', 'tenant_id')

    # 5. Revert academics_buildings
    op.drop_index('uq_academics_buildings_tenant_campus_name', table_name='academics_buildings')
    op.drop_column('academics_buildings', 'version')
    op.drop_column('academics_buildings', 'is_deleted')
    op.drop_column('academics_buildings', 'deleted_by')
    op.drop_column('academics_buildings', 'deleted_at')
    op.drop_column('academics_buildings', 'updated_by')
    op.drop_column('academics_buildings', 'created_by')
    op.drop_column('academics_buildings', 'updated_at')
    op.drop_column('academics_buildings', 'created_at')
    op.drop_column('academics_buildings', 'tenant_id')

    # 6. Revert academics_subjects
    op.drop_index('uq_academics_subjects_tenant_code', table_name='academics_subjects')
    op.drop_column('academics_subjects', 'version')
    op.drop_column('academics_subjects', 'is_deleted')
    op.drop_column('academics_subjects', 'deleted_by')
    op.drop_column('academics_subjects', 'deleted_at')
    op.drop_column('academics_subjects', 'updated_by')
    op.drop_column('academics_subjects', 'created_by')

    # 7. Revert academics_sections
    op.drop_index('uq_academics_sections_tenant_class_name', table_name='academics_sections')
    op.drop_column('academics_sections', 'version')
    op.drop_column('academics_sections', 'is_deleted')
    op.drop_column('academics_sections', 'deleted_by')
    op.drop_column('academics_sections', 'deleted_at')
    op.drop_column('academics_sections', 'updated_by')
    op.drop_column('academics_sections', 'created_by')

    # 8. Revert academics_classes
    op.drop_index('uq_academics_classes_tenant_campus_name', table_name='academics_classes')
    op.drop_column('academics_classes', 'version')
    op.drop_column('academics_classes', 'is_deleted')
    op.drop_column('academics_classes', 'deleted_by')
    op.drop_column('academics_classes', 'deleted_at')
    op.drop_column('academics_classes', 'updated_by')
    op.drop_column('academics_classes', 'created_by')

    # 9. Revert academics_campuses
    op.drop_index('uq_academics_campuses_tenant_name', table_name='academics_campuses')
    op.drop_column('academics_campuses', 'version')
    op.drop_column('academics_campuses', 'is_deleted')
    op.drop_column('academics_campuses', 'deleted_by')
    op.drop_column('academics_campuses', 'deleted_at')
    op.drop_column('academics_campuses', 'updated_by')
    op.drop_column('academics_campuses', 'created_by')

    # 10. Revert academics_sessions
    op.drop_index('uq_academics_sessions_tenant_year_name', table_name='academics_sessions')

    # 11. Revert academics_terms
    op.drop_index('uq_academics_terms_tenant_name', table_name='academics_terms')
    op.drop_column('academics_terms', 'version')
    op.drop_column('academics_terms', 'is_deleted')
    op.drop_column('academics_terms', 'deleted_by')
    op.drop_column('academics_terms', 'deleted_at')
    op.drop_column('academics_terms', 'updated_by')
    op.drop_column('academics_terms', 'created_by')
    op.drop_column('academics_terms', 'updated_at')
    op.drop_column('academics_terms', 'created_at')
    op.drop_column('academics_terms', 'tenant_id')

    # 12. Revert academics_years
    op.drop_index('uq_academics_years_tenant_name', table_name='academics_years')
    op.drop_column('academics_years', 'status')
