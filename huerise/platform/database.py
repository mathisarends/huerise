from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi_canon.integrations.database import Database
from sqlalchemy import URL


def create_database(path: Path) -> Database:
    return Database(url=URL.create("sqlite+aiosqlite", database=str(path.resolve())))


def upgrade_database(path: Path, revision: str = "head") -> None:
    config = Config()
    config.set_main_option("script_location", "huerise:migrations")
    config.attributes["database"] = path
    command.upgrade(config, revision)
