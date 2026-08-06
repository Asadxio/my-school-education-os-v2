"""phase_3_1_academics_subject_engine

Revision ID: a61549caa081
Revises: f05d221b3540
Create Date: 2026-08-04 21:12:47.599799

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a61549caa081'
down_revision: Union[str, Sequence[str], None] = 'f05d221b3540'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    
    # 1. academics_subject_groups
    op.create_table('academics_subject_groups',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.String(), nullable=True),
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
    op.create_index(op.f('ix_academics_subject_groups_is_deleted'), 'academics_subject_groups', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_subject_groups_tenant_id'), 'academics_subject_groups', ['tenant_id'], unique=False)
    op.create_index('uq_academics_subject_groups_tenant_name', 'academics_subject_groups', ['tenant_id', 'name'], unique=True)

    # 2. academics_elective_groups
    op.create_table('academics_elective_groups',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('min_selections', sa.Integer(), nullable=False),
        sa.Column('max_selections', sa.Integer(), nullable=False),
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
    op.create_index(op.f('ix_academics_elective_groups_is_deleted'), 'academics_elective_groups', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_elective_groups_tenant_id'), 'academics_elective_groups', ['tenant_id'], unique=False)
    op.create_index('uq_academics_elective_groups_tenant_name', 'academics_elective_groups', ['tenant_id', 'name'], unique=True)

    # 3. academics_section_subjects
    op.create_table('academics_section_subjects',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('section_id', sa.String(), nullable=False),
        sa.Column('subject_id', sa.String(), nullable=False),
        sa.Column('is_elective', sa.Boolean(), nullable=False),
        sa.Column('elective_group_id', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['section_id'], ['academics_sections.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['subject_id'], ['academics_subjects.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['elective_group_id'], ['academics_elective_groups.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academics_section_subjects_is_deleted'), 'academics_section_subjects', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_section_subjects_tenant_id'), 'academics_section_subjects', ['tenant_id'], unique=False)
    op.create_index('uq_academics_sec_sub_tenant_sec_sub', 'academics_section_subjects', ['tenant_id', 'section_id', 'subject_id'], unique=True)

    # 4. academics_subject_prerequisites
    op.create_table('academics_subject_prerequisites',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('subject_id', sa.String(), nullable=False),
        sa.Column('prerequisite_id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['subject_id'], ['academics_subjects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['prerequisite_id'], ['academics_subjects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academics_subject_prerequisites_is_deleted'), 'academics_subject_prerequisites', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_subject_prerequisites_tenant_id'), 'academics_subject_prerequisites', ['tenant_id'], unique=False)
    op.create_index('uq_academics_prereq_tenant_sub_prereq', 'academics_subject_prerequisites', ['tenant_id', 'subject_id', 'prerequisite_id'], unique=True)

    # 5. academics_curriculums
    op.create_table('academics_curriculums',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('grade_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['grade_id'], ['academics_classes.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academics_curriculums_is_deleted'), 'academics_curriculums', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_curriculums_tenant_id'), 'academics_curriculums', ['tenant_id'], unique=False)
    op.create_index('uq_academics_curr_tenant_grade_year_name', 'academics_curriculums', ['tenant_id', 'grade_id', 'academic_year_id', 'name'], unique=True)

    # 6. academics_curriculum_versions
    op.create_table('academics_curriculum_versions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('curriculum_id', sa.String(), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('published_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['curriculum_id'], ['academics_curriculums.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academics_curriculum_versions_is_deleted'), 'academics_curriculum_versions', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_curriculum_versions_tenant_id'), 'academics_curriculum_versions', ['tenant_id'], unique=False)
    op.create_index('uq_academics_curr_ver_tenant_curr_ver', 'academics_curriculum_versions', ['tenant_id', 'curriculum_id', 'version_number'], unique=True)

    # 7. academics_curriculum_subjects
    op.create_table('academics_curriculum_subjects',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('curriculum_version_id', sa.String(), nullable=False),
        sa.Column('subject_id', sa.String(), nullable=False),
        sa.Column('is_elective', sa.Boolean(), nullable=False),
        sa.Column('elective_group_id', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['curriculum_version_id'], ['academics_curriculum_versions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['subject_id'], ['academics_subjects.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['elective_group_id'], ['academics_elective_groups.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academics_curriculum_subjects_is_deleted'), 'academics_curriculum_subjects', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academics_curriculum_subjects_tenant_id'), 'academics_curriculum_subjects', ['tenant_id'], unique=False)
    op.create_index('uq_academics_curr_sub_tenant_ver_sub', 'academics_curriculum_subjects', ['tenant_id', 'curriculum_version_id', 'subject_id'], unique=True)

    # 8. Add unique index for Subject name per tenant (code is already unique)
    op.create_index('uq_academics_subjects_tenant_name', 'academics_subjects', ['tenant_id', 'name'], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    
    # 8. Revert unique index on Subject
    op.drop_index('uq_academics_subjects_tenant_name', table_name='academics_subjects')

    # 7. Revert academics_curriculum_subjects
    op.drop_index('uq_academics_curr_sub_tenant_ver_sub', table_name='academics_curriculum_subjects')
    op.drop_index(op.f('ix_academics_curriculum_subjects_tenant_id'), table_name='academics_curriculum_subjects')
    op.drop_index(op.f('ix_academics_curriculum_subjects_is_deleted'), table_name='academics_curriculum_subjects')
    op.drop_table('academics_curriculum_subjects')

    # 6. Revert academics_curriculum_versions
    op.drop_index('uq_academics_curr_ver_tenant_curr_ver', table_name='academics_curriculum_versions')
    op.drop_index(op.f('ix_academics_curriculum_versions_tenant_id'), table_name='academics_curriculum_versions')
    op.drop_index(op.f('ix_academics_curriculum_versions_is_deleted'), table_name='academics_curriculum_versions')
    op.drop_table('academics_curriculum_versions')

    # 5. Revert academics_curriculums
    op.drop_index('uq_academics_curr_tenant_grade_year_name', table_name='academics_curriculums')
    op.drop_index(op.f('ix_academics_curriculums_tenant_id'), table_name='academics_curriculums')
    op.drop_index(op.f('ix_academics_curriculums_is_deleted'), table_name='academics_curriculums')
    op.drop_table('academics_curriculums')

    # 4. Revert academics_subject_prerequisites
    op.drop_index('uq_academics_prereq_tenant_sub_prereq', table_name='academics_subject_prerequisites')
    op.drop_index(op.f('ix_academics_subject_prerequisites_tenant_id'), table_name='academics_subject_prerequisites')
    op.drop_index(op.f('ix_academics_subject_prerequisites_is_deleted'), table_name='academics_subject_prerequisites')
    op.drop_table('academics_subject_prerequisites')

    # 3. Revert academics_section_subjects
    op.drop_index('uq_academics_sec_sub_tenant_sec_sub', table_name='academics_section_subjects')
    op.drop_index(op.f('ix_academics_section_subjects_tenant_id'), table_name='academics_section_subjects')
    op.drop_index(op.f('ix_academics_section_subjects_is_deleted'), table_name='academics_section_subjects')
    op.drop_table('academics_section_subjects')

    # 2. Revert academics_elective_groups
    op.drop_index('uq_academics_elective_groups_tenant_name', table_name='academics_elective_groups')
    op.drop_index(op.f('ix_academics_elective_groups_tenant_id'), table_name='academics_elective_groups')
    op.drop_index(op.f('ix_academics_elective_groups_is_deleted'), table_name='academics_elective_groups')
    op.drop_table('academics_elective_groups')

    # 1. Revert academics_subject_groups
    op.drop_index('uq_academics_subject_groups_tenant_name', table_name='academics_subject_groups')
    op.drop_index(op.f('ix_academics_subject_groups_tenant_id'), table_name='academics_subject_groups')
    op.drop_index(op.f('ix_academics_subject_groups_is_deleted'), table_name='academics_subject_groups')
    op.drop_table('academics_subject_groups')
