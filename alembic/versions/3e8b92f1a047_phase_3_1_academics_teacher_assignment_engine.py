"""phase_3_1_academics_teacher_assignment_engine

Revision ID: 3e8b92f1a047
Revises: 167618c0ea45
Create Date: 2026-08-04

Milestone 5 -- Teacher Assignment Engine
Tables created:
  - academics_class_teacher_assignments
  - academics_subject_teacher_assignments
  - academics_teacher_workloads
  - academics_teacher_availability
  - academics_teacher_assignment_history
  - academics_teacher_conflict_logs
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '3e8b92f1a047'
down_revision: Union[str, Sequence[str], None] = '167618c0ea45'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── Class Teacher Assignments ────────────────────────────────────────────
    op.create_table(
        'academics_class_teacher_assignments',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('teacher_id', sa.String(), nullable=False),
        sa.Column('section_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('class_id', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False, server_default='ACTIVE'),
        sa.Column('assigned_on', sa.DateTime(), nullable=False),
        sa.Column('relieved_on', sa.DateTime(), nullable=True),
        sa.Column('notes', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.ForeignKeyConstraint(['teacher_id'], ['hr_employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['section_id'], ['academics_sections.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['class_id'], ['academics_classes.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'section_id', 'academic_year_id', 'status',
                            name='uq_class_teacher_section_year_active'),
        sa.UniqueConstraint('tenant_id', 'teacher_id', 'section_id', 'academic_year_id',
                            name='uq_class_teacher_teacher_section_year'),
    )
    op.create_index('ix_cta_tenant_teacher', 'academics_class_teacher_assignments', ['tenant_id', 'teacher_id'])
    op.create_index('ix_cta_tenant_section', 'academics_class_teacher_assignments', ['tenant_id', 'section_id'])
    op.create_index('ix_cta_tenant_year',    'academics_class_teacher_assignments', ['tenant_id', 'academic_year_id'])

    # ── Subject Teacher Assignments ──────────────────────────────────────────
    op.create_table(
        'academics_subject_teacher_assignments',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('teacher_id', sa.String(), nullable=False),
        sa.Column('section_subject_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('day_of_week', sa.Integer(), nullable=True),
        sa.Column('period_number', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(), nullable=False, server_default='ACTIVE'),
        sa.Column('assigned_on', sa.DateTime(), nullable=False),
        sa.Column('relieved_on', sa.DateTime(), nullable=True),
        sa.Column('notes', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.ForeignKeyConstraint(['teacher_id'], ['hr_employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['section_subject_id'], ['academics_section_subjects.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'section_subject_id', 'academic_year_id', 'status',
                            name='uq_subject_teacher_section_subject_year'),
        sa.UniqueConstraint('tenant_id', 'teacher_id', 'academic_year_id', 'day_of_week', 'period_number',
                            name='uq_subject_teacher_conflict_guard'),
    )
    op.create_index('ix_sta_tenant_teacher',         'academics_subject_teacher_assignments', ['tenant_id', 'teacher_id'])
    op.create_index('ix_sta_tenant_section_subject',  'academics_subject_teacher_assignments', ['tenant_id', 'section_subject_id'])
    op.create_index('ix_sta_tenant_year',             'academics_subject_teacher_assignments', ['tenant_id', 'academic_year_id'])

    # ── Teacher Workloads ────────────────────────────────────────────────────
    op.create_table(
        'academics_teacher_workloads',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('teacher_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('total_periods_per_week', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_weekly_periods', sa.Integer(), nullable=False, server_default='30'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.ForeignKeyConstraint(['teacher_id'], ['hr_employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'teacher_id', 'academic_year_id',
                            name='uq_teacher_workload_teacher_year'),
    )
    op.create_index('ix_twl_tenant_teacher', 'academics_teacher_workloads', ['tenant_id', 'teacher_id'])
    op.create_index('ix_twl_tenant_year',    'academics_teacher_workloads', ['tenant_id', 'academic_year_id'])

    # ── Teacher Availability ─────────────────────────────────────────────────
    op.create_table(
        'academics_teacher_availability',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('teacher_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('day_of_week', sa.Integer(), nullable=False),
        sa.Column('period_number', sa.Integer(), nullable=False),
        sa.Column('availability_status', sa.String(), nullable=False, server_default='AVAILABLE'),
        sa.Column('reason', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.ForeignKeyConstraint(['teacher_id'], ['hr_employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'teacher_id', 'academic_year_id', 'day_of_week', 'period_number',
                            name='uq_teacher_availability_slot'),
    )
    op.create_index('ix_tav_tenant_teacher', 'academics_teacher_availability', ['tenant_id', 'teacher_id'])
    op.create_index('ix_tav_tenant_year',    'academics_teacher_availability', ['tenant_id', 'academic_year_id'])

    # ── Teacher Assignment History ───────────────────────────────────────────
    op.create_table(
        'academics_teacher_assignment_history',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('assignment_type', sa.String(), nullable=False),
        sa.Column('assignment_id', sa.String(), nullable=False),
        sa.Column('teacher_id', sa.String(), nullable=False),
        sa.Column('action', sa.String(), nullable=False),
        sa.Column('previous_status', sa.String(), nullable=True),
        sa.Column('new_status', sa.String(), nullable=False),
        sa.Column('reason', sa.String(), nullable=True),
        sa.Column('changed_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.ForeignKeyConstraint(['teacher_id'], ['hr_employees.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'assignment_id', 'changed_at',
                            name='uq_teacher_assignment_history_slot'),
    )
    op.create_index('ix_tah_assignment_id',  'academics_teacher_assignment_history', ['assignment_id'])
    op.create_index('ix_tah_teacher_id',     'academics_teacher_assignment_history', ['teacher_id'])
    op.create_index('ix_tah_tenant_teacher', 'academics_teacher_assignment_history', ['tenant_id', 'teacher_id'])

    # ── Teacher Conflict Logs ────────────────────────────────────────────────
    op.create_table(
        'academics_teacher_conflict_logs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('teacher_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('conflict_type', sa.String(), nullable=False),
        sa.Column('day_of_week', sa.Integer(), nullable=True),
        sa.Column('period_number', sa.Integer(), nullable=True),
        sa.Column('conflicting_assignment_id', sa.String(), nullable=True),
        sa.Column('description', sa.String(), nullable=True),
        sa.Column('detected_at', sa.DateTime(), nullable=False),
        sa.Column('resolved', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('resolved_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.ForeignKeyConstraint(['teacher_id'], ['hr_employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'teacher_id', 'academic_year_id', 'detected_at',
                            name='uq_teacher_conflict_log_slot'),
    )
    op.create_index('ix_tcl_tenant_teacher', 'academics_teacher_conflict_logs', ['tenant_id', 'teacher_id'])
    op.create_index('ix_tcl_tenant_year',    'academics_teacher_conflict_logs', ['tenant_id', 'academic_year_id'])


def downgrade() -> None:
    # Drop in reverse dependency order
    # Use IF EXISTS for SQLite compatibility when this downgrade runs after a
    # table-rebuild (e.g. from the hardening pass downgrade) that loses index metadata.
    op.execute("DROP INDEX IF EXISTS ix_tcl_tenant_year")
    op.execute("DROP INDEX IF EXISTS ix_tcl_tenant_teacher")
    op.drop_table('academics_teacher_conflict_logs')

    op.execute("DROP INDEX IF EXISTS ix_tah_tenant_teacher")
    op.execute("DROP INDEX IF EXISTS ix_tah_teacher_id")
    op.execute("DROP INDEX IF EXISTS ix_tah_assignment_id")
    op.drop_table('academics_teacher_assignment_history')

    op.execute("DROP INDEX IF EXISTS ix_tav_tenant_year")
    op.execute("DROP INDEX IF EXISTS ix_tav_tenant_teacher")
    op.drop_table('academics_teacher_availability')

    op.execute("DROP INDEX IF EXISTS ix_twl_tenant_year")
    op.execute("DROP INDEX IF EXISTS ix_twl_tenant_teacher")
    op.drop_table('academics_teacher_workloads')

    op.execute("DROP INDEX IF EXISTS ix_sta_tenant_year")
    op.execute("DROP INDEX IF EXISTS ix_sta_tenant_section_subject")
    op.execute("DROP INDEX IF EXISTS ix_sta_tenant_teacher")
    op.drop_table('academics_subject_teacher_assignments')

    op.execute("DROP INDEX IF EXISTS ix_cta_tenant_year")
    op.execute("DROP INDEX IF EXISTS ix_cta_tenant_section")
    op.execute("DROP INDEX IF EXISTS ix_cta_tenant_teacher")
    op.drop_table('academics_class_teacher_assignments')

