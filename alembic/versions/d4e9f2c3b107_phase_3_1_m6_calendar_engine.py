"""phase_3_1_m6_calendar_engine

Revision ID: d4e9f2c3b107
Revises: c7f3a8b2d091
Create Date: 2026-08-04

Milestone 6 — Calendar Engine
  NEW: academics_calendars
  NEW: academics_working_days
  NEW: academics_holidays
  NEW: academics_calendar_events
  NEW: academics_calendar_event_exceptions
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'd4e9f2c3b107'
down_revision: Union[str, Sequence[str], None] = 'c7f3a8b2d091'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Shared audit columns (applied to every M6 table)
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
    # ── academics_calendars ───────────────────────────────────────────────────
    op.create_table(
        'academics_calendars',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('name',             sa.String(), nullable=False),
        sa.Column('description',      sa.String(), nullable=True),
        sa.Column('status',           sa.String(), nullable=False, server_default='DRAFT'),
        sa.Column('start_date',       sa.DateTime(), nullable=False),
        sa.Column('end_date',         sa.DateTime(), nullable=False),
        sa.Column('default_working_days', sa.String(), nullable=True),
        sa.Column('default_start_time',   sa.String(), nullable=True),
        sa.Column('default_end_time',     sa.String(), nullable=True),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['academic_year_id'], ['academics_years.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        # Only one calendar name per (tenant, year); service layer enforces one PUBLISHED
        sa.UniqueConstraint('tenant_id', 'academic_year_id', 'name',    name='uq_calendar_year_name'),
    )
    op.create_index('ix_cal_tenant_year',   'academics_calendars', ['tenant_id', 'academic_year_id'])
    op.create_index('ix_cal_tenant_status', 'academics_calendars', ['tenant_id', 'status'])

    # ── academics_working_days ────────────────────────────────────────────────
    op.create_table(
        'academics_working_days',
        sa.Column('id',          sa.String(), primary_key=True),
        sa.Column('calendar_id', sa.String(), nullable=False),
        sa.Column('date',        sa.DateTime(), nullable=False),
        sa.Column('day_of_week', sa.String(), nullable=False),
        sa.Column('day_type',    sa.String(), nullable=False, server_default='REGULAR'),
        sa.Column('start_time',  sa.String(), nullable=True),
        sa.Column('end_time',    sa.String(), nullable=True),
        sa.Column('notes',       sa.String(), nullable=True),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['calendar_id'], ['academics_calendars.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'calendar_id', 'date', name='uq_working_day_calendar_date'),
    )
    op.create_index('ix_wd_tenant_calendar', 'academics_working_days', ['tenant_id', 'calendar_id'])
    op.create_index('ix_wd_tenant_date',     'academics_working_days', ['tenant_id', 'date'])

    # ── academics_holidays ────────────────────────────────────────────────────
    op.create_table(
        'academics_holidays',
        sa.Column('id',           sa.String(), primary_key=True),
        sa.Column('calendar_id',  sa.String(), nullable=False),
        sa.Column('name',         sa.String(), nullable=False),
        sa.Column('start_date',   sa.DateTime(), nullable=False),
        sa.Column('end_date',     sa.DateTime(), nullable=False),
        sa.Column('holiday_type', sa.String(), nullable=False, server_default='SCHOOL'),
        sa.Column('is_optional',  sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('notes',        sa.String(), nullable=True),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['calendar_id'], ['academics_calendars.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'calendar_id', 'name', 'start_date',
                            name='uq_holiday_calendar_name_date'),
    )
    op.create_index('ix_hol_tenant_calendar',   'academics_holidays', ['tenant_id', 'calendar_id'])
    op.create_index('ix_hol_tenant_start_date', 'academics_holidays', ['tenant_id', 'start_date'])
    op.create_index('ix_hol_type',              'academics_holidays', ['tenant_id', 'holiday_type'])

    # ── academics_calendar_events ─────────────────────────────────────────────
    op.create_table(
        'academics_calendar_events',
        sa.Column('id',                  sa.String(), primary_key=True),
        sa.Column('calendar_id',         sa.String(), nullable=False),
        sa.Column('title',               sa.String(), nullable=False),
        sa.Column('description',         sa.String(), nullable=True),
        sa.Column('event_type',          sa.String(), nullable=False, server_default='OTHER'),
        sa.Column('start_datetime',      sa.DateTime(), nullable=False),
        sa.Column('end_datetime',        sa.DateTime(), nullable=False),
        sa.Column('location',            sa.String(), nullable=True),
        sa.Column('academic_class_id',   sa.String(), nullable=True),
        sa.Column('section_id',          sa.String(), nullable=True),
        sa.Column('status',              sa.String(), nullable=False, server_default='DRAFT'),
        sa.Column('recurrence_type',     sa.String(), nullable=False, server_default='ONE_TIME'),
        sa.Column('recurrence_end_date', sa.DateTime(), nullable=True),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['calendar_id'], ['academics_calendars.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'calendar_id', 'title', 'start_datetime',
                            name='uq_calendar_event_calendar_title_start'),
    )
    op.create_index('ix_ce_tenant_calendar',    'academics_calendar_events', ['tenant_id', 'calendar_id'])
    op.create_index('ix_ce_tenant_start',       'academics_calendar_events', ['tenant_id', 'start_datetime'])
    op.create_index('ix_ce_tenant_type',        'academics_calendar_events', ['tenant_id', 'event_type'])
    op.create_index('ix_ce_tenant_status',      'academics_calendar_events', ['tenant_id', 'status'])
    op.create_index('ix_ce_class',              'academics_calendar_events', ['tenant_id', 'academic_class_id'])
    op.create_index('ix_ce_section',            'academics_calendar_events', ['tenant_id', 'section_id'])

    # ── academics_calendar_event_exceptions ───────────────────────────────────
    op.create_table(
        'academics_calendar_event_exceptions',
        sa.Column('id',                  sa.String(), primary_key=True),
        sa.Column('event_id',            sa.String(), nullable=False),
        sa.Column('occurrence_date',     sa.DateTime(), nullable=False),
        sa.Column('exception_type',      sa.String(), nullable=False),
        sa.Column('new_start_datetime',  sa.DateTime(), nullable=True),
        sa.Column('new_end_datetime',    sa.DateTime(), nullable=True),
        sa.Column('reason',              sa.String(), nullable=True),
        *_audit_cols(),
        sa.ForeignKeyConstraint(['event_id'], ['academics_calendar_events.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'event_id', 'occurrence_date',
                            name='uq_event_exception_event_date'),
    )
    op.create_index('ix_cee_tenant_event', 'academics_calendar_event_exceptions',
                    ['tenant_id', 'event_id'])
    op.create_index('ix_cee_occurrence',   'academics_calendar_event_exceptions',
                    ['tenant_id', 'occurrence_date'])


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_cee_occurrence")
    op.execute("DROP INDEX IF EXISTS ix_cee_tenant_event")
    op.drop_table('academics_calendar_event_exceptions')

    op.execute("DROP INDEX IF EXISTS ix_ce_section")
    op.execute("DROP INDEX IF EXISTS ix_ce_class")
    op.execute("DROP INDEX IF EXISTS ix_ce_tenant_status")
    op.execute("DROP INDEX IF EXISTS ix_ce_tenant_type")
    op.execute("DROP INDEX IF EXISTS ix_ce_tenant_start")
    op.execute("DROP INDEX IF EXISTS ix_ce_tenant_calendar")
    op.drop_table('academics_calendar_events')

    op.execute("DROP INDEX IF EXISTS ix_hol_type")
    op.execute("DROP INDEX IF EXISTS ix_hol_tenant_start_date")
    op.execute("DROP INDEX IF EXISTS ix_hol_tenant_calendar")
    op.drop_table('academics_holidays')

    op.execute("DROP INDEX IF EXISTS ix_wd_tenant_date")
    op.execute("DROP INDEX IF EXISTS ix_wd_tenant_calendar")
    op.drop_table('academics_working_days')

    op.execute("DROP INDEX IF EXISTS ix_cal_tenant_status")
    op.execute("DROP INDEX IF EXISTS ix_cal_tenant_year")
    op.drop_table('academics_calendars')
