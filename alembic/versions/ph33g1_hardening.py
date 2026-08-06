"""phase_3_3_gate1_production_hardening

Revision ID: ph33g1_hardening
Revises: st4b95523969
Create Date: 2026-08-02 00:00:00.000000

Gate 1 Production Hardening:
1. HR employees - add tenant_id, soft delete, audit columns
2. Finance V2 models - add tenant_id to all 18 tables
3. Auth credentials - add password_hash_algorithm for bcrypt migration path
4. Performance indexes - outbox, audit, inbox, IAM, admissions

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'ph33g1_hardening'
down_revision: Union[str, Sequence[str], None] = 'st4b95523969'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ─── 1. HR Employees: add tenant_id + soft delete ─────────────────────────
    with op.batch_alter_table('hr_employees') as batch_op:
        batch_op.add_column(sa.Column('tenant_id', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'))
        batch_op.add_column(sa.Column('deleted_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('deleted_by', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('created_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=True))
        batch_op.create_index('ix_hr_employees_tenant_id', ['tenant_id'])
        batch_op.create_index('ix_hr_employees_tenant_email', ['tenant_id', 'email'])

    # ─── 2. Auth Credentials: add hash algorithm column for bcrypt migration ───
    # NOTE: The bcrypt migration itself is Gate 2. This column enables the staged path.
    with op.batch_alter_table('users_credentials', schema=None) as batch_op:
        batch_op.add_column(sa.Column(
            'password_hash_algorithm',
            sa.String(20),
            nullable=False,
            server_default='sha256'
        ))

    # ─── 3. Finance V2 Models: add tenant_id ──────────────────────────────────
    # These tables were created without tenant_id — critical data isolation gap.
    finance_v2_tables = [
        'finance_fiscal_years',
        'finance_fiscal_periods',
        'finance_chart_of_accounts',
        'finance_journal_entries',
        'finance_journal_lines',
        'finance_ar_invoices',
        'finance_ar_invoice_lines',
        'finance_ar_payments',
        'finance_ap_bills',
        'finance_ap_payments',
        'finance_bank_accounts',
        'finance_bank_transactions',
        'finance_budgets',
        'finance_budget_lines',
        'finance_tax_configs',
        'finance_payroll_runs',
        'finance_payslips',
        'finance_financial_events',
    ]

    for table_name in finance_v2_tables:
        try:
            with op.batch_alter_table(table_name) as batch_op:
                batch_op.add_column(sa.Column('tenant_id', sa.String(100), nullable=True))
                batch_op.create_index(f'ix_{table_name}_tenant_id', ['tenant_id'])
        except Exception:
            # Table may not exist yet in all environments — skip gracefully
            pass

    # ─── 4. Performance Indexes ───────────────────────────────────────────────

    # Outbox worker polling index (processed + created_at)
    try:
        with op.batch_alter_table('outbox_messages') as batch_op:
            batch_op.create_index('ix_outbox_processed_created', ['processed', 'created_at'])
    except Exception:
        pass

    # Audit log time-range and entity queries
    try:
        with op.batch_alter_table('audit_logs') as batch_op:
            batch_op.create_index('ix_audit_logs_tenant_timestamp', ['tenant_id', 'timestamp'])
            batch_op.create_index('ix_audit_logs_entity', ['entity_name', 'entity_id'])
    except Exception:
        pass

    # Inbox idempotency lookup
    try:
        with op.batch_alter_table('platform_inbox') as batch_op:
            batch_op.create_index('ix_platform_inbox_consumer_status', ['consumer', 'status'])
    except Exception:
        pass

    # IAM tables missing tenant_id indexes
    iam_tables_needing_tenant_idx = [
        'users_credentials',
        'user_emergency_contacts',
        'user_backup_codes',
        'user_trusted_devices',
        'users_sessions',
        'auth_permission_categories',
        'auth_permission_groups',
        'auth_permissions',
        'auth_roles',
        'platform_audit_logs',
    ]
    for tbl in iam_tables_needing_tenant_idx:
        try:
            with op.batch_alter_table(tbl) as batch_op:
                batch_op.create_index(f'ix_{tbl}_tenant_id', ['tenant_id'])
        except Exception:
            pass  # May already exist or table may not have tenant_id

    # Admissions tables missing tenant_id indexes
    admissions_tables = [
        'admission_cycles',
        'admission_rounds',
        'admission_forms',
        'admission_form_fields',
        'admission_form_rules',
        'admissions_applications',
    ]
    for tbl in admissions_tables:
        try:
            with op.batch_alter_table(tbl) as batch_op:
                batch_op.create_index(f'ix_{tbl}_tenant_id', ['tenant_id'])
        except Exception:
            pass

    # Hostel FK indexes
    try:
        with op.batch_alter_table('hostel_rooms') as batch_op:
            batch_op.create_index('ix_hostel_rooms_building_id', ['building_id'])
    except Exception:
        pass

    try:
        with op.batch_alter_table('hostel_messes') as batch_op:
            batch_op.create_index('ix_hostel_messes_building_id', ['building_id'])
    except Exception:
        pass


def downgrade() -> None:
    # Remove finance V2 tenant_id columns
    finance_v2_tables = [
        'finance_fiscal_years', 'finance_fiscal_periods', 'finance_chart_of_accounts',
        'finance_journal_entries', 'finance_journal_lines', 'finance_ar_invoices',
        'finance_ar_invoice_lines', 'finance_ar_payments', 'finance_ap_bills',
        'finance_ap_payments', 'finance_bank_accounts', 'finance_bank_transactions',
        'finance_budgets', 'finance_budget_lines', 'finance_tax_configs',
        'finance_payroll_runs', 'finance_payslips', 'finance_financial_events',
    ]
    for table_name in finance_v2_tables:
        try:
            with op.batch_alter_table(table_name) as batch_op:
                batch_op.drop_index(f'ix_{table_name}_tenant_id')
                batch_op.drop_column('tenant_id')
        except Exception:
            pass

    # Remove HR columns
    with op.batch_alter_table('hr_employees') as batch_op:
        batch_op.drop_index('ix_hr_employees_tenant_email')
        batch_op.drop_index('ix_hr_employees_tenant_id')
        batch_op.drop_column('updated_at')
        batch_op.drop_column('created_at')
        batch_op.drop_column('deleted_by')
        batch_op.drop_column('deleted_at')
        batch_op.drop_column('is_deleted')
        batch_op.drop_column('tenant_id')

    # Remove auth credential algorithm column
    with op.batch_alter_table('users_credentials') as batch_op:
        batch_op.drop_column('password_hash_algorithm')

    # Remove performance indexes
    for tbl, idx in [
        ('outbox_messages', 'ix_outbox_processed_created'),
        ('audit_logs', 'ix_audit_logs_tenant_timestamp'),
        ('audit_logs', 'ix_audit_logs_entity'),
        ('platform_inbox', 'ix_platform_inbox_consumer_status'),
        ('hostel_rooms', 'ix_hostel_rooms_building_id'),
        ('hostel_messes', 'ix_hostel_messes_building_id'),
    ]:
        try:
            with op.batch_alter_table(tbl) as batch_op:
                batch_op.drop_index(idx)
        except Exception:
            pass
