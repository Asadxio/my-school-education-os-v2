"""add_crm_enterprise_platform

Revision ID: a80f7f7052b1
Revises: 54fab1751a3d
Create Date: 2026-07-27 02:27:28.148283

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.engine import reflection

# revision identifiers, used by Alembic.
revision: str = 'a80f7f7052b1'
down_revision: Union[str, Sequence[str], None] = '54fab1751a3d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def table_exists(name: str) -> bool:
    bind = op.get_bind()
    insp = reflection.Inspector.from_engine(bind)
    return name in insp.get_table_names()

def column_exists(table_name: str, column_name: str) -> bool:
    bind = op.get_bind()
    insp = reflection.Inspector.from_engine(bind)
    columns = [c['name'] for c in insp.get_columns(table_name)]
    return column_name in columns

def index_exists(table_name: str, index_name: str) -> bool:
    bind = op.get_bind()
    insp = reflection.Inspector.from_engine(bind)
    indexes = [i['name'] for i in insp.get_indexes(table_name)]
    return index_name in indexes

def upgrade() -> None:
    # ── 1. crm_leads ──
    if not table_exists('crm_leads'):
        op.create_table('crm_leads',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('first_name', sa.String(), nullable=False),
            sa.Column('last_name', sa.String(), nullable=False),
            sa.Column('email', sa.String(), nullable=False),
            sa.Column('source', sa.String(), nullable=False, server_default='organic'),
            sa.Column('status', sa.String(), nullable=False, server_default='new'),
            sa.Column('score', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('parent_org', sa.String(), nullable=True),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
    else:
        # Table exists, add new fields if missing
        if not column_exists('crm_leads', 'score'):
            op.add_column('crm_leads', sa.Column('score', sa.Integer(), nullable=False, server_default='0'))
        if not column_exists('crm_leads', 'parent_org'):
            op.add_column('crm_leads', sa.Column('parent_org', sa.String(), nullable=True))

    if not index_exists('crm_leads', 'ix_crm_leads_tenant_id'):
        op.create_index('ix_crm_leads_tenant_id', 'crm_leads', ['tenant_id'], unique=False)
    if not index_exists('crm_leads', 'ix_crm_leads_email'):
        op.create_index('ix_crm_leads_email', 'crm_leads', ['email'], unique=False)

    # ── 2. crm_lead_sources ──
    if not table_exists('crm_lead_sources'):
        op.create_table('crm_lead_sources',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('name')
        )

    # ── 3. crm_lead_tags ──
    if not table_exists('crm_lead_tags'):
        op.create_table('crm_lead_tags',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('name')
        )

    # ── 4. crm_opportunities ──
    if not table_exists('crm_opportunities'):
        op.create_table('crm_opportunities',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('lead_id', sa.String(), nullable=False),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('stage', sa.String(), nullable=False, server_default='QUALIFICATION'),
            sa.Column('expected_revenue', sa.Numeric(10, 2), nullable=False, server_default='0.00'),
            sa.Column('probability', sa.Integer(), nullable=False, server_default='10'),
            sa.Column('forecast_category', sa.String(), nullable=False, server_default='PIPELINE'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['lead_id'], ['crm_leads.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_opportunities_lead_id', 'crm_opportunities', ['lead_id'], unique=False)
        op.create_index('ix_crm_opportunities_tenant_id', 'crm_opportunities', ['tenant_id'], unique=False)

    # ── 5. crm_quotations ──
    if not table_exists('crm_quotations'):
        op.create_table('crm_quotations',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('opportunity_id', sa.String(), nullable=False),
            sa.Column('quote_number', sa.String(), nullable=False),
            sa.Column('total_amount', sa.Numeric(10, 2), nullable=False, server_default='0.00'),
            sa.Column('status', sa.String(), nullable=False, server_default='DRAFT'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['opportunity_id'], ['crm_opportunities.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_quotations_opportunity_id', 'crm_quotations', ['opportunity_id'], unique=False)
        op.create_index('ix_crm_quotations_quote_number', 'crm_quotations', ['quote_number'], unique=False)

    # ── 6. crm_proposals ──
    if not table_exists('crm_proposals'):
        op.create_table('crm_proposals',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('opportunity_id', sa.String(), nullable=False),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('content', sa.String(), nullable=True),
            sa.Column('status', sa.String(), nullable=False, server_default='DRAFT'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['opportunity_id'], ['crm_opportunities.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_proposals_opportunity_id', 'crm_proposals', ['opportunity_id'], unique=False)

    # ── 7. crm_negotiations ──
    if not table_exists('crm_negotiations'):
        op.create_table('crm_negotiations',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('opportunity_id', sa.String(), nullable=False),
            sa.Column('terms', sa.String(), nullable=True),
            sa.Column('status', sa.String(), nullable=False, server_default='PENDING'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['opportunity_id'], ['crm_opportunities.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_negotiations_opportunity_id', 'crm_negotiations', ['opportunity_id'], unique=False)

    # ── 8. crm_workflow_definitions ──
    if not table_exists('crm_workflow_definitions'):
        op.create_table('crm_workflow_definitions',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('code', sa.String(), nullable=False),
            sa.Column('description', sa.String(), nullable=True),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_workflow_definitions_code', 'crm_workflow_definitions', ['code'], unique=True)

    # ── 9. crm_workflow_states ──
    if not table_exists('crm_workflow_states'):
        op.create_table('crm_workflow_states',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('workflow_definition_id', sa.String(), nullable=False),
            sa.Column('code', sa.String(), nullable=False),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('is_initial', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('is_final', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['workflow_definition_id'], ['crm_workflow_definitions.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_workflow_states_workflow_definition_id', 'crm_workflow_states', ['workflow_definition_id'], unique=False)
        op.create_index('ix_crm_workflow_states_code', 'crm_workflow_states', ['code'], unique=False)

    # ── 10. crm_workflow_transitions ──
    if not table_exists('crm_workflow_transitions'):
        op.create_table('crm_workflow_transitions',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('workflow_definition_id', sa.String(), nullable=False),
            sa.Column('from_state_id', sa.String(), nullable=False),
            sa.Column('to_state_id', sa.String(), nullable=False),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['workflow_definition_id'], ['crm_workflow_definitions.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['from_state_id'], ['crm_workflow_states.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['to_state_id'], ['crm_workflow_states.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )

    # ── 11. crm_activity_timelines ──
    if not table_exists('crm_activity_timelines'):
        op.create_table('crm_activity_timelines',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('entity_type', sa.String(), nullable=False),
            sa.Column('entity_id', sa.String(), nullable=False),
            sa.Column('event_type', sa.String(), nullable=False),
            sa.Column('performed_by', sa.String(), nullable=False),
            sa.Column('performed_at', sa.DateTime(), nullable=False),
            sa.Column('notes', sa.String(), nullable=True),
            sa.Column('metadata_json', sa.JSON(), nullable=True),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_activity_timelines_entity_id', 'crm_activity_timelines', ['entity_id'], unique=False)
        op.create_index('ix_crm_activity_timelines_entity_type', 'crm_activity_timelines', ['entity_type'], unique=False)

    # ── 12. crm_attachments ──
    if not table_exists('crm_attachments'):
        op.create_table('crm_attachments',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('entity_type', sa.String(), nullable=False),
            sa.Column('entity_id', sa.String(), nullable=False),
            sa.Column('storage_key', sa.String(), nullable=False),
            sa.Column('file_name', sa.String(), nullable=False),
            sa.Column('mime_type', sa.String(), nullable=False),
            sa.Column('size_bytes', sa.Integer(), nullable=False),
            sa.Column('uploaded_by', sa.String(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )

    # ── 13. crm_support_tickets ──
    if not table_exists('crm_support_tickets'):
        op.create_table('crm_support_tickets',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('customer_id', sa.String(), nullable=False),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('description', sa.String(), nullable=True),
            sa.Column('category', sa.String(), nullable=False),
            sa.Column('priority', sa.String(), nullable=False, server_default='LOW'),
            sa.Column('status', sa.String(), nullable=False, server_default='NEW'),
            sa.Column('assigned_agent_id', sa.String(), nullable=True),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_support_tickets_customer_id', 'crm_support_tickets', ['customer_id'], unique=False)

    # ── 14. crm_ticket_comments ──
    if not table_exists('crm_ticket_comments'):
        op.create_table('crm_ticket_comments',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('ticket_id', sa.String(), nullable=False),
            sa.Column('author_id', sa.String(), nullable=False),
            sa.Column('body', sa.String(), nullable=False),
            sa.Column('is_internal', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['ticket_id'], ['crm_support_tickets.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )

    # ── 15. crm_sla_configurations ──
    if not table_exists('crm_sla_configurations'):
        op.create_table('crm_sla_configurations',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('priority', sa.String(), nullable=False),
            sa.Column('category', sa.String(), nullable=False),
            sa.Column('response_time_hours', sa.Integer(), nullable=False, server_default='24'),
            sa.Column('resolution_time_hours', sa.Integer(), nullable=False, server_default='72'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_sla_configurations_priority', 'crm_sla_configurations', ['priority'], unique=False)
        op.create_index('ix_crm_sla_configurations_category', 'crm_sla_configurations', ['category'], unique=False)

    # ── 16. crm_ticket_escalations ──
    if not table_exists('crm_ticket_escalations'):
        op.create_table('crm_ticket_escalations',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('ticket_id', sa.String(), nullable=False),
            sa.Column('escalation_level', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('triggered_at', sa.DateTime(), nullable=False),
            sa.Column('status', sa.String(), nullable=False, server_default='PENDING'),
            sa.Column('reason', sa.String(), nullable=True),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['ticket_id'], ['crm_support_tickets.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )

    # ── 17. crm_knowledge_categories ──
    if not table_exists('crm_knowledge_categories'):
        op.create_table('crm_knowledge_categories',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('name', sa.String(), nullable=False),
            sa.Column('code', sa.String(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_knowledge_categories_code', 'crm_knowledge_categories', ['code'], unique=True)

    # ── 18. crm_knowledge_articles ──
    if not table_exists('crm_knowledge_articles'):
        op.create_table('crm_knowledge_articles',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('category_id', sa.String(), nullable=False),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('content', sa.String(), nullable=False),
            sa.Column('status', sa.String(), nullable=False, server_default='DRAFT'),
            sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['category_id'], ['crm_knowledge_categories.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_knowledge_articles_category_id', 'crm_knowledge_articles', ['category_id'], unique=False)

    # ── 19. crm_knowledge_revisions ──
    if not table_exists('crm_knowledge_revisions'):
        op.create_table('crm_knowledge_revisions',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('article_id', sa.String(), nullable=False),
            sa.Column('revision_number', sa.Integer(), nullable=False),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('content', sa.String(), nullable=False),
            sa.Column('updated_by', sa.String(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['article_id'], ['crm_knowledge_articles.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )

    # ── 20. crm_customer_health ──
    if not table_exists('crm_customer_health'):
        op.create_table('crm_customer_health',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('customer_id', sa.String(), nullable=False),
            sa.Column('health_score', sa.Integer(), nullable=False, server_default='100'),
            sa.Column('status', sa.String(), nullable=False, server_default='GREEN'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_customer_health_customer_id', 'crm_customer_health', ['customer_id'], unique=False)

    # ── 21. crm_feature_usage ──
    if not table_exists('crm_feature_usage'):
        op.create_table('crm_feature_usage',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('customer_id', sa.String(), nullable=False),
            sa.Column('feature_key', sa.String(), nullable=False),
            sa.Column('usage_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_feature_usage_customer_id', 'crm_feature_usage', ['customer_id'], unique=False)
        op.create_index('ix_crm_feature_usage_feature_key', 'crm_feature_usage', ['feature_key'], unique=False)

    # ── 22. crm_renewal_forecasts ──
    if not table_exists('crm_renewal_forecasts'):
        op.create_table('crm_renewal_forecasts',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('customer_id', sa.String(), nullable=False),
            sa.Column('forecast_date', sa.DateTime(), nullable=False),
            sa.Column('renewal_probability', sa.Integer(), nullable=False, server_default='100'),
            sa.Column('risk_score', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_renewal_forecasts_customer_id', 'crm_renewal_forecasts', ['customer_id'], unique=False)

    # ── 23. crm_customer_risks ──
    if not table_exists('crm_customer_risks'):
        op.create_table('crm_customer_risks',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('customer_id', sa.String(), nullable=False),
            sa.Column('risk_factor', sa.String(), nullable=False),
            sa.Column('severity', sa.String(), nullable=False, server_default='LOW'),
            sa.Column('status', sa.String(), nullable=False, server_default='ACTIVE'),
            sa.Column('resolved_at', sa.DateTime(), nullable=True),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_customer_risks_customer_id', 'crm_customer_risks', ['customer_id'], unique=False)

    # ── 24. crm_health_rules ──
    if not table_exists('crm_health_rules'):
        op.create_table('crm_health_rules',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('metric_name', sa.String(), nullable=False),
            sa.Column('weight', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('threshold_green', sa.Integer(), nullable=False, server_default='80'),
            sa.Column('threshold_yellow', sa.Integer(), nullable=False, server_default='50'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_health_rules_metric_name', 'crm_health_rules', ['metric_name'], unique=False)

    # ── 25. crm_licenses ──
    if not table_exists('crm_licenses'):
        op.create_table('crm_licenses',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('customer_id', sa.String(), nullable=False),
            sa.Column('seats_total', sa.Integer(), nullable=False, server_default='10'),
            sa.Column('seats_used', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('storage_gb', sa.Integer(), nullable=False, server_default='5'),
            sa.Column('api_limit', sa.Integer(), nullable=False, server_default='10000'),
            sa.Column('status', sa.String(), nullable=False, server_default='ACTIVE'),
            sa.Column('expires_at', sa.DateTime(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_licenses_customer_id', 'crm_licenses', ['customer_id'], unique=False)

    # ── 26. crm_license_assignments ──
    if not table_exists('crm_license_assignments'):
        op.create_table('crm_license_assignments',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('license_id', sa.String(), nullable=False),
            sa.Column('user_id', sa.String(), nullable=False),
            sa.Column('assigned_at', sa.DateTime(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['license_id'], ['crm_licenses.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_license_assignments_license_id', 'crm_license_assignments', ['license_id'], unique=False)
        op.create_index('ix_crm_license_assignments_user_id', 'crm_license_assignments', ['user_id'], unique=False)

    # ── 27. crm_campaigns ──
    if not table_exists('crm_campaigns'):
        op.create_table('crm_campaigns',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('body', sa.String(), nullable=False),
            sa.Column('channel', sa.String(), nullable=False, server_default='EMAIL'),
            sa.Column('status', sa.String(), nullable=False, server_default='DRAFT'),
            sa.Column('scheduled_at', sa.DateTime(), nullable=True),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )

    # ── 28. crm_campaign_recipients ──
    if not table_exists('crm_campaign_recipients'):
        op.create_table('crm_campaign_recipients',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('campaign_id', sa.String(), nullable=False),
            sa.Column('recipient_email', sa.String(), nullable=False),
            sa.Column('status', sa.String(), nullable=False, server_default='PENDING'),
            sa.Column('sent_at', sa.DateTime(), nullable=True),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['campaign_id'], ['crm_campaigns.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_campaign_recipients_campaign_id', 'crm_campaign_recipients', ['campaign_id'], unique=False)
        op.create_index('ix_crm_campaign_recipients_recipient_email', 'crm_campaign_recipients', ['recipient_email'], unique=False)

    # ── 29. crm_materialized_metrics ──
    if not table_exists('crm_materialized_metrics'):
        op.create_table('crm_materialized_metrics',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('metric_key', sa.String(), nullable=False),
            sa.Column('metric_value', sa.Numeric(12, 2), nullable=False, server_default='0.00'),
            sa.Column('calculated_at', sa.DateTime(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_materialized_metrics_metric_key', 'crm_materialized_metrics', ['metric_key'], unique=False)

    # ── 30. crm_enquiries & crm_followups (Compatibility) ──
    if not table_exists('crm_enquiries'):
        op.create_table('crm_enquiries',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('lead_id', sa.String(), nullable=False),
            sa.Column('message', sa.String(), nullable=False),
            sa.Column('channel', sa.String(), nullable=False, server_default='email'),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_enquiries_lead_id', 'crm_enquiries', ['lead_id'], unique=False)

    if not table_exists('crm_followups'):
        op.create_table('crm_followups',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('lead_id', sa.String(), nullable=False),
            sa.Column('notes', sa.String(), nullable=False),
            sa.Column('scheduled_at', sa.String(), nullable=False),
            sa.Column('tenant_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('created_by', sa.String(), nullable=True),
            sa.Column('updated_by', sa.String(), nullable=True),
            sa.Column('deleted_at', sa.DateTime(), nullable=True),
            sa.Column('deleted_by', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_crm_followups_lead_id', 'crm_followups', ['lead_id'], unique=False)


def downgrade() -> None:
    # Safe drops checking table existence first
    tables_to_drop = [
        'crm_materialized_metrics', 'crm_campaign_recipients', 'crm_campaigns',
        'crm_license_assignments', 'crm_licenses', 'crm_health_rules',
        'crm_customer_risks', 'crm_renewal_forecasts', 'crm_feature_usage',
        'crm_customer_health', 'crm_knowledge_revisions', 'crm_knowledge_articles',
        'crm_knowledge_categories', 'crm_ticket_escalations', 'crm_sla_configurations',
        'crm_ticket_comments', 'crm_support_tickets', 'crm_attachments',
        'crm_activity_timelines', 'crm_workflow_transitions', 'crm_workflow_states',
        'crm_workflow_definitions', 'crm_negotiations', 'crm_proposals',
        'crm_quotations', 'crm_opportunities', 'crm_lead_tags', 'crm_lead_sources',
        'crm_leads', 'crm_enquiries', 'crm_followups'
    ]
    for t in tables_to_drop:
        if table_exists(t):
            op.drop_table(t)
