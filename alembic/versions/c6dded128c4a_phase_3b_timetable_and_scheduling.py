"""phase_3b_timetable_and_scheduling

Revision ID: c6dded128c4a
Revises: 7df3941e3936
Create Date: 2026-07-24 20:23:10.879949

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c6dded128c4a'
down_revision: Union[str, Sequence[str], None] = '7df3941e3936'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Bell Schedules
    op.create_table(
        'bell_schedules',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('campus_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.String(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('bell_schedules', schema=None) as batch_op:
        batch_op.create_index('ix_bell_schedules_tenant_id', ['tenant_id'], unique=False)
        batch_op.create_index('ix_bell_schedules_campus_id', ['campus_id'], unique=False)

    # 2. Time Slots
    op.create_table(
        'timetable_time_slots',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('bell_schedule_id', sa.String(), nullable=False),
        sa.Column('period_number', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('start_time', sa.Time(), nullable=False),
        sa.Column('end_time', sa.Time(), nullable=False),
        sa.Column('period_type', sa.String(), nullable=False),
        sa.Column('is_break', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['bell_schedule_id'], ['bell_schedules.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('timetable_time_slots', schema=None) as batch_op:
        batch_op.create_index('ix_timetable_time_slots_tenant_id', ['tenant_id'], unique=False)
        batch_op.create_index('ix_timetable_time_slots_bell_schedule_id', ['bell_schedule_id'], unique=False)

    # 3. Classrooms
    op.create_table(
        'classrooms',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('campus_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('code', sa.String(), nullable=False),
        sa.Column('capacity', sa.Integer(), nullable=False, server_default='40'),
        sa.Column('room_type', sa.String(), nullable=False),
        sa.Column('building', sa.String(), nullable=True),
        sa.Column('floor', sa.String(), nullable=True),
        sa.Column('equipment', sa.JSON(), nullable=True),
        sa.Column('is_accessible', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('classrooms', schema=None) as batch_op:
        batch_op.create_index('ix_classrooms_tenant_id', ['tenant_id'], unique=False)
        batch_op.create_index('ix_classrooms_campus_id', ['campus_id'], unique=False)

    # 4. Timetable Headers
    op.create_table(
        'timetable_headers',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('campus_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('term_id', sa.String(), nullable=False),
        sa.Column('class_id', sa.String(), nullable=False),
        sa.Column('section_id', sa.String(), nullable=False),
        sa.Column('bell_schedule_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('effective_from', sa.Date(), nullable=False),
        sa.Column('effective_to', sa.Date(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('approved_by', sa.String(), nullable=True),
        sa.Column('approved_at', sa.DateTime(), nullable=True),
        sa.Column('published_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['bell_schedule_id'], ['bell_schedules.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('timetable_headers', schema=None) as batch_op:
        batch_op.create_index('ix_tt_header_status_section', ['tenant_id', 'section_id', 'status'], unique=False)
        batch_op.create_index('ix_tt_header_campus_term', ['tenant_id', 'campus_id', 'academic_year_id', 'term_id'], unique=False)

    # 5. Timetable Slots
    op.create_table(
        'timetable_slots',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('timetable_id', sa.String(), nullable=False),
        sa.Column('day_of_week', sa.String(), nullable=False),
        sa.Column('time_slot_id', sa.String(), nullable=False),
        sa.Column('subject_id', sa.String(), nullable=False),
        sa.Column('teacher_id', sa.String(), nullable=False),
        sa.Column('room_id', sa.String(), nullable=False),
        sa.Column('is_double_period', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['timetable_id'], ['timetable_headers.id'], ),
        sa.ForeignKeyConstraint(['time_slot_id'], ['timetable_time_slots.id'], ),
        sa.ForeignKeyConstraint(['room_id'], ['classrooms.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('timetable_slots', schema=None) as batch_op:
        batch_op.create_index('ix_tt_slots_teacher_time', ['tenant_id', 'teacher_id', 'day_of_week', 'time_slot_id'], unique=False)
        batch_op.create_index('ix_tt_slots_room_time', ['tenant_id', 'room_id', 'day_of_week', 'time_slot_id'], unique=False)
        batch_op.create_index('ix_tt_slots_section_time', ['tenant_id', 'timetable_id', 'day_of_week', 'time_slot_id'], unique=False)

    # 6. Teacher Substitutions
    op.create_table(
        'teacher_substitutions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('timetable_slot_id', sa.String(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('original_teacher_id', sa.String(), nullable=False),
        sa.Column('substitute_teacher_id', sa.String(), nullable=False),
        sa.Column('reason', sa.String(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('approved_by', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['timetable_slot_id'], ['timetable_slots.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('teacher_substitutions', schema=None) as batch_op:
        batch_op.create_index('ix_substitutions_date_substitute', ['tenant_id', 'date', 'substitute_teacher_id'], unique=False)

    # 7. Subject Constraints
    op.create_table(
        'subject_constraints',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('subject_id', sa.String(), nullable=False),
        sa.Column('class_id', sa.String(), nullable=False),
        sa.Column('weekly_frequency', sa.Integer(), nullable=False, server_default='4'),
        sa.Column('is_double_period', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('requires_lab', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # 8. Teacher Preferences
    op.create_table(
        'teacher_preferences',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('teacher_id', sa.String(), nullable=False),
        sa.Column('preferred_days', sa.JSON(), nullable=True),
        sa.Column('unavailable_days', sa.JSON(), nullable=True),
        sa.Column('max_daily_periods', sa.Integer(), nullable=False, server_default='6'),
        sa.Column('max_consecutive_periods', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('teacher_preferences')
    op.drop_table('subject_constraints')
    op.drop_table('teacher_substitutions')
    op.drop_table('timetable_slots')
    op.drop_table('timetable_headers')
    op.drop_table('classrooms')
    op.drop_table('timetable_time_slots')
    op.drop_table('bell_schedules')
