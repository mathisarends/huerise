import argparse
import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, time
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from uuid import UUID

from dishka import Provider, Scope, provide
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi_canon.cli import main as canon
from fastapi_canon.integrations.database import installed_database
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import async_sessionmaker

from huerise.composition import create_composition
from huerise.env import EnvSettings
from huerise.features.alarms.domain import Alarm, Schedule, Weekday
from huerise.features.alarms.infrastructure.repository import SqlAlarmRepository
from huerise.features.health.presentation.router import router as health_router
from huerise.features.sunrise.application import Bridge
from huerise.features.sunrise.domain import (
    Lamp,
    Reading,
    Scene,
    SceneLight,
    StopMode,
    Sunrise,
    Target,
    UnknownScene,
)

_SCENES = (
    Scene(
        UUID(int=1), "Morgenrot", "Schlafzimmer", "room", (SceneLight(85, 0.46, 0.35),)
    ),
    Scene(
        UUID(int=2), "Goldstunde", "Schlafzimmer", "room", (SceneLight(70, mirek=400),)
    ),
    Scene(
        UUID(int=3), "Lavendel", "Schlafzimmer", "room", (SceneLight(60, 0.35, 0.21),)
    ),
    Scene(
        UUID(int=4), "Morgenblau", "Schlafzimmer", "room", (SceneLight(95, 0.2, 0.2),)
    ),
)


class DemoBridge:
    def __init__(self) -> None:
        self.on = False
        self.start_time = 0.0
        self.duration = 0
        self.events: asyncio.Queue[UUID] = asyncio.Queue()

    async def list_scenes(self) -> list[Scene]:
        return list(_SCENES)

    async def resolve(self, scene: str) -> Target:
        for item in _SCENES:
            if scene in (str(item.id), item.name, f"{item.group}/{item.name}"):
                return Target(item.id, (Lamp(UUID(int=10), item.lights[0].brightness),))
        raise UnknownScene

    async def start(self, sunrise: Sunrise) -> Target:
        target = await self.resolve(sunrise.scene)
        await self.fade(target, sunrise.duration_seconds)
        return target

    async def observe(self, target: Target) -> tuple[Reading, ...]:
        lamp = target.lamps[0]
        fraction = (
            min(1.0, (monotonic() - self.start_time) / self.duration)
            if self.duration
            else 0
        )
        return (
            Reading(
                lamp.id,
                self.on,
                1 + fraction * ((lamp.brightness or 100) - 1),
                reachable=True,
            ),
        )

    async def dim(self, target: Target) -> None:
        self.on = True
        self.duration = 0

    async def fade(self, target: Target, duration_seconds: int) -> None:
        self.on = True
        self.start_time = monotonic()
        self.duration = duration_seconds

    async def stop(self, target: Target, mode: StopMode) -> None:
        self.on = mode != StopMode.OFF

    async def changes(self) -> AsyncIterator[UUID]:
        while True:
            yield await self.events.get()


class DemoProvider(Provider):
    bridge = provide(DemoBridge, provides=Bridge, scope=Scope.APP)


async def prepare(app: FastAPI, *, seed: bool) -> None:
    db = installed_database(app)
    assert db and db.migrations
    async with db.database.open_engine() as engine:
        await db.migrations.upgrade(engine)
        if not seed:
            return
        days = tuple(Weekday)
        examples = (
            ("Arbeit", time(7, 30), days[:5], _SCENES[0], 1800, True),
            ("Wochenende", time(9), days[5:], _SCENES[1], 2700, True),
            (
                "Frühsport",
                time(6, 15),
                (Weekday.TUE, Weekday.THU),
                _SCENES[2],
                900,
                False,
            ),
        )
        async with async_sessionmaker(engine).begin() as session:
            repo = SqlAlarmRepository(session)
            for name, wake, repeat, scene, seconds, enabled in examples:
                await repo.add(
                    Alarm.create(
                        Schedule(wake, "Europe/Berlin", weekdays=repeat),
                        Sunrise(None, str(scene.id), seconds),
                        datetime.now(UTC),
                        enabled=enabled,
                        name=name,
                    )
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8417)
    parser.add_argument("--seed", action="store_true")
    parser.add_argument("--ui", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="huerise-web-") as directory:
        root = Path(directory)
        env = EnvSettings(
            api_key=SecretStr("demo"),
            config=root / "profiles.yml",
            database=root / "alarms.sqlite3",
        )
        server = FastAPI()
        server.include_router(health_router)
        app = create_composition(env).override(DemoProvider()).build(server)
        asyncio.run(prepare(app, seed=args.seed))
        if args.ui:
            app.mount("/", StaticFiles(directory=args.ui, html=True))
        address = ["--host", "127.0.0.1", "--port", str(args.port)]
        raise SystemExit(canon(["serve", "--app", "__main__:app", *address]))
