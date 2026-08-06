"""sprint 2_4 iam and rbac

Revision ID: f6d895523969
Revises: 828d160551f1
Create Date: 2026-08-02 01:40:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'f6d895523969'
down_revision: Union[str, Sequence[str], None] = '828d160551f1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # 1. users_identity
    op.create_table(
        'users_identity',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('organization_id', sa.String(36), nullable=True),
        sa.Column('campus_id', sa.String(36), nullable=True),
        sa.Column('department_id', sa.String(36), nullable=True),
        sa.Column('username', sa.String(150), nullable=True),
        sa.Column('canonical_login', sa.String(150), nullable=False),
        sa.Column('primary_email', sa.String(255), nullable=True),
        sa.Column('primary_phone', sa.String(50), nullable=True),
        sa.Column('email_verified_at', sa.DateTime(), nullable=True),
        sa.Column('phone_verified_at', sa.DateTime(), nullable=True),
        sa.Column('account_type', sa.String(50), nullable=False, server_default='INDIVIDUAL'),
        sa.Column('lifecycle_status', sa.String(50), nullable=False, server_default='ACTIVE'),
        sa.Column('last_login_at', sa.DateTime(), nullable=True),
        sa.Column('password_changed_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.UniqueConstraint('tenant_id', 'canonical_login', name='uq_tenant_canonical'),
        sa.UniqueConstraint('tenant_id', 'primary_email', name='uq_tenant_email'),
        sa.UniqueConstraint('tenant_id', 'primary_phone', name='uq_tenant_phone')
    )
    op.create_index('ix_users_identity_tenant_login', 'users_identity', ['tenant_id', 'canonical_login'])

    # 2. password_policies
    op.create_table(
        'password_policies',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('min_length', sa.Integer(), nullable=False, server_default='8'),
        sa.Column('require_uppercase', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('require_lowercase', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('require_number', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('require_symbol', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('history_count', sa.Integer(), nullable=False, server_default='5'),
        sa.Column('expiry_days', sa.Integer(), nullable=False, server_default='90'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 3. users_credentials
    op.create_table(
        'users_credentials',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('identity_id', sa.String(36), sa.ForeignKey('users_identity.id', ondelete='CASCADE', onupdate='CASCADE'), unique=True, nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('password_algorithm', sa.String(50), nullable=False, server_default='scrypt'),
        sa.Column('password_version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('must_change_password', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('failed_login_attempts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('locked_until', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 4. user_emergency_contacts
    op.create_table(
        'user_emergency_contacts',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('identity_id', sa.String(36), sa.ForeignKey('users_identity.id', ondelete='CASCADE', onupdate='CASCADE'), nullable=False),
        sa.Column('contact_name', sa.String(150), nullable=False),
        sa.Column('relationship', sa.String(50), nullable=False),
        sa.Column('phone', sa.String(50), nullable=False),
        sa.Column('email', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 5. user_backup_codes
    op.create_table(
        'user_backup_codes',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('identity_id', sa.String(36), sa.ForeignKey('users_identity.id', ondelete='CASCADE', onupdate='CASCADE'), nullable=False),
        sa.Column('code_hash', sa.String(255), unique=True, nullable=False),
        sa.Column('used_at', sa.DateTime(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 6. user_trusted_devices
    op.create_table(
        'user_trusted_devices',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('identity_id', sa.String(36), sa.ForeignKey('users_identity.id', ondelete='CASCADE', onupdate='CASCADE'), nullable=False),
        sa.Column('device_fingerprint', sa.String(255), nullable=False),
        sa.Column('platform', sa.String(50), nullable=False, server_default='WEB'),
        sa.Column('device_model', sa.String(100), nullable=True),
        sa.Column('manufacturer', sa.String(100), nullable=True),
        sa.Column('app_version', sa.String(50), nullable=True),
        sa.Column('os_version', sa.String(50), nullable=True),
        sa.Column('app_build', sa.String(50), nullable=True),
        sa.Column('jailbreak_or_root_detected', sa.Boolean(), server_default='0'),
        sa.Column('emulator_detected', sa.Boolean(), server_default='0'),
        sa.Column('biometric_enabled', sa.Boolean(), server_default='0'),
        sa.Column('push_token', sa.String(255), nullable=True),
        sa.Column('last_seen', sa.DateTime(), nullable=True),
        sa.Column('risk_score', sa.Float(), server_default='0.0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 7. users_sessions
    op.create_table(
        'users_sessions',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('identity_id', sa.String(36), sa.ForeignKey('users_identity.id', ondelete='CASCADE', onupdate='CASCADE'), nullable=False),
        sa.Column('access_token_jti', sa.String(36), unique=True, nullable=False),
        sa.Column('refresh_token_jti', sa.String(36), unique=True, nullable=False),
        sa.Column('refresh_token_hash', sa.String(64), nullable=False),
        sa.Column('csrf_token', sa.String(64), nullable=False),
        sa.Column('session_version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('token_version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('mfa_verified', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('trusted_device_id', sa.String(36), sa.ForeignKey('user_trusted_devices.id', ondelete='SET NULL', onupdate='CASCADE'), nullable=True),
        sa.Column('client_type', sa.String(20), nullable=False, server_default='WEB'),
        sa.Column('remember_me', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('refresh_created_at', sa.DateTime(), nullable=False),
        sa.Column('rotated_from_session', sa.String(36), nullable=True),
        sa.Column('login_method', sa.String(50), nullable=False, server_default='PASSWORD'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('revoked_at', sa.DateTime(), nullable=True),
        sa.Column('revoked_by', sa.String(36), nullable=True),
        sa.Column('idle_timeout_at', sa.DateTime(), nullable=False),
        sa.Column('absolute_timeout_at', sa.DateTime(), nullable=False),
        sa.Column('refresh_counter', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_ip', sa.String(45), nullable=False),
        sa.Column('last_activity_at', sa.DateTime(), nullable=False),
        sa.Column('last_refresh_at', sa.DateTime(), nullable=False),
        sa.Column('logout_reason', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )
    op.create_index('idx_sessions_identity', 'users_sessions', ['identity_id'])
    op.create_index('idx_sessions_refresh', 'users_sessions', ['refresh_token_jti'])

    # 8. auth_permission_categories
    op.create_table(
        'auth_permission_categories',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('name', sa.String(100), unique=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 9. auth_permission_groups
    op.create_table(
        'auth_permission_groups',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('category_id', sa.String(36), sa.ForeignKey('auth_permission_categories.id', ondelete='CASCADE', onupdate='CASCADE'), nullable=False),
        sa.Column('name', sa.String(100), unique=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )

    # 10. auth_permissions
    op.create_table(
        'auth_permissions',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('group_id', sa.String(36), sa.ForeignKey('auth_permission_groups.id', ondelete='CASCADE', onupdate='CASCADE'), nullable=False),
        sa.Column('name', sa.String(100), unique=True, nullable=False),
        sa.Column('scope', sa.String(50), nullable=False),
        sa.Column('resource_type', sa.String(100), nullable=False),
        sa.Column('resource_instance_id', sa.String(36), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )
    op.create_index('idx_permissions_scope', 'auth_permissions', ['scope'])

    # 11. auth_roles
    op.create_table(
        'auth_roles',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('name', sa.String(50), unique=True, nullable=False),
        sa.Column('parent_role_id', sa.String(36), sa.ForeignKey('auth_roles.id', ondelete='SET NULL', onupdate='CASCADE'), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )
    op.create_index('idx_roles_parent', 'auth_roles', ['parent_role_id'])

    # 12. auth_role_permissions
    op.create_table(
        'auth_role_permissions',
        sa.Column('role_id', sa.String(36), sa.ForeignKey('auth_roles.id', ondelete='CASCADE', onupdate='CASCADE'), primary_key=True),
        sa.Column('permission_id', sa.String(36), sa.ForeignKey('auth_permissions.id', ondelete='CASCADE', onupdate='CASCADE'), primary_key=True),
        sa.Column('effect', sa.String(20), nullable=False, server_default='ALLOW')
    )

    # 13. auth_user_roles
    op.create_table(
        'auth_user_roles',
        sa.Column('identity_id', sa.String(36), sa.ForeignKey('users_identity.id', ondelete='CASCADE', onupdate='CASCADE'), primary_key=True),
        sa.Column('role_id', sa.String(36), sa.ForeignKey('auth_roles.id', ondelete='CASCADE', onupdate='CASCADE'), primary_key=True),
        sa.Column('expires_at', sa.DateTime(), nullable=True)
    )

    # 14. platform_audit_logs
    op.create_table(
        'platform_audit_logs',
        sa.Column('id', sa.String(36), primary_key=True, nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('actor_id', sa.String(36), sa.ForeignKey('users_identity.id', ondelete='SET NULL', onupdate='CASCADE'), nullable=True),
        sa.Column('actor_type', sa.String(50), nullable=False, server_default='USER'),
        sa.Column('entity_type', sa.String(100), nullable=False),
        sa.Column('entity_id', sa.String(36), nullable=True),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('state_before', sa.JSON(), nullable=True),
        sa.Column('state_after', sa.JSON(), nullable=True),
        sa.Column('previous_hash', sa.String(64), nullable=True),
        sa.Column('current_hash', sa.String(64), nullable=False),
        sa.Column('correlation_id', sa.String(36), nullable=False),
        sa.Column('request_id', sa.String(50), nullable=False),
        sa.Column('request_method', sa.String(10), nullable=False),
        sa.Column('endpoint', sa.Text(), nullable=False),
        sa.Column('response_status', sa.Integer(), nullable=False),
        sa.Column('latency_ms', sa.Integer(), nullable=False),
        sa.Column('source_service', sa.String(100), nullable=False, server_default='auth_service'),
        sa.Column('event_version', sa.String(10), nullable=False, server_default='v1'),
        sa.Column('schema_version', sa.String(10), nullable=False, server_default='1.0.0'),
        sa.Column('signature_algorithm', sa.String(50), nullable=False, server_default='HmacSHA256'),
        sa.Column('checksum_verified', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(36), nullable=True),
        sa.Column('updated_by', sa.String(36), nullable=True),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(36), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1')
    )
    op.create_index('idx_audit_created_at', 'platform_audit_logs', ['created_at'])
    op.create_index('idx_audit_actor', 'platform_audit_logs', ['actor_id'])

def downgrade() -> None:
    op.drop_index('idx_audit_actor', table_name='platform_audit_logs')
    op.drop_index('idx_audit_created_at', table_name='platform_audit_logs')
    op.drop_table('platform_audit_logs')
    op.drop_table('auth_user_roles')
    op.drop_table('auth_role_permissions')
    op.drop_index('idx_roles_parent', table_name='auth_roles')
    op.drop_table('auth_roles')
    op.drop_index('idx_permissions_scope', table_name='auth_permissions')
    op.drop_table('auth_permissions')
    op.drop_table('auth_permission_groups')
    op.drop_table('auth_permission_categories')
    op.drop_index('idx_sessions_refresh', table_name='users_sessions')
    op.drop_index('idx_sessions_identity', table_name='users_sessions')
    op.drop_table('users_sessions')
    op.drop_table('user_trusted_devices')
    op.drop_table('user_backup_codes')
    op.drop_table('user_emergency_contacts')
    op.drop_table('users_credentials')
    op.drop_table('password_policies')
    op.drop_index('ix_users_identity_tenant_login', table_name='users_identity')
    op.drop_table('users_identity')
