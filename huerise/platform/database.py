from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi_canon.integrations.database import Database
from sqlalchemy import URL

from huerise.env import EnvSettings


def create_database(env: EnvSettings) -> Database:
    return Database(
        url=URL.create("sqlite+aiosqlite", database=str(env.database.resolve()))
    )


def upgrade_database(path: Path, revision: str = "head") -> None:
    config = Config()
    config.set_main_option("script_location", "huerise:migrations")
    config.attributes["database"] = path
    command.upgrade(config, revision)
