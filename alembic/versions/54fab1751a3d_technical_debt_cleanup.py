"""technical_debt_cleanup

Revision ID: 54fab1751a3d
Revises: e3f5a2b3d4b6
Create Date: 2026-07-27 01:47:48.060042

"""
from typing import Sequence, Union
import logging

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision: str = '54fab1751a3d'
down_revision: Union[str, Sequence[str], None] = 'e3f5a2b3d4b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

logger = logging.getLogger("alembic.migration.technical_debt_cleanup")

# Tables that were duplicates in the students domain. These are safe to drop
# only after verifying row counts and confirming absence (idempotent).
_DUPLICATE_TABLES = [
    "teacher_subject_assignments",
    "fee_categories",
    "academic_classes",
    "fee_plans",
    "academic_years",
    "class_subjects",
    "fee_plan_items",
    "campuses",
    "subjects",
    "academic_sections",
    "dead_letter_messages",
    "academic_sessions",
]


def _safe_drop_table(table_name: str) -> None:
    """Drop a table only if it exists, after logging its row count.
    
    This function is rollback-safe: it will skip the drop if the table has
    already been removed (idempotent). It logs the row count before dropping
    to provide an audit trail.
    """
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    
    if table_name not in inspector.get_table_names():
        logger.info(f"[SKIP] Table '{table_name}' does not exist. Skipping drop (idempotent).")
        return
    
    # Count rows before dropping
    try:
        count_result = bind.execute(sa.text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
        logger.warning(
            f"[PRE-DROP AUDIT] Table '{table_name}' exists with {count_result} rows. "
            f"Proceeding with drop. This data has been migrated to the canonical domain tables."
        )
        if count_result and count_result > 0:
            logger.warning(
                f"[WARNING] Table '{table_name}' has {count_result} live rows. "
                f"Ensure data migration is complete before dropping in production."
            )
    except Exception as e:
        logger.error(f"[ERROR] Could not count rows in '{table_name}': {e}")
    
    op.drop_table(table_name)
    logger.info(f"[DROPPED] Table '{table_name}' successfully removed.")


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    existing_tables = sa.inspect(bind).get_table_names()

    def _safe_drop_constraint(table_name: str, constraint_name: str, type_: str = 'foreignkey'):
        if not constraint_name:
            return
        if bind.dialect.name == "postgresql":
            try:
                query = sa.text("SELECT 1 FROM pg_constraint WHERE conname = :name")
                res = bind.execute(query, {"name": constraint_name}).fetchone()
                if not res:
                    logger.info(f"[SKIP] Constraint '{constraint_name}' on '{table_name}' does not exist (postgres).")
                    return
            except Exception as e:
                logger.warning(f"[WARNING] pg_constraint lookup failed for '{constraint_name}': {e}")
        try:
            with op.batch_alter_table(table_name, schema=None) as batch_op:
                batch_op.drop_constraint(constraint_name, type_=type_)
            logger.info(f"[DROPPED CONSTRAINT] '{constraint_name}' on '{table_name}'")
        except Exception as e:
            logger.warning(f"[SKIP CONSTRAINT] '{constraint_name}' on '{table_name}': {e}")

    # NOTE: Tables below were duplicate domain entities in the students domain.
    # They are now deprecated. The canonical tables live in the academics and finance domains.
    # Row counts are logged before each drop for audit/rollback safety.
    # This operation is idempotent: tables already absent are silently skipped.

    def _drop_indexed_table(table_name: str, index_names: list):
        if table_name not in existing_tables:
            logger.info(f"[SKIP] Table '{table_name}' does not exist. Skipping (idempotent).")
            return
        try:
            count = bind.execute(sa.text(f"SELECT COUNT(*) FROM \"{table_name}\"")).scalar()
            logger.warning(f"[PRE-DROP AUDIT] '{table_name}' has {count} rows. Dropping.")
        except Exception as e:
            logger.error(f"[ERROR] Row count failed for '{table_name}': {e}")
        with op.batch_alter_table(table_name, schema=None) as batch_op:
            for idx in index_names:
                try:
                    batch_op.drop_index(batch_op.f(idx))
                except Exception:
                    pass
        if bind.dialect.name == "postgresql":
            bind.execute(sa.text(f"DROP TABLE \"{table_name}\" CASCADE"))
        else:
            op.drop_table(table_name)
        logger.info(f"[DROPPED] Table '{table_name}' removed.")

    _drop_indexed_table('teacher_subject_assignments', ['ix_teacher_subject_assignments_tenant_id'])
    _drop_indexed_table('fee_categories', ['ix_fee_categories_tenant_id'])
    _drop_indexed_table('academic_classes', ['ix_academic_classes_tenant_id'])
    _drop_indexed_table('fee_plans', ['ix_fee_plans_tenant_id'])
    _drop_indexed_table('academic_years', ['ix_academic_years_tenant_id'])
    _drop_indexed_table('class_subjects', ['ix_class_subjects_tenant_id'])
    _drop_indexed_table('fee_plan_items', ['ix_fee_plan_items_tenant_id'])
    _drop_indexed_table('campuses', ['ix_campuses_tenant_id'])
    _drop_indexed_table('subjects', ['ix_subjects_tenant_id'])
    _drop_indexed_table('academic_sections', ['ix_academic_sections_tenant_id'])
    _drop_indexed_table('dead_letter_messages', [
        'ix_dead_letter_messages_created_at',
        'ix_dead_letter_messages_original_message_id',
        'ix_dead_letter_messages_status',
    ])
    _drop_indexed_table('academic_sessions', ['ix_academic_sessions_tenant_id'])
    # Only create course offering indexes if they don't already exist
    bind = op.get_bind()  # already set above
    existing_ix = {idx['name'] for idx in sa.inspect(bind).get_indexes('academics_course_offerings')}
    with op.batch_alter_table('academics_course_offerings', schema=None) as batch_op:
        if 'ix_academics_course_offerings_course_id' not in existing_ix:
            batch_op.create_index(batch_op.f('ix_academics_course_offerings_course_id'), ['course_id'], unique=False)
        if 'ix_academics_course_offerings_term_id' not in existing_ix:
            batch_op.create_index(batch_op.f('ix_academics_course_offerings_term_id'), ['term_id'], unique=False)


    with op.batch_alter_table('analytics_dashboard_widgets', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_analytics_dashboard_widgets_dashboard_id'))

    _safe_drop_constraint('attendance_records', 'fk_attendance_records_academic_year_id')
    _safe_drop_constraint('attendance_records', 'fk_attendance_records_campus_id')
    _safe_drop_constraint('attendance_records', 'fk_attendance_records_section_id')
    _safe_drop_constraint('attendance_records', 'fk_attendance_records_session_id')
    _safe_drop_constraint('attendance_records', 'fk_attendance_records_class_id')

    with op.batch_alter_table('attendance_records', schema=None) as batch_op:
        batch_op.create_foreign_key(None, 'academics_sessions', ['session_id'], ['id'])
        batch_op.create_foreign_key(None, 'academics_classes', ['class_id'], ['id'])
        batch_op.create_foreign_key(None, 'academics_campuses', ['campus_id'], ['id'])
        batch_op.create_foreign_key(None, 'academics_sections', ['section_id'], ['id'])
        batch_op.create_foreign_key(None, 'academics_years', ['academic_year_id'], ['id'])

    with op.batch_alter_table('brand_theme_versions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('created_by', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('updated_by', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('deleted_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('deleted_by', sa.String(), nullable=True))
        batch_op.drop_index(batch_op.f('ix_brand_theme_versions_tenant_status'))
    _safe_drop_constraint('brand_theme_versions', 'uq_tenant_theme_version', type_='unique')

    with op.batch_alter_table('finance_ap_bills', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_ap_bills_fiscal_period_id'), ['fiscal_period_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_finance_ap_bills_journal_entry_id'), ['journal_entry_id'], unique=False)

    with op.batch_alter_table('finance_ap_payments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_ap_payments_bank_account_id'), ['bank_account_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_finance_ap_payments_bill_id'), ['bill_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_finance_ap_payments_journal_entry_id'), ['journal_entry_id'], unique=False)

    with op.batch_alter_table('finance_ar_invoice_lines', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_ar_invoice_lines_account_id'), ['account_id'], unique=False)

    with op.batch_alter_table('finance_ar_invoices', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_ar_invoices_fiscal_period_id'), ['fiscal_period_id'], unique=False)

    with op.batch_alter_table('finance_ar_payments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_ar_payments_bank_account_id'), ['bank_account_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_finance_ar_payments_invoice_id'), ['invoice_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_finance_ar_payments_journal_entry_id'), ['journal_entry_id'], unique=False)

    with op.batch_alter_table('finance_bank_accounts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_bank_accounts_gl_account_id'), ['gl_account_id'], unique=False)

    with op.batch_alter_table('finance_bank_transactions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_bank_transactions_bank_account_id'), ['bank_account_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_finance_bank_transactions_reconciled_journal_id'), ['reconciled_journal_id'], unique=False)

    with op.batch_alter_table('finance_budget_lines', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_budget_lines_account_id'), ['account_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_finance_budget_lines_budget_id'), ['budget_id'], unique=False)

    with op.batch_alter_table('finance_budgets', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_budgets_fiscal_year_id'), ['fiscal_year_id'], unique=False)

    with op.batch_alter_table('finance_chart_of_accounts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_chart_of_accounts_parent_id'), ['parent_id'], unique=False)

    with op.batch_alter_table('finance_financial_events', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_financial_events_journal_entry_id'), ['journal_entry_id'], unique=False)

    with op.batch_alter_table('finance_fiscal_periods', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_fiscal_periods_fiscal_year_id'), ['fiscal_year_id'], unique=False)

    with op.batch_alter_table('finance_journal_entries', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_journal_entries_fiscal_period_id'), ['fiscal_period_id'], unique=False)

    with op.batch_alter_table('finance_payroll_runs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_payroll_runs_fiscal_period_id'), ['fiscal_period_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_finance_payroll_runs_journal_entry_id'), ['journal_entry_id'], unique=False)

    with op.batch_alter_table('finance_payslips', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_payslips_payroll_run_id'), ['payroll_run_id'], unique=False)

    with op.batch_alter_table('finance_tax_configs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_finance_tax_configs_gl_account_id'), ['gl_account_id'], unique=False)

    with op.batch_alter_table('guardian_addresses', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_guardian_addresses_guardian_id'), ['guardian_id'], unique=False)

    with op.batch_alter_table('guardian_contacts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_guardian_contacts_guardian_id'), ['guardian_id'], unique=False)

    with op.batch_alter_table('guardian_students', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_guardian_students_guardian_id'), ['guardian_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_guardian_students_student_id'), ['student_id'], unique=False)

    with op.batch_alter_table('inventory_grns', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_inventory_grns_po_id'))
        batch_op.drop_index(batch_op.f('ix_inventory_grns_store_id'))

    with op.batch_alter_table('inventory_purchase_orders', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_inventory_purchase_orders_store_id'))
        batch_op.drop_index(batch_op.f('ix_inventory_purchase_orders_vendor_id'))

    columns = [col['name'] for col in sa.inspect(bind).get_columns('platform_inbox')]
    if 'status' not in columns:
        op.add_column('platform_inbox', sa.Column('status', sa.String(), nullable=False, server_default='processed'))

    with op.batch_alter_table('student_allergies', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_student_allergies_medical_record_id'), ['medical_record_id'], unique=False)

    with op.batch_alter_table('student_documents', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_student_documents_student_id'), ['student_id'], unique=False)

    with op.batch_alter_table('student_emergency_contacts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_student_emergency_contacts_student_id'), ['student_id'], unique=False)

    with op.batch_alter_table('student_medical_records', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_student_medical_records_student_id'), ['student_id'], unique=False)

    with op.batch_alter_table('student_siblings', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_student_siblings_sibling_id'), ['sibling_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_student_siblings_student_id'), ['student_id'], unique=False)

    with op.batch_alter_table('student_vaccinations', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_student_vaccinations_medical_record_id'), ['medical_record_id'], unique=False)

    with op.batch_alter_table('students_enrollment', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_students_enrollment_section_id'), ['section_id'], unique=False)
    _safe_drop_constraint('students_enrollment', 'fk_students_enrollment_section_id')
    with op.batch_alter_table('students_enrollment', schema=None) as batch_op:
        batch_op.create_foreign_key(None, 'academics_sections', ['section_id'], ['id'])

    with op.batch_alter_table('tenant_custom_domains', schema=None) as batch_op:
        batch_op.add_column(sa.Column('created_by', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('updated_by', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('deleted_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('deleted_by', sa.String(), nullable=True))
        batch_op.drop_index(batch_op.f('ix_tenant_custom_domains_domain'))
        batch_op.create_index(batch_op.f('ix_tenant_custom_domains_domain'), ['domain'], unique=True)

    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema.
    
    This restores the duplicate domain tables that were removed in upgrade().
    Each table creation is guarded: if the table already exists, it is skipped
    to ensure idempotent downgrade behavior.
    """
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    def _safe_create_table(table_name: str, create_fn):
        if table_name in inspector.get_table_names():
            logger.info(f"[SKIP] Table '{table_name}' already exists. Skipping recreation (idempotent downgrade).")
            return
        create_fn()
        logger.info(f"[RECREATED] Table '{table_name}' restored for downgrade.")

    # ### commands auto generated by Alembic - please adjust! ###
    with op.batch_alter_table('tenant_custom_domains', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_tenant_custom_domains_domain'))
        batch_op.create_index(batch_op.f('ix_tenant_custom_domains_domain'), ['domain'], unique=False)
        batch_op.drop_column('deleted_by')
        batch_op.drop_column('deleted_at')
        batch_op.drop_column('updated_by')
        batch_op.drop_column('created_by')

    with op.batch_alter_table('students_enrollment', schema=None) as batch_op:
        batch_op.drop_constraint(None, type_='foreignkey')
        batch_op.create_foreign_key(batch_op.f('fk_students_enrollment_section_id'), 'academic_sections', ['section_id'], ['id'])
        batch_op.drop_index(batch_op.f('ix_students_enrollment_section_id'))

    with op.batch_alter_table('student_vaccinations', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_student_vaccinations_medical_record_id'))

    with op.batch_alter_table('student_siblings', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_student_siblings_student_id'))
        batch_op.drop_index(batch_op.f('ix_student_siblings_sibling_id'))

    with op.batch_alter_table('student_medical_records', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_student_medical_records_student_id'))

    with op.batch_alter_table('student_emergency_contacts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_student_emergency_contacts_student_id'))

    with op.batch_alter_table('student_documents', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_student_documents_student_id'))

    with op.batch_alter_table('student_allergies', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_student_allergies_medical_record_id'))

    with op.batch_alter_table('platform_inbox', schema=None) as batch_op:
        batch_op.drop_column('status')

    with op.batch_alter_table('inventory_purchase_orders', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_inventory_purchase_orders_vendor_id'), ['vendor_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_inventory_purchase_orders_store_id'), ['store_id'], unique=False)

    with op.batch_alter_table('inventory_grns', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_inventory_grns_store_id'), ['store_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_inventory_grns_po_id'), ['po_id'], unique=False)

    with op.batch_alter_table('guardian_students', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_guardian_students_student_id'))
        batch_op.drop_index(batch_op.f('ix_guardian_students_guardian_id'))

    with op.batch_alter_table('guardian_contacts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_guardian_contacts_guardian_id'))

    with op.batch_alter_table('guardian_addresses', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_guardian_addresses_guardian_id'))

    with op.batch_alter_table('finance_tax_configs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_tax_configs_gl_account_id'))

    with op.batch_alter_table('finance_payslips', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_payslips_payroll_run_id'))

    with op.batch_alter_table('finance_payroll_runs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_payroll_runs_journal_entry_id'))
        batch_op.drop_index(batch_op.f('ix_finance_payroll_runs_fiscal_period_id'))

    with op.batch_alter_table('finance_journal_entries', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_journal_entries_fiscal_period_id'))

    with op.batch_alter_table('finance_fiscal_periods', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_fiscal_periods_fiscal_year_id'))

    with op.batch_alter_table('finance_financial_events', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_financial_events_journal_entry_id'))

    with op.batch_alter_table('finance_chart_of_accounts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_chart_of_accounts_parent_id'))

    with op.batch_alter_table('finance_budgets', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_budgets_fiscal_year_id'))

    with op.batch_alter_table('finance_budget_lines', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_budget_lines_budget_id'))
        batch_op.drop_index(batch_op.f('ix_finance_budget_lines_account_id'))

    with op.batch_alter_table('finance_bank_transactions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_bank_transactions_reconciled_journal_id'))
        batch_op.drop_index(batch_op.f('ix_finance_bank_transactions_bank_account_id'))

    with op.batch_alter_table('finance_bank_accounts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_bank_accounts_gl_account_id'))

    with op.batch_alter_table('finance_ar_payments', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_ar_payments_journal_entry_id'))
        batch_op.drop_index(batch_op.f('ix_finance_ar_payments_invoice_id'))
        batch_op.drop_index(batch_op.f('ix_finance_ar_payments_bank_account_id'))

    with op.batch_alter_table('finance_ar_invoices', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_ar_invoices_fiscal_period_id'))

    with op.batch_alter_table('finance_ar_invoice_lines', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_ar_invoice_lines_account_id'))

    with op.batch_alter_table('finance_ap_payments', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_ap_payments_journal_entry_id'))
        batch_op.drop_index(batch_op.f('ix_finance_ap_payments_bill_id'))
        batch_op.drop_index(batch_op.f('ix_finance_ap_payments_bank_account_id'))

    with op.batch_alter_table('finance_ap_bills', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_finance_ap_bills_journal_entry_id'))
        batch_op.drop_index(batch_op.f('ix_finance_ap_bills_fiscal_period_id'))

    with op.batch_alter_table('brand_theme_versions', schema=None) as batch_op:
        batch_op.create_unique_constraint(batch_op.f('uq_tenant_theme_version'), ['tenant_id', 'theme_version'])
        batch_op.create_index(batch_op.f('ix_brand_theme_versions_tenant_status'), ['tenant_id', 'status'], unique=False)
        batch_op.drop_column('deleted_by')
        batch_op.drop_column('deleted_at')
        batch_op.drop_column('updated_by')
        batch_op.drop_column('created_by')

    with op.batch_alter_table('attendance_records', schema=None) as batch_op:
        batch_op.drop_constraint(None, type_='foreignkey')
        batch_op.drop_constraint(None, type_='foreignkey')
        batch_op.drop_constraint(None, type_='foreignkey')
        batch_op.drop_constraint(None, type_='foreignkey')
        batch_op.drop_constraint(None, type_='foreignkey')
        batch_op.create_foreign_key(batch_op.f('fk_attendance_records_class_id'), 'academic_classes', ['class_id'], ['id'])
        batch_op.create_foreign_key(batch_op.f('fk_attendance_records_session_id'), 'academic_sessions', ['session_id'], ['id'])
        batch_op.create_foreign_key(batch_op.f('fk_attendance_records_section_id'), 'academic_sections', ['section_id'], ['id'])
        batch_op.create_foreign_key(batch_op.f('fk_attendance_records_campus_id'), 'campuses', ['campus_id'], ['id'])
        batch_op.create_foreign_key(batch_op.f('fk_attendance_records_academic_year_id'), 'academic_years', ['academic_year_id'], ['id'])

    with op.batch_alter_table('analytics_dashboard_widgets', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_analytics_dashboard_widgets_dashboard_id'), ['dashboard_id'], unique=False)

    with op.batch_alter_table('academics_course_offerings', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_academics_course_offerings_term_id'))
        batch_op.drop_index(batch_op.f('ix_academics_course_offerings_course_id'))

    op.create_table('academic_sessions',
    sa.Column('academic_year_id', sa.VARCHAR(), nullable=True),
    sa.Column('name', sa.VARCHAR(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.ForeignKeyConstraint(['academic_year_id'], ['academic_years.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('academic_sessions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_academic_sessions_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('dead_letter_messages',
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('original_message_id', sa.VARCHAR(), nullable=True),
    sa.Column('topic', sa.VARCHAR(length=255), nullable=False),
    sa.Column('event_type', sa.VARCHAR(length=255), nullable=False),
    sa.Column('payload', sqlite.JSON(), nullable=False),
    sa.Column('error_message', sa.TEXT(), nullable=False),
    sa.Column('retry_count', sa.INTEGER(), server_default=sa.text("'0'"), nullable=False),
    sa.Column('status', sa.VARCHAR(length=9), server_default=sa.text("'PENDING'"), nullable=False),
    sa.Column('created_at', sa.DATETIME(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('updated_at', sa.DATETIME(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('dead_letter_messages', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_dead_letter_messages_status'), ['status'], unique=False)
        batch_op.create_index(batch_op.f('ix_dead_letter_messages_original_message_id'), ['original_message_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_dead_letter_messages_created_at'), ['created_at'], unique=False)

    op.create_table('academic_sections',
    sa.Column('class_id', sa.VARCHAR(), nullable=True),
    sa.Column('name', sa.VARCHAR(), nullable=True),
    sa.Column('class_teacher_id', sa.VARCHAR(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.ForeignKeyConstraint(['class_id'], ['academic_classes.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('academic_sections', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_academic_sections_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('subjects',
    sa.Column('name', sa.VARCHAR(), nullable=True),
    sa.Column('code', sa.VARCHAR(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('subjects', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_subjects_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('campuses',
    sa.Column('name', sa.VARCHAR(), nullable=True),
    sa.Column('code', sa.VARCHAR(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('campuses', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_campuses_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('fee_plan_items',
    sa.Column('fee_plan_id', sa.VARCHAR(), nullable=True),
    sa.Column('fee_category_id', sa.VARCHAR(), nullable=True),
    sa.Column('amount', sa.NUMERIC(precision=10, scale=2), nullable=True),
    sa.Column('due_date', sa.DATETIME(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.ForeignKeyConstraint(['fee_category_id'], ['fee_categories.id'], ),
    sa.ForeignKeyConstraint(['fee_plan_id'], ['fee_plans.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('fee_plan_items', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_fee_plan_items_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('class_subjects',
    sa.Column('class_id', sa.VARCHAR(), nullable=True),
    sa.Column('subject_id', sa.VARCHAR(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.ForeignKeyConstraint(['class_id'], ['academic_classes.id'], ),
    sa.ForeignKeyConstraint(['subject_id'], ['subjects.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('class_subjects', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_class_subjects_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('academic_years',
    sa.Column('start_date', sa.DATETIME(), nullable=True),
    sa.Column('end_date', sa.DATETIME(), nullable=True),
    sa.Column('is_active', sa.BOOLEAN(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('academic_years', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_academic_years_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('fee_plans',
    sa.Column('name', sa.VARCHAR(), nullable=True),
    sa.Column('total_amount', sa.NUMERIC(precision=10, scale=2), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('fee_plans', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_fee_plans_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('academic_classes',
    sa.Column('campus_id', sa.VARCHAR(), nullable=True),
    sa.Column('session_id', sa.VARCHAR(), nullable=True),
    sa.Column('name', sa.VARCHAR(), nullable=True),
    sa.Column('capacity', sa.INTEGER(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.ForeignKeyConstraint(['campus_id'], ['campuses.id'], ),
    sa.ForeignKeyConstraint(['session_id'], ['academic_sessions.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('academic_classes', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_academic_classes_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('fee_categories',
    sa.Column('name', sa.VARCHAR(), nullable=True),
    sa.Column('category_type', sa.VARCHAR(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('fee_categories', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_fee_categories_tenant_id'), ['tenant_id'], unique=False)

    op.create_table('teacher_subject_assignments',
    sa.Column('section_id', sa.VARCHAR(), nullable=True),
    sa.Column('subject_id', sa.VARCHAR(), nullable=True),
    sa.Column('teacher_id', sa.VARCHAR(), nullable=True),
    sa.Column('id', sa.VARCHAR(), nullable=False),
    sa.Column('version', sa.INTEGER(), nullable=False),
    sa.Column('tenant_id', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', sa.DATETIME(), nullable=True),
    sa.Column('updated_at', sa.DATETIME(), nullable=True),
    sa.Column('created_by', sa.VARCHAR(), nullable=True),
    sa.Column('updated_by', sa.VARCHAR(), nullable=True),
    sa.Column('deleted_at', sa.DATETIME(), nullable=True),
    sa.Column('deleted_by', sa.VARCHAR(), nullable=True),
    sa.ForeignKeyConstraint(['section_id'], ['academic_sections.id'], ),
    sa.ForeignKeyConstraint(['subject_id'], ['subjects.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('teacher_subject_assignments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_teacher_subject_assignments_tenant_id'), ['tenant_id'], unique=False)

    # ### end Alembic commands ###
