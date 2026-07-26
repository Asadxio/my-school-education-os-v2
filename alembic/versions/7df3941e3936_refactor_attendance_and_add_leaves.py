"""refactor_attendance_and_add_leaves

Revision ID: 7df3941e3936
Revises: 5b1721faaa67
Create Date: 2026-07-19 04:24:24.843546

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7df3941e3936'
down_revision: Union[str, Sequence[str], None] = '5b1721faaa67'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Upgrade schema."""
    from alembic import context
    bind = op.get_bind()
    if bind.dialect.name == 'postgresql' and not context.is_offline_mode():
        res_a = bind.execute(sa.text("SELECT 1 FROM pg_type WHERE typname = 'attendancetype'")).fetchone()
        if not res_a:
            bind.execute(sa.text("CREATE TYPE attendancetype AS ENUM ('DAILY', 'PERIOD', 'SHIFT', 'EVENT')"))
    elif context.is_offline_mode() and bind.dialect.name == 'postgresql':
        op.execute("CREATE TYPE attendancetype AS ENUM ('DAILY', 'PERIOD', 'SHIFT', 'EVENT')")
    op.create_table('academic_calendar',
    sa.Column('date', sa.Date(), nullable=False),
    sa.Column('day_type', sa.Enum('WORKING_DAY', 'HOLIDAY', 'WEEKEND', 'EXAM_DAY', 'EVENT_DAY', 'EMERGENCY_CLOSURE', name='calendardaytype'), nullable=False),
    sa.Column('name', sa.String(), nullable=True),
    sa.Column('id', sa.String(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('created_by', sa.String(), nullable=True),
    sa.Column('updated_by', sa.String(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(), nullable=True),
    sa.Column('deleted_by', sa.String(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('academic_calendar', schema=None) as batch_op:
        batch_op.create_index('idx_calendar_tenant_date', ['tenant_id', 'date'], unique=True)
        batch_op.create_index(batch_op.f('ix_academic_calendar_date'), ['date'], unique=False)
        batch_op.create_index(batch_op.f('ix_academic_calendar_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('leave_requests',
    sa.Column('person_id', sa.String(), nullable=False),
    sa.Column('person_type', sa.Enum('STUDENT', 'EMPLOYEE', name='persontype'), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=False),
    sa.Column('end_date', sa.Date(), nullable=False),
    sa.Column('status', sa.Enum('DRAFT', 'SUBMITTED', 'APPROVED', 'REJECTED', name='leavestatus'), nullable=False),
    sa.Column('reason', sa.String(), nullable=True),
    sa.Column('approved_by', sa.String(), nullable=True),
    sa.Column('approved_at', sa.DateTime(), nullable=True),
    sa.Column('id', sa.String(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('created_by', sa.String(), nullable=True),
    sa.Column('updated_by', sa.String(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(), nullable=True),
    sa.Column('deleted_by', sa.String(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('leave_requests', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_leave_requests_person_id'), ['person_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_requests_person_type'), ['person_type'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_requests_status'), ['status'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_requests_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('attendance_corrections',
    sa.Column('attendance_record_id', sa.String(), nullable=False),
    sa.Column('old_status', sa.Enum('PRESENT', 'ABSENT', 'LATE', 'HALF_DAY', 'EXCUSED', 'LEAVE', 'HOLIDAY', name='attendancestatus'), nullable=False),
    sa.Column('new_status', sa.Enum('PRESENT', 'ABSENT', 'LATE', 'HALF_DAY', 'EXCUSED', 'LEAVE', 'HOLIDAY', name='attendancestatus'), nullable=False),
    sa.Column('reason', sa.String(), nullable=False),
    sa.Column('status', sa.Enum('PENDING', 'APPROVED', 'REJECTED', name='approvalstatus'), nullable=False),
    sa.Column('approved_by', sa.String(), nullable=True),
    sa.Column('approved_at', sa.DateTime(), nullable=True),
    sa.Column('id', sa.String(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('created_by', sa.String(), nullable=True),
    sa.Column('updated_by', sa.String(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(), nullable=True),
    sa.Column('deleted_by', sa.String(), nullable=True),
    sa.ForeignKeyConstraint(['attendance_record_id'], ['attendance_records.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('attendance_corrections', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_attendance_corrections_attendance_record_id'), ['attendance_record_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_corrections_status'), ['status'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_corrections_tenant_id'), ['tenant_id'], unique=False)

    with op.batch_alter_table('attendance_records', schema=None) as batch_op:
        batch_op.add_column(sa.Column('person_id', sa.String(), nullable=False))
        batch_op.add_column(sa.Column('person_type', sa.Enum('STUDENT', 'EMPLOYEE', name='persontype'), nullable=False))
        batch_op.add_column(sa.Column('attendance_type', sa.Enum('DAILY', 'PERIOD', 'SHIFT', 'EVENT', name='attendancetype'), nullable=False))
        batch_op.add_column(sa.Column('arrival_time', sa.Time(), nullable=True))
        batch_op.add_column(sa.Column('departure_time', sa.Time(), nullable=True))
        batch_op.add_column(sa.Column('approval_status', sa.Enum('PENDING', 'APPROVED', 'REJECTED', name='approvalstatus'), nullable=False))
        batch_op.add_column(sa.Column('approved_by', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('approved_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('academic_year_id', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('session_id', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('campus_id', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('class_id', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('section_id', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('period_id', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('version', sa.Integer(), nullable=False))
        batch_op.alter_column('date',
               existing_type=sa.VARCHAR(),
               type_=sa.Date(),
               existing_nullable=False,
               postgresql_using="date::date")
        batch_op.drop_index('ix_attendance_records_course_id')
        batch_op.drop_index('ix_attendance_records_student_id')
        batch_op.create_index('idx_attendance_tenant_class_section', ['tenant_id', 'date', 'class_id', 'section_id'], unique=False)
        batch_op.create_index('idx_attendance_tenant_date_person', ['tenant_id', 'date', 'person_id', 'person_type'], unique=False)
        batch_op.create_index('idx_attendance_tenant_type_status', ['tenant_id', 'date', 'person_type', 'status'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_academic_year_id'), ['academic_year_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_approval_status'), ['approval_status'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_attendance_type'), ['attendance_type'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_campus_id'), ['campus_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_class_id'), ['class_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_date'), ['date'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_period_id'), ['period_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_person_id'), ['person_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_person_type'), ['person_type'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_section_id'), ['section_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_session_id'), ['session_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_records_status'), ['status'], unique=False)
        batch_op.create_foreign_key('fk_attendance_records_section_id', 'academic_sections', ['section_id'], ['id'])
        batch_op.create_foreign_key('fk_attendance_records_campus_id', 'campuses', ['campus_id'], ['id'])
        batch_op.create_foreign_key('fk_attendance_records_session_id', 'academic_sessions', ['session_id'], ['id'])
        batch_op.create_foreign_key('fk_attendance_records_academic_year_id', 'academic_years', ['academic_year_id'], ['id'])
        batch_op.create_foreign_key('fk_attendance_records_class_id', 'academic_classes', ['class_id'], ['id'])
        batch_op.drop_column('course_id')
        batch_op.drop_column('student_id')


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('attendance_records', schema=None) as batch_op:
        batch_op.add_column(sa.Column('student_id', sa.VARCHAR(), nullable=False))
        batch_op.add_column(sa.Column('course_id', sa.VARCHAR(), nullable=False))
        batch_op.drop_constraint('fk_attendance_records_class_id', type_='foreignkey')
        batch_op.drop_constraint('fk_attendance_records_academic_year_id', type_='foreignkey')
        batch_op.drop_constraint('fk_attendance_records_session_id', type_='foreignkey')
        batch_op.drop_constraint('fk_attendance_records_campus_id', type_='foreignkey')
        batch_op.drop_constraint('fk_attendance_records_section_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_attendance_records_status'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_session_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_section_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_person_type'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_person_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_period_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_date'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_class_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_campus_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_attendance_type'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_approval_status'))
        batch_op.drop_index(batch_op.f('ix_attendance_records_academic_year_id'))
        batch_op.drop_index('idx_attendance_tenant_type_status')
        batch_op.drop_index('idx_attendance_tenant_date_person')
        batch_op.drop_index('idx_attendance_tenant_class_section')
        batch_op.create_index('ix_attendance_records_student_id', ['student_id'], unique=False)
        batch_op.create_index('ix_attendance_records_course_id', ['course_id'], unique=False)
        batch_op.alter_column('date',
               existing_type=sa.Date(),
               type_=sa.VARCHAR(),
               existing_nullable=False)
        batch_op.drop_column('version')
        batch_op.drop_column('period_id')
        batch_op.drop_column('section_id')
        batch_op.drop_column('class_id')
        batch_op.drop_column('campus_id')
        batch_op.drop_column('session_id')
        batch_op.drop_column('academic_year_id')
        batch_op.drop_column('approved_at')
        batch_op.drop_column('approved_by')
        batch_op.drop_column('approval_status')
        batch_op.drop_column('departure_time')
        batch_op.drop_column('arrival_time')
        batch_op.drop_column('attendance_type')
        batch_op.drop_column('person_type')
        batch_op.drop_column('person_id')

    with op.batch_alter_table('attendance_corrections', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_attendance_corrections_tenant_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_corrections_status'))
        batch_op.drop_index(batch_op.f('ix_attendance_corrections_attendance_record_id'))

    op.drop_table('attendance_corrections')
    with op.batch_alter_table('leave_requests', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_leave_requests_tenant_id'))
        batch_op.drop_index(batch_op.f('ix_leave_requests_status'))
        batch_op.drop_index(batch_op.f('ix_leave_requests_person_type'))
        batch_op.drop_index(batch_op.f('ix_leave_requests_person_id'))

    op.drop_table('leave_requests')
    with op.batch_alter_table('academic_calendar', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_academic_calendar_tenant_id'))
        batch_op.drop_index(batch_op.f('ix_academic_calendar_date'))
        batch_op.drop_index('idx_calendar_tenant_date')

    op.drop_table('academic_calendar')
    # ### end Alembic commands ###
