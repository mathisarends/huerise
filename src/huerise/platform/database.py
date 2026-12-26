from pathlib import Path

from fastapi_canon.integrations import AlembicMigrations, Database
from sqlalchemy import URL

from huerise.env import EnvSettings


def create_database(env: EnvSettings) -> Database:
    return Database(
        url=URL.create("sqlite+aiosqlite", database=str(env.database.resolve())),
        migrations=AlembicMigrations(
            directory=Path(__file__).parent.parent / "migrations"
        ),
    )
