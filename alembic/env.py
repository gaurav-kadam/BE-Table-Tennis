from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool
from sqlalchemy.dialects.mysql.base import MySQLDDLCompiler
from sqlalchemy.schema import DefaultClause
from sqlalchemy.types import JSON

from alembic import context

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.config import settings
from app.db.base import Base

# Import every model so autogenerate can "see" all tables
from app.models import User
from app.models.role import Role
from app.models.tournament import Tournament
from app.models.player import Player
from app.models.team import Team
from app.models.official import Official
from app.models.match import Match, MatchGame, MatchEvent

# MySQL requires JSON defaults to be expressions. Historical revisions and
# the Table Tennis downgrade declare the empty-array default as the literal
# string "[]"; render only that MySQL JSON default as the expression ('[]').
_mysql_get_column_default_string = MySQLDDLCompiler.get_column_default_string


def _get_mysql_column_default_string(self, column):
    server_default = column.server_default
    if (
        isinstance(column.type, JSON)
        and isinstance(server_default, DefaultClause)
        and isinstance(server_default.arg, str)
        and server_default.arg == "[]"
    ):
        return f"({self.render_default_string(server_default.arg)})"

    return _mysql_get_column_default_string(self, column)


MySQLDDLCompiler.get_column_default_string = _get_mysql_column_default_string

config = context.config

config.set_main_option("sqlalchemy.url", settings.DB_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


target_metadata = Base.metadata

def run_migrations_offline() -> None:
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
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
