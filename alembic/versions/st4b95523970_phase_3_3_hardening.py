"""phase_3_3_hardening

Revision ID: st4b95523970
Revises: 2b8f6c1234ea
Create Date: 2026-08-05 02:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'st4b95523970'
down_revision: Union[str, Sequence[str], None] = '2b8f6c1234ea'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create attendance_corrections table
    op.create_table(
        'attendance_corrections',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('attendance_record_id', sa.String(), nullable=False),
        sa.Column('old_status', sa.String(), nullable=False),
        sa.Column('new_status', sa.String(), nullable=False),
        sa.Column('reason', sa.String(), nullable=False),
        sa.Column('requested_by', sa.String(), nullable=False),
        sa.Column('approved_by', sa.String(), nullable=True),
        sa.Column('approved_at', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(), nullable=False, server_default='PENDING'),
        
        # Soft delete & auditing
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('0')),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_attendance_corrections_record_id', 'attendance_corrections', ['attendance_record_id'])
    op.create_index('ix_attendance_corrections_tenant_id', 'attendance_corrections', ['tenant_id'])

    # 2. Create attendance_device_queue table
    op.create_table(
        'attendance_device_queue',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('device_id', sa.String(), nullable=False),
        sa.Column('scan_sequence', sa.Integer(), nullable=False),
        sa.Column('rfid_card_id', sa.String(), nullable=False),
        sa.Column('scan_time', sa.DateTime(), nullable=False),
        sa.Column('sync_status', sa.String(), nullable=False, server_default='PENDING'),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_sync_at', sa.DateTime(), nullable=True),
        sa.Column('device_timestamp', sa.DateTime(), nullable=True),
        sa.Column('server_timestamp', sa.DateTime(), nullable=True),
        
        # Soft delete & auditing
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('0')),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('device_id', 'scan_sequence', 'tenant_id', name='uq_device_sequence')
    )
    op.create_index('ix_attendance_device_queue_tenant_id', 'attendance_device_queue', ['tenant_id'])

    # 3. Create exam_moderation_requests table
    op.create_table(
        'exam_moderation_requests',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('exam_session_id', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False, server_default='SUBMITTED'),
        sa.Column('reviewed_by', sa.String(), nullable=True),
        sa.Column('approved_by', sa.String(), nullable=True),
        
        # Soft delete & auditing
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('0')),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_exam_moderation_requests_session_id', 'exam_moderation_requests', ['exam_session_id'])
    op.create_index('ix_exam_moderation_requests_tenant_id', 'exam_moderation_requests', ['tenant_id'])

    # 4. Create gpa_audit_history table
    op.create_table(
        'gpa_audit_history',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('student_id', sa.String(), nullable=False),
        sa.Column('academic_year_id', sa.String(), nullable=False),
        sa.Column('old_gpa', sa.Float(), nullable=True),
        sa.Column('new_gpa', sa.Float(), nullable=True),
        sa.Column('reason', sa.String(), nullable=False),
        sa.Column('calculated_by', sa.String(), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        
        # Soft delete & auditing
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('0')),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('updated_by', sa.String(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_gpa_audit_history_student_id', 'gpa_audit_history', ['student_id'])
    op.create_index('ix_gpa_audit_history_academic_year', 'gpa_audit_history', ['academic_year_id'])
    op.create_index('ix_gpa_audit_history_tenant_id', 'gpa_audit_history', ['tenant_id'])


def downgrade() -> None:
    op.drop_table('gpa_audit_history')
    op.drop_table('exam_moderation_requests')
    op.drop_table('attendance_device_queue')
    op.drop_table('attendance_corrections')
