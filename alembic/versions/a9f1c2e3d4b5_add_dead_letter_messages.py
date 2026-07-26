"""Add dead_letter_messages table for Sprint S-4 DLQ.

Revision ID: a9f1c2e3d4b5
Revises: 1f6931873510
Create Date: 2026-07-27 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'a9f1c2e3d4b5'
down_revision = '1f6931873510'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'dead_letter_messages',
        sa.Column('id', sa.String(), primary_key=True, nullable=False),
        sa.Column('original_message_id', sa.String(), nullable=True),
        sa.Column('topic', sa.String(255), nullable=False),
        sa.Column('event_type', sa.String(255), nullable=False),
        sa.Column('payload', sa.JSON(), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=False),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column(
            'status',
            sa.Enum('PENDING', 'REPLAYED', 'DISCARDED', name='dlq_status', native_enum=False),
            nullable=False,
            server_default='PENDING',
        ),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    # Index for operator queries
    op.create_index(
        'ix_dead_letter_messages_original_message_id',
        'dead_letter_messages',
        ['original_message_id'],
    )
    op.create_index(
        'ix_dead_letter_messages_status',
        'dead_letter_messages',
        ['status'],
    )
    op.create_index(
        'ix_dead_letter_messages_created_at',
        'dead_letter_messages',
        ['created_at'],
    )


def downgrade() -> None:
    op.drop_index('ix_dead_letter_messages_created_at', table_name='dead_letter_messages')
    op.drop_index('ix_dead_letter_messages_status', table_name='dead_letter_messages')
    op.drop_index('ix_dead_letter_messages_original_message_id', table_name='dead_letter_messages')
    op.drop_table('dead_letter_messages')
    # Drop enum type (PostgreSQL only)
    op.execute("DROP TYPE IF EXISTS dlq_status")
