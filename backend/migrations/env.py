"""Runs migrations against DATABASE_URL."""

from alembic import context
from sqlalchemy import create_engine

from raaey_api.config import get_settings
from raaey_api.models import Base

# Tests pass their own database address.
url = context.config.attributes.get("url") or get_settings().database_url.get_secret_value()


def run() -> None:
    engine = create_engine(url, hide_parameters=True, connect_args={"connect_timeout": 5})
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Raaey migrations need a database connection")
run()
