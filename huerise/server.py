import argparse
import sys
from importlib.metadata import version

from alembic.util import CommandError
from fastapi_canon.cli import main as canon
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from .env import DatabaseSettings, EnvSettings
from .pairing import pair
from .platform.database import upgrade_database

_APP = "huerise.main:app"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="huerise")
    parser.add_argument("--version", action="version", version=version("huerise"))
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser(
        "setup", help="Pair a Hue Bridge and print the settings for .env"
    )
    setup.add_argument("--bridge", metavar="IP", help="Skip bridge discovery")
    serve = commands.add_parser(
        "serve", help="Migrate the database and start the HTTP and MCP server"
    )
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument(
        "--reload", action="store_true", help="Restart on source changes in development"
    )
    serve.add_argument(
        "--timeout-graceful-shutdown",
        type=int,
        metavar="SECONDS",
        help="Limit the wait for open connections on shutdown",
    )
    args = parser.parse_args(argv)
    if args.command == "setup":
        return pair(args.bridge)
    timeout = args.timeout_graceful_shutdown
    if timeout is not None and timeout < 0:
        serve.error("--timeout-graceful-shutdown must be non-negative")

    try:
        EnvSettings()
    except ValidationError as error:
        issue = error.errors(include_input=False)[0]
        parser.error(f"{issue['loc'][0]}: {issue['msg']}")

    database = DatabaseSettings().database
    database.resolve().parent.mkdir(parents=True, exist_ok=True)
    try:
        upgrade_database(database)
    except (CommandError, SQLAlchemyError) as error:
        print(f"Database upgrade failed: {error}", file=sys.stderr)
        return 2

    options = ["--host", args.host, "--port", str(args.port)]
    if args.reload:
        options.append("--reload")
    if timeout is not None:
        options.extend(["--timeout-graceful-shutdown", str(timeout)])
    return canon(["serve", "--app", _APP, *options])
