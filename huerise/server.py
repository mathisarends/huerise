import argparse
from importlib.metadata import version

import uvicorn
from fastapi_canon.integrations.database import run_migrations
from pydantic import ValidationError

from .env import EnvSettings


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="huerise")
    parser.add_argument("--version", action="version", version=version("huerise"))
    serve = parser.add_subparsers(required=True).add_parser(
        "serve", help="Migrate the database and start the HTTP and MCP server"
    )
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)

    try:
        env = EnvSettings()
    except ValidationError as error:
        issue = error.errors(include_input=False)[0]
        parser.error(f"{issue['loc'][0]}: {issue['msg']}")

    env.database.resolve().parent.mkdir(parents=True, exist_ok=True)
    run_migrations("huerise.main:app", "upgrade", "head")
    uvicorn.run(
        "huerise.main:app", host=args.host, port=args.port, workers=1, access_log=False
    )
