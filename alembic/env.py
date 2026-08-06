from logging.config import fileConfig
import os
from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@postgres:5432/platform")
config.set_main_option("sqlalchemy.url", db_url)

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.shared.events.outbox import Base
import src.domain.students.infrastructure.models
import src.domain.academics.infrastructure.models
import src.domain.finance.infrastructure.models
import src.domain.admissions.infrastructure.models
import src.domain.communication.infrastructure.models
import src.domain.analytics.infrastructure.models
import src.domain.crm.infrastructure.models
import src.domain.attendance.infrastructure.models
import src.domain.hr.infrastructure.models
import src.domain.library.infrastructure.models
import src.domain.inventory.infrastructure.models
import src.shared.events.inbox
import src.shared.events.audit
import src.domain.ai.infrastructure.models
import src.domain.lms.domain.models
import src.domain.transport.domain.models
import src.domain.hostel.infrastructure.models
import src.domain.timetable.infrastructure.models
import src.domain.onboarding.infrastructure.models
import src.domain.billing.infrastructure.models
import src.domain.super_admin.infrastructure.models

target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = config.attributes.get("connection", None)
    if connectable is None:
        from sqlalchemy import create_engine
        url = config.get_main_option("sqlalchemy.url")
        connectable = create_engine(url, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata,
            render_as_batch=True
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
