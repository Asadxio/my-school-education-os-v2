"""add_performance_indexes

Revision ID: 5e5902395df5
Revises: 845b31da95df
Create Date: 2026-07-25 01:57:03.012657

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5e5902395df5'
down_revision: Union[str, Sequence[str], None] = '845b31da95df'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index('ix_analytics_dashboard_widgets_dashboard_id', 'analytics_dashboard_widgets', ['dashboard_id'])
    op.create_index('ix_finance_journal_lines_journal_entry_id', 'finance_journal_lines', ['journal_entry_id'])
    op.create_index('ix_finance_journal_lines_account_id', 'finance_journal_lines', ['account_id'])
    op.create_index('ix_finance_ar_invoice_lines_invoice_id', 'finance_ar_invoice_lines', ['invoice_id'])
    op.create_index('ix_finance_ar_invoices_journal_entry_id', 'finance_ar_invoices', ['journal_entry_id'])
    op.create_index('ix_inventory_purchase_orders_vendor_id', 'inventory_purchase_orders', ['vendor_id'])
    op.create_index('ix_inventory_purchase_orders_store_id', 'inventory_purchase_orders', ['store_id'])
    op.create_index('ix_inventory_grns_po_id', 'inventory_grns', ['po_id'])
    op.create_index('ix_inventory_grns_store_id', 'inventory_grns', ['store_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_analytics_dashboard_widgets_dashboard_id', table_name='analytics_dashboard_widgets')
    op.drop_index('ix_finance_journal_lines_journal_entry_id', table_name='finance_journal_lines')
    op.drop_index('ix_finance_journal_lines_account_id', table_name='finance_journal_lines')
    op.drop_index('ix_finance_ar_invoice_lines_invoice_id', table_name='finance_ar_invoice_lines')
    op.drop_index('ix_finance_ar_invoices_journal_entry_id', table_name='finance_ar_invoices')
    op.drop_index('ix_inventory_purchase_orders_vendor_id', table_name='inventory_purchase_orders')
    op.drop_index('ix_inventory_purchase_orders_store_id', table_name='inventory_purchase_orders')
    op.drop_index('ix_inventory_grns_po_id', table_name='inventory_grns')
    op.drop_index('ix_inventory_grns_store_id', table_name='inventory_grns')
