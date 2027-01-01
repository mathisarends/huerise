from alembic import context
from sqlalchemy import URL, NullPool, create_engine

from huerise.env import DatabaseSettings
from huerise.features.alarms.infrastructure.models import Base

database = context.config.attributes.get("database") or DatabaseSettings().database
# sqlite3 commits DDL immediately unless autocommit is explicitly off.
engine = create_engine(
    URL.create("sqlite", database=str(database.resolve())),
    connect_args={"autocommit": False},
    poolclass=NullPool,
)
with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,
        transactional_ddl=True,
    )
    with context.begin_transaction():
        context.run_migrations()
