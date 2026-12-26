import argparse
import asyncio
import json
import sys
from importlib.metadata import version
from typing import Never
from uuid import UUID

from pydantic import BaseModel, ValidationError
from pydantic_core import to_jsonable_python

from huerise.client import (
    ApiError,
    CreateAlarm,
    HueriseClient,
    StartedResponse,
    SunriseRequest,
    UpdateAlarm,
    Weekday,
)
from huerise.env import EnvSettings
from huerise.features.sunrise.infrastructure.profiles import parse_duration


class UsageError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Never:
        raise UsageError(message)


def _parser() -> Parser:
    output = Parser(add_help=False)
    output.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    parser = Parser(
        prog="huerise", description="Wake up with Philips Hue", parents=[output]
    )
    parser.add_argument("--version", action="version", version=version("huerise"))
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser(
        "serve", help="Migrate the database and start the HTTP and MCP server"
    )
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)

    for name in ("profiles", "scenes", "alarms"):
        commands.add_parser(name, parents=[output], help=f"List {name}")
    for name in ("skip-next", "delete-alarm"):
        command = commands.add_parser(name, parents=[output])
        command.add_argument("id", type=UUID)

    start = commands.add_parser("start", parents=[output], help="Start a sunrise now")
    start.add_argument("profile", nargs="?")
    start.add_argument("--scene")
    start.add_argument("--duration", type=parse_duration, metavar="30m")
    for name in ("create-alarm", "update-alarm"):
        edit = name == "update-alarm"
        command = commands.add_parser(name, parents=[output])
        if edit:
            command.add_argument("id", type=UUID)
        command.add_argument(
            "--time",
            dest="wake_time",
            required=not edit,
            metavar="07:30",
            help="Local time of full brightness",
        )
        command.add_argument("--timezone", required=not edit, metavar="Europe/Berlin")
        repeat = command.add_mutually_exclusive_group(required=not edit)
        repeat.add_argument("--date", dest="on_date", metavar="YYYY-MM-DD")
        repeat.add_argument(
            "--weekdays", nargs="+", type=Weekday, choices=list(Weekday)
        )
        target = command.add_mutually_exclusive_group()
        target.add_argument("--scene")
        target.add_argument("--profile")
        command.add_argument("--duration", type=parse_duration, metavar="30m")
        command.add_argument(
            "--enabled",
            action=argparse.BooleanOptionalAction,
            default=None if edit else True,
        )
    return parser


def _serve(args: argparse.Namespace, env: EnvSettings) -> None:
    import uvicorn
    from fastapi_canon.integrations.database import run_migrations

    env.database.resolve().parent.mkdir(parents=True, exist_ok=True)
    run_migrations("huerise.main:app", "upgrade", "head")
    uvicorn.run(
        "huerise.main:app", host=args.host, port=args.port, workers=1, access_log=False
    )


async def _call(
    args: argparse.Namespace, client: HueriseClient
) -> BaseModel | list | None:
    api = client.huerise
    match args.command:
        case "profiles":
            return await api.list_profiles()
        case "scenes":
            return await api.list_scenes()
        case "alarms":
            return await api.list_alarms()
        case "skip-next":
            return await api.skip_next(alarm_id=args.id)
        case "delete-alarm":
            return await api.delete_alarm(alarm_id=args.id)
        case "start":
            if args.profile and args.scene:
                raise UsageError("Choose either a profile or --scene")
            return await api.start(
                body=SunriseRequest(
                    profile=args.profile,
                    scene=args.scene,
                    duration_seconds=args.duration,
                )
            )

    values = {
        key: value
        for key, value in {
            "wake_time": args.wake_time,
            "timezone": args.timezone,
            "on_date": args.on_date,
            "weekdays": args.weekdays,
            "enabled": args.enabled,
            "scene": args.scene,
            "profile": args.profile,
            "duration_seconds": args.duration,
        }.items()
        if value is not None
    }
    if args.command == "create-alarm":
        return await api.create_alarm(body=CreateAlarm.model_validate(values))
    if not values:
        raise UsageError("Supply at least one change")
    return await api.update_alarm(
        alarm_id=args.id, body=UpdateAlarm.model_validate(values)
    )


async def _request(args: argparse.Namespace, env: EnvSettings) -> None:
    headers = {"Authorization": f"Bearer {env.api_key.get_secret_value()}"}
    async with HueriseClient(env.url, headers=headers, timeout_seconds=45) as client:
        result = await _call(args, client)
    if getattr(args, "json", False):
        print(json.dumps(to_jsonable_python(result, by_alias=False)))
    elif isinstance(result, StartedResponse):
        print(
            f"{result.scene} fades in over {result.duration_seconds}s, until {result.ends_at.astimezone():%H:%M:%S}."
        )
    elif isinstance(result, list) and args.command == "profiles":
        for item in result:
            suffix = " (default)" if item.default else ""
            print(f"{item.name}{suffix}\t{item.scene}\t{item.duration_seconds}s")
    elif isinstance(result, list) and args.command == "scenes":
        for item in result:
            print(f"{item.id}\t{item.group or '?'}/{item.name}")
    elif result is None:
        print("Alarm deleted.")
    else:
        for alarm in result if isinstance(result, list) else [result]:
            print(
                f"{alarm.id}\t{alarm.wake_time} {alarm.timezone}\t{alarm.scene}\t{alarm.next_wake_at or 'inactive'}"
            )


def _report(message: str, code: str, status: int, as_json: bool) -> int:
    text = json.dumps({"error": message, "code": code}) if as_json else message
    print(text, file=sys.stderr)
    return status


def main() -> int:
    as_json = "--json" in sys.argv
    try:
        args = _parser().parse_args()
        env = EnvSettings()
        if args.command == "serve":
            _serve(args, env)
        else:
            asyncio.run(_request(args, env))
    except UsageError as error:
        return _report(str(error), "usage", 2, as_json)
    except ValidationError as error:
        issue = error.errors(include_input=False)[0]
        field = ".".join(map(str, issue["loc"]))
        return _report(f"{field} {issue['msg']}", "config_invalid", 2, as_json)
    except ApiError as error:
        status = {401: 4, 404: 3, 409: 3, 422: 2, 502: 5}.get(error.status, 1)
        if error.code == "transport_error":
            status = 5
        elif error.code == "bridge_not_configured":
            status = 4
        return _report(error.message, error.code, status, as_json)
    return 0
