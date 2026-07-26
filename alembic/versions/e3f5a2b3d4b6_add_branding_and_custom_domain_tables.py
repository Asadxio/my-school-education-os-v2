"""Add branding and custom domain tables for Sprint S-5.

Revision ID: e3f5a2b3d4b6
Revises: a9f1c2e3d4b5
Create Date: 2026-07-27 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'e3f5a2b3d4b6'
down_revision = 'a9f1c2e3d4b5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Add columns to platform_branding
    # Use batch_alter_table for SQLite compatibility
    with op.batch_alter_table('platform_branding') as batch_op:
        batch_op.add_column(sa.Column('app_name', sa.String(255), nullable=True))
        batch_op.add_column(sa.Column('short_name', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('logo_hash', sa.String(64), nullable=True))
        batch_op.add_column(sa.Column('dark_logo_url', sa.String(1024), nullable=True))
        batch_op.add_column(sa.Column('favicon_url', sa.String(1024), nullable=True))
        batch_op.add_column(sa.Column('splash_screen_url', sa.String(1024), nullable=True))
        batch_op.add_column(sa.Column('login_background_url', sa.String(1024), nullable=True))
        batch_op.add_column(sa.Column('email_header_url', sa.String(1024), nullable=True))
        batch_op.add_column(sa.Column('footer_text', sa.String(1024), nullable=True))
        batch_op.add_column(sa.Column('support_url', sa.String(1024), nullable=True))
        batch_op.add_column(sa.Column('privacy_policy_url', sa.String(1024), nullable=True))
        batch_op.add_column(sa.Column('terms_url', sa.String(1024), nullable=True))
        batch_op.add_column(sa.Column('contact_info', sa.JSON(), nullable=True))

    # 2. Add columns to superadmin_tenant_registry
    with op.batch_alter_table('superadmin_tenant_registry') as batch_op:
        batch_op.add_column(sa.Column('organization_id', sa.String(255), nullable=True))
        batch_op.create_index('ix_superadmin_tenant_registry_organization_id', ['organization_id'])

    # 3. Create table brand_theme_versions
    op.create_table(
        'brand_theme_versions',
        sa.Column('id', sa.String(255), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(255), nullable=False),
        sa.Column('theme_version', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='draft'),
        sa.Column('primary_color', sa.String(50), nullable=False, server_default='#4F46E5'),
        sa.Column('secondary_color', sa.String(50), nullable=False, server_default='#06B6D4'),
        sa.Column('accent_color', sa.String(50), nullable=True),
        sa.Column('typography', sa.String(100), nullable=True),
        sa.Column('light_theme', sa.JSON(), nullable=True),
        sa.Column('dark_theme', sa.JSON(), nullable=True),
        sa.Column('published_by', sa.String(255), nullable=True),
        sa.Column('published_at', sa.DateTime(), nullable=True),
        sa.Column('rollback_to', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('tenant_id', 'theme_version', name='uq_tenant_theme_version')
    )
    op.create_index('ix_brand_theme_versions_tenant_id', 'brand_theme_versions', ['tenant_id'])
    op.create_index('ix_brand_theme_versions_tenant_status', 'brand_theme_versions', ['tenant_id', 'status'])

    # 4. Create table tenant_custom_domains
    op.create_table(
        'tenant_custom_domains',
        sa.Column('id', sa.String(255), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(255), nullable=False),
        sa.Column('domain', sa.String(255), unique=True, nullable=False),
        sa.Column('is_subdomain', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('ssl_status', sa.String(50), nullable=False, server_default='PENDING'),
        sa.Column('verification_status', sa.String(50), nullable=False, server_default='PENDING'),
        sa.Column('verification_token', sa.String(255), nullable=True),
        sa.Column('redirect_rules', sa.JSON(), nullable=True),
        sa.Column('cert_provider', sa.String(100), nullable=True),
        sa.Column('cert_expires_at', sa.DateTime(), nullable=True),
        sa.Column('last_verified_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now())
    )
    op.create_index('ix_tenant_custom_domains_tenant_id', 'tenant_custom_domains', ['tenant_id'])
    op.create_index('ix_tenant_custom_domains_domain', 'tenant_custom_domains', ['domain'])


def downgrade() -> None:
    # 4. Drop table tenant_custom_domains
    op.drop_index('ix_tenant_custom_domains_domain', table_name='tenant_custom_domains')
    op.drop_index('ix_tenant_custom_domains_tenant_id', table_name='tenant_custom_domains')
    op.drop_table('tenant_custom_domains')

    # 3. Drop table brand_theme_versions
    op.drop_index('ix_brand_theme_versions_tenant_status', table_name='brand_theme_versions')
    op.drop_index('ix_brand_theme_versions_tenant_id', table_name='brand_theme_versions')
    op.drop_table('brand_theme_versions')

    # 2. Remove index and columns from superadmin_tenant_registry
    with op.batch_alter_table('superadmin_tenant_registry') as batch_op:
        batch_op.drop_index('ix_superadmin_tenant_registry_organization_id')
        batch_op.drop_column('organization_id')

    # 1. Remove columns from platform_branding
    with op.batch_alter_table('platform_branding') as batch_op:
        batch_op.drop_column('contact_info')
        batch_op.drop_column('terms_url')
        batch_op.drop_column('privacy_policy_url')
        batch_op.drop_column('support_url')
        batch_op.drop_column('footer_text')
        batch_op.drop_column('email_header_url')
        batch_op.drop_column('login_background_url')
        batch_op.drop_column('splash_screen_url')
        batch_op.drop_column('favicon_url')
        batch_op.drop_column('dark_logo_url')
        batch_op.drop_column('logo_hash')
        batch_op.drop_column('short_name')
        batch_op.drop_column('app_name')
