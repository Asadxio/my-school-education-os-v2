"""phase_3_1_m6_hardening_calendar

Revision ID: e5f1a9d4c208
Revises: d4e9f2c3b107
Create Date: 2026-08-04

M6 Hardening Pass — additive schema changes only:
  AcademicCalendarDB : +timezone (IANA timezone string, default 'UTC')
  AcademicCalendarDB : +tags     (comma-separated search tags, nullable)
"""

from typing import Sequence, Union
from alembic import op

revision: str = 'e5f1a9d4c208'
down_revision: Union[str, Sequence[str], None] = 'd4e9f2c3b107'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Raw ALTER TABLE avoids FK reflection issues in SQLite test environment
    op.execute("ALTER TABLE academics_calendars ADD COLUMN timezone VARCHAR NOT NULL DEFAULT 'UTC'")
    op.execute("ALTER TABLE academics_calendars ADD COLUMN tags VARCHAR")


def downgrade() -> None:
    from sqlalchemy import text
    conn = op.get_bind()
    if conn.dialect.name == 'sqlite':
        conn.execute(text("""
            CREATE TABLE _cal_tmp AS
            SELECT id, academic_year_id, name, description, status,
                   start_date, end_date,
                   default_working_days, default_start_time, default_end_time,
                   tenant_id, created_at, updated_at, created_by, updated_by,
                   deleted_at, deleted_by, is_deleted, version
            FROM academics_calendars
        """))
        conn.execute(text("DROP TABLE academics_calendars"))
        conn.execute(text("ALTER TABLE _cal_tmp RENAME TO academics_calendars"))
    else:
        op.execute("ALTER TABLE academics_calendars DROP COLUMN tags")
        op.execute("ALTER TABLE academics_calendars DROP COLUMN timezone")
