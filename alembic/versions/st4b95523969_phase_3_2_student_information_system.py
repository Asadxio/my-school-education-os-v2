"""phase_3_2_student_information_system

Revision ID: st4b95523969
Revises: ad4b95523969
Create Date: 2026-08-02 02:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'st4b95523969'
down_revision: Union[str, Sequence[str], None] = 'ad4b95523969'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # 1. Add new columns to students_enrollment
    op.add_column('students_enrollment', sa.Column('registration_number', sa.String(50), nullable=True))
    op.add_column('students_enrollment', sa.Column('rfid_card_id', sa.String(50), nullable=True))
    op.add_column('students_enrollment', sa.Column('barcode_id', sa.String(50), nullable=True))
    op.add_column('students_enrollment', sa.Column('qr_code_id', sa.String(50), nullable=True))
    op.add_column('students_enrollment', sa.Column('biometric_id', sa.String(50), nullable=True))
    op.add_column('students_enrollment', sa.Column('face_recognition_id', sa.String(100), nullable=True))
    op.add_column('students_enrollment', sa.Column('government_id', sa.String(50), nullable=True))
    op.add_column('students_enrollment', sa.Column('passport_number', sa.String(50), nullable=True))
    op.add_column('students_enrollment', sa.Column('visa_number', sa.String(50), nullable=True))
    op.add_column('students_enrollment', sa.Column('aadhaar_number', sa.String(50), nullable=True))
    op.add_column('students_enrollment', sa.Column('photo_key', sa.String(255), nullable=True))
    op.add_column('students_enrollment', sa.Column('signature_key', sa.String(255), nullable=True))

    # 2. Add columns to guardian_students
    op.add_column('guardian_students', sa.Column('pickup_authorized', sa.Boolean(), server_default='1', nullable=False))
    op.add_column('guardian_students', sa.Column('emergency_priority', sa.Integer(), server_default='1', nullable=False))
    op.add_column('guardian_students', sa.Column('legal_custody', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('guardian_students', sa.Column('financial_responsibility', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('guardian_students', sa.Column('medical_authority', sa.Boolean(), server_default='0', nullable=False))

    # 3. Add columns to student_medical_records
    op.add_column('student_medical_records', sa.Column('insurance_policy_number', sa.String(100), nullable=True))
    op.add_column('student_medical_records', sa.Column('insurance_provider', sa.String(100), nullable=True))
    op.add_column('student_medical_records', sa.Column('primary_doctor_name', sa.String(100), nullable=True))
    op.add_column('student_medical_records', sa.Column('primary_doctor_phone', sa.String(50), nullable=True))
    op.add_column('student_medical_records', sa.Column('disability_details', sa.String(255), nullable=True))
    op.add_column('student_medical_records', sa.Column('special_needs_details', sa.String(255), nullable=True))
    op.add_column('student_medical_records', sa.Column('medication_details', sa.String(255), nullable=True))

    # 4. student_addresses
    op.create_table(
        'student_addresses',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('address_type', sa.String(20), nullable=False),
        sa.Column('address_line1', sa.String(255), nullable=False),
        sa.Column('village', sa.String(100), nullable=True),
        sa.Column('district', sa.String(100), nullable=True),
        sa.Column('state', sa.String(100), nullable=False),
        sa.Column('country', sa.String(100), nullable=False, server_default='India'),
        sa.Column('postal_code', sa.String(20), nullable=False),
        sa.Column('gps_lat', sa.Numeric(9, 6), nullable=True),
        sa.Column('gps_lng', sa.Numeric(9, 6), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 5. student_academic_years
    op.create_table(
        'student_academic_years',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('academic_year', sa.String(20), nullable=False),
        sa.Column('is_current', sa.Boolean(), server_default='1', nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 6. student_section_history
    op.create_table(
        'student_section_history',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('section_id', sa.String(36), sa.ForeignKey('academics_sections.id', ondelete='CASCADE'), nullable=False),
        sa.Column('assigned_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 7. student_program_enrollments
    op.create_table(
        'student_program_enrollments',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('program_name', sa.String(100), nullable=False),
        sa.Column('enrolled_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 8. student_advisor_assignments
    op.create_table(
        'student_advisor_assignments',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('advisor_id', sa.String(36), nullable=False),
        sa.Column('assigned_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 9. student_promotion_history
    op.create_table(
        'student_promotion_history',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('from_section_id', sa.String(36), sa.ForeignKey('academics_sections.id', ondelete='SET NULL'), nullable=True),
        sa.Column('to_section_id', sa.String(36), sa.ForeignKey('academics_sections.id', ondelete='CASCADE'), nullable=False),
        sa.Column('academic_year', sa.String(20), nullable=False),
        sa.Column('promoted_at', sa.DateTime(), nullable=False),
        sa.Column('promoted_by', sa.String(36), nullable=False),
        sa.Column('rule_applied', sa.String(100), nullable=True),
        sa.Column('is_rolled_back', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 10. student_transfers
    op.create_table(
        'student_transfers',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('transfer_type', sa.String(20), nullable=False),
        sa.Column('from_campus_id', sa.String(36), nullable=True),
        sa.Column('to_campus_id', sa.String(36), nullable=True),
        sa.Column('transfer_date', sa.DateTime(), nullable=False),
        sa.Column('reason', sa.String(255), nullable=True),
        sa.Column('approved_by', sa.String(36), nullable=False),
        sa.Column('tc_issued', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('tc_number', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 11. student_extracurriculars
    op.create_table(
        'student_extracurriculars',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('category', sa.String(20), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('role', sa.String(50), nullable=False, server_default='MEMBER'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 12. student_timeline
    op.create_table(
        'student_timeline',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('event_type', sa.String(50), nullable=False),
        sa.Column('title', sa.String(150), nullable=False),
        sa.Column('description', sa.String(255), nullable=False),
        sa.Column('recorded_at', sa.DateTime(), nullable=False),
        sa.Column('recorded_by', sa.String(36), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 13. student_discipline_logs
    op.create_table(
        'student_discipline_logs',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('student_id', sa.String(36), sa.ForeignKey('students_enrollment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('action_type', sa.String(20), nullable=False),
        sa.Column('behavior_points', sa.Integer(), server_default='0', nullable=False),
        sa.Column('remarks', sa.String(255), nullable=False),
        sa.Column('recorded_by', sa.String(36), nullable=False),
        sa.Column('recorded_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # ─── Performance Indexes for all Phase 3.2 tables ───────────────────────────

    # Per-tenant admission number uniqueness
    op.create_unique_constraint(
        'uq_students_admission_number_tenant',
        'students_enrollment',
        ['admission_number', 'tenant_id']
    )

    # Tenant indexes on new child tables
    for table in [
        'student_addresses', 'student_academic_years', 'student_section_history',
        'student_program_enrollments', 'student_advisor_assignments',
        'student_promotion_history', 'student_transfers', 'student_extracurriculars',
        'student_timeline', 'student_discipline_logs',
    ]:
        op.create_index(f'ix_{table}_tenant_id', table, ['tenant_id'])
        op.create_index(f'ix_{table}_student_id', table, ['student_id'])

    # Composite index for timeline retrieval (student+time, most common query)
    op.create_index(
        'ix_student_timeline_student_recorded_at',
        'student_timeline',
        ['student_id', 'recorded_at']
    )

    # Index for promotion rollback query (student_id + is_rolled_back)
    op.create_index(
        'ix_student_promotion_history_rollback',
        'student_promotion_history',
        ['student_id', 'is_rolled_back']
    )


def downgrade() -> None:
    # Drop indexes before dropping tables
    op.drop_index('ix_student_promotion_history_rollback', table_name='student_promotion_history')
    op.drop_index('ix_student_timeline_student_recorded_at', table_name='student_timeline')
    for table in [
        'student_discipline_logs', 'student_timeline', 'student_extracurriculars',
        'student_transfers', 'student_promotion_history', 'student_advisor_assignments',
        'student_program_enrollments', 'student_section_history',
        'student_academic_years', 'student_addresses',
    ]:
        op.drop_index(f'ix_{table}_student_id', table_name=table)
        op.drop_index(f'ix_{table}_tenant_id', table_name=table)

    op.drop_constraint('uq_students_admission_number_tenant', 'students_enrollment', type_='unique')

    op.drop_table('student_discipline_logs')
    op.drop_table('student_timeline')
    op.drop_table('student_extracurriculars')
    op.drop_table('student_transfers')
    op.drop_table('student_promotion_history')
    op.drop_table('student_advisor_assignments')
    op.drop_table('student_program_enrollments')
    op.drop_table('student_section_history')
    op.drop_table('student_academic_years')
    op.drop_table('student_addresses')
    op.drop_column('student_medical_records', 'medication_details')
    op.drop_column('student_medical_records', 'special_needs_details')
    op.drop_column('student_medical_records', 'disability_details')
    op.drop_column('student_medical_records', 'primary_doctor_phone')
    op.drop_column('student_medical_records', 'primary_doctor_name')
    op.drop_column('student_medical_records', 'insurance_provider')
    op.drop_column('student_medical_records', 'insurance_policy_number')
    op.drop_column('guardian_students', 'medical_authority')
    op.drop_column('guardian_students', 'financial_responsibility')
    op.drop_column('guardian_students', 'legal_custody')
    op.drop_column('guardian_students', 'emergency_priority')
    op.drop_column('guardian_students', 'pickup_authorized')
    op.drop_column('students_enrollment', 'signature_key')
    op.drop_column('students_enrollment', 'photo_key')
    op.drop_column('students_enrollment', 'aadhaar_number')
    op.drop_column('students_enrollment', 'visa_number')
    op.drop_column('students_enrollment', 'passport_number')
    op.drop_column('students_enrollment', 'government_id')
    op.drop_column('students_enrollment', 'face_recognition_id')
    op.drop_column('students_enrollment', 'biometric_id')
    op.drop_column('students_enrollment', 'qr_code_id')
    op.drop_column('students_enrollment', 'barcode_id')
    op.drop_column('students_enrollment', 'rfid_card_id')
    op.drop_column('students_enrollment', 'registration_number')
