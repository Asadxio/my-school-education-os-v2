"""phase_3_1_academics_enrollment_engine

Revision ID: 167618c0ea45
Revises: a61549caa081
Create Date: 2026-08-04 21:16:47.599799

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '167618c0ea45'
down_revision: Union[str, Sequence[str], None] = 'a61549caa081'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    
    # 1. academic_enrollments
    op.create_table('academic_enrollments',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('student_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('class_id', sa.String(), nullable=False),
        sa.Column('section_id', sa.String(), nullable=False),
        sa.Column('roll_number', sa.String(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('joined_on', sa.DateTime(), nullable=False),
        sa.Column('left_on', sa.DateTime(), nullable=True),
        sa.Column('promotion_reference', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['student_id'], ['students_enrollment.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['class_id'], ['academics_classes.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['section_id'], ['academics_sections.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academic_enrollments_is_deleted'), 'academic_enrollments', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academic_enrollments_tenant_id'), 'academic_enrollments', ['tenant_id'], unique=False)
    op.create_index(op.f('ix_academic_enrollments_student_id'), 'academic_enrollments', ['student_id'], unique=False)
    op.create_index(op.f('ix_academic_enrollments_academic_year_id'), 'academic_enrollments', ['academic_year_id'], unique=False)
    op.create_index(op.f('ix_academic_enrollments_class_id'), 'academic_enrollments', ['class_id'], unique=False)
    op.create_index(op.f('ix_academic_enrollments_section_id'), 'academic_enrollments', ['section_id'], unique=False)
    op.create_index('uq_academic_enrollments_student_year', 'academic_enrollments', ['tenant_id', 'student_id', 'academic_year_id'], unique=True)
    op.create_index('uq_academic_enrollments_roll_number', 'academic_enrollments', ['tenant_id', 'academic_year_id', 'section_id', 'roll_number'], unique=True)

    # 2. academic_enrollment_histories
    op.create_table('academic_enrollment_histories',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('enrollment_id', sa.String(), nullable=False),
        sa.Column('student_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('class_id', sa.String(), nullable=False),
        sa.Column('section_id', sa.String(), nullable=False),
        sa.Column('roll_number', sa.String(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('changed_at', sa.DateTime(), nullable=False),
        sa.Column('reason', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['enrollment_id'], ['academic_enrollments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['student_id'], ['students_enrollment.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['class_id'], ['academics_classes.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['section_id'], ['academics_sections.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academic_enrollment_histories_is_deleted'), 'academic_enrollment_histories', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academic_enrollment_histories_tenant_id'), 'academic_enrollment_histories', ['tenant_id'], unique=False)
    op.create_index(op.f('ix_academic_enrollment_histories_enrollment_id'), 'academic_enrollment_histories', ['enrollment_id'], unique=False)
    op.create_index(op.f('ix_academic_enrollment_histories_student_id'), 'academic_enrollment_histories', ['student_id'], unique=False)
    op.create_index(op.f('ix_academic_enrollment_histories_academic_year_id'), 'academic_enrollment_histories', ['academic_year_id'], unique=False)
    op.create_index('uq_academic_enrollment_hist_changed', 'academic_enrollment_histories', ['tenant_id', 'enrollment_id', 'changed_at'], unique=True)

    # 3. academic_promotions
    op.create_table('academic_promotions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('student_id', sa.String(), nullable=False),
        sa.Column('from_year_id', sa.String(), nullable=False),
        sa.Column('to_year_id', sa.String(), nullable=False),
        sa.Column('from_class_id', sa.String(), nullable=False),
        sa.Column('to_class_id', sa.String(), nullable=False),
        sa.Column('from_section_id', sa.String(), nullable=False),
        sa.Column('to_section_id', sa.String(), nullable=False),
        sa.Column('promoted_on', sa.DateTime(), nullable=False),
        sa.Column('is_rolled_back', sa.Boolean(), nullable=False),
        sa.Column('rolled_back_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['student_id'], ['students_enrollment.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['from_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['to_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['from_class_id'], ['academics_classes.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['to_class_id'], ['academics_classes.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['from_section_id'], ['academics_sections.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['to_section_id'], ['academics_sections.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academic_promotions_is_deleted'), 'academic_promotions', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academic_promotions_tenant_id'), 'academic_promotions', ['tenant_id'], unique=False)
    op.create_index(op.f('ix_academic_promotions_student_id'), 'academic_promotions', ['student_id'], unique=False)
    op.create_index('uq_academic_promotions_student_from_year', 'academic_promotions', ['tenant_id', 'student_id', 'from_year_id'], unique=True)

    # 4. academic_transfers
    op.create_table('academic_transfers',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('student_id', sa.String(), nullable=False),
        sa.Column('transfer_type', sa.String(), nullable=False),
        sa.Column('from_campus_id', sa.String(), nullable=True),
        sa.Column('to_campus_id', sa.String(), nullable=True),
        sa.Column('destination_school', sa.String(), nullable=True),
        sa.Column('tc_number', sa.String(), nullable=True),
        sa.Column('tc_issued_on', sa.DateTime(), nullable=True),
        sa.Column('reason', sa.String(), nullable=True),
        sa.Column('transferred_on', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['student_id'], ['students_enrollment.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['from_campus_id'], ['academics_campuses.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['to_campus_id'], ['academics_campuses.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academic_transfers_is_deleted'), 'academic_transfers', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academic_transfers_tenant_id'), 'academic_transfers', ['tenant_id'], unique=False)
    op.create_index(op.f('ix_academic_transfers_student_id'), 'academic_transfers', ['student_id'], unique=False)
    op.create_index('uq_academic_transfers_student_date', 'academic_transfers', ['tenant_id', 'student_id', 'transferred_on'], unique=True)

    # 5. academic_withdrawals
    op.create_table('academic_withdrawals',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('student_id', sa.String(), nullable=False),
        sa.Column('withdrawal_type', sa.String(), nullable=False),
        sa.Column('reason', sa.String(), nullable=True),
        sa.Column('withdrawn_on', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['student_id'], ['students_enrollment.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_academic_withdrawals_is_deleted'), 'academic_withdrawals', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_academic_withdrawals_tenant_id'), 'academic_withdrawals', ['tenant_id'], unique=False)
    op.create_index(op.f('ix_academic_withdrawals_student_id'), 'academic_withdrawals', ['student_id'], unique=False)
    op.create_index('uq_academic_withdrawals_student_date', 'academic_withdrawals', ['tenant_id', 'student_id', 'withdrawn_on'], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    
    # 5. academic_withdrawals
    op.drop_index('uq_academic_withdrawals_student_date', table_name='academic_withdrawals')
    op.drop_index(op.f('ix_academic_withdrawals_student_id'), table_name='academic_withdrawals')
    op.drop_index(op.f('ix_academic_withdrawals_tenant_id'), table_name='academic_withdrawals')
    op.drop_index(op.f('ix_academic_withdrawals_is_deleted'), table_name='academic_withdrawals')
    op.drop_table('academic_withdrawals')

    # 4. academic_transfers
    op.drop_index('uq_academic_transfers_student_date', table_name='academic_transfers')
    op.drop_index(op.f('ix_academic_transfers_student_id'), table_name='academic_transfers')
    op.drop_index(op.f('ix_academic_transfers_tenant_id'), table_name='academic_transfers')
    op.drop_index(op.f('ix_academic_transfers_is_deleted'), table_name='academic_transfers')
    op.drop_table('academic_transfers')

    # 3. academic_promotions
    op.drop_index('uq_academic_promotions_student_from_year', table_name='academic_promotions')
    op.drop_index(op.f('ix_academic_promotions_student_id'), table_name='academic_promotions')
    op.drop_index(op.f('ix_academic_promotions_tenant_id'), table_name='academic_promotions')
    op.drop_index(op.f('ix_academic_promotions_is_deleted'), table_name='academic_promotions')
    op.drop_table('academic_promotions')

    # 2. academic_enrollment_histories
    op.drop_index('uq_academic_enrollment_hist_changed', table_name='academic_enrollment_histories')
    op.drop_index(op.f('ix_academic_enrollment_histories_academic_year_id'), table_name='academic_enrollment_histories')
    op.drop_index(op.f('ix_academic_enrollment_histories_student_id'), table_name='academic_enrollment_histories')
    op.drop_index(op.f('ix_academic_enrollment_histories_enrollment_id'), table_name='academic_enrollment_histories')
    op.drop_index(op.f('ix_academic_enrollment_histories_tenant_id'), table_name='academic_enrollment_histories')
    op.drop_index(op.f('ix_academic_enrollment_histories_is_deleted'), table_name='academic_enrollment_histories')
    op.drop_table('academic_enrollment_histories')

    # 1. academic_enrollments
    op.drop_index('uq_academic_enrollments_roll_number', table_name='academic_enrollments')
    op.drop_index('uq_academic_enrollments_student_year', table_name='academic_enrollments')
    op.drop_index(op.f('ix_academic_enrollments_section_id'), table_name='academic_enrollments')
    op.drop_index(op.f('ix_academic_enrollments_class_id'), table_name='academic_enrollments')
    op.drop_index(op.f('ix_academic_enrollments_academic_year_id'), table_name='academic_enrollments')
    op.drop_index(op.f('ix_academic_enrollments_student_id'), table_name='academic_enrollments')
    op.drop_index(op.f('ix_academic_enrollments_tenant_id'), table_name='academic_enrollments')
    op.drop_index(op.f('ix_academic_enrollments_is_deleted'), table_name='academic_enrollments')
    op.drop_table('academic_enrollments')
