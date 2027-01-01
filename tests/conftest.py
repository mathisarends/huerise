import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import httpx2
import pytest
from dishka import Provider, Scope, provide
from fastapi import FastAPI
from fastapi_canon import Application, Scoped
from fastapi_canon.integrations.database import Database
from fastapi_canon.testing import running

from huerise.clock import Clock
from huerise.composition import create_application, logs
from huerise.features.alarms.application import ClaimDue, Dispatch
from huerise.features.sunrise.application import Bridge
from huerise.features.sunrise.domain import (
    BridgeUnavailable,
    Lamp,
    Reading,
    Scene,
    SceneLight,
    StopMode,
    Sunrise,
    Target,
    UnknownScene,
)
from huerise.presentation import create_mcp


class TestClock(Clock):
    instant = datetime(2026, 12, 27, 21, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.instant


class TestBridge:
    def __init__(self) -> None:
        self.starts: list[Sunrise] = []
        self.target = Target(UUID(int=10), (Lamp(UUID(int=20), 85.0),))
        self.readings = (
            Reading(UUID(int=20), is_on=True, brightness=1.0, reachable=True),
        )
        self.dimmed = asyncio.Event()
        self.dims: list[Target] = []
        self.fades: list[int] = []
        self.stops: list[StopMode] = []
        self.events: asyncio.Queue[UUID] = asyncio.Queue()
        self.fail: str | None = None

    async def resolve(self, scene: str) -> Target:
        if self.fail == "resolve":
            raise BridgeUnavailable
        if scene == "missing":
            raise UnknownScene
        return self.target

    async def observe(self, target: Target) -> tuple[Reading, ...]:
        if self.fail == "observe":
            raise BridgeUnavailable
        return self.readings

    async def dim(self, target: Target) -> None:
        self.dims.append(target)
        self.dimmed.set()
        if self.fail == "unsent":
            raise BridgeUnavailable(unsent=True)
        if self.fail == "dim":
            raise BridgeUnavailable

    async def fade(self, target: Target, duration_seconds: int) -> None:
        self.fades.append(duration_seconds)
        if self.fail == "fade":
            raise BridgeUnavailable

    async def stop(self, target: Target, mode: StopMode) -> None:
        self.stops.append(mode)
        if self.fail == "stop":
            raise BridgeUnavailable

    async def changes(self) -> AsyncIterator[UUID]:
        while True:
            yield await self.events.get()

    async def list_scenes(self) -> list[Scene]:
        if self.fail == "list":
            raise BridgeUnavailable
        return [Scene(UUID(int=10), "Dawn", "Bedroom", "room", (SceneLight(85),))]

    async def start(self, sunrise: Sunrise) -> Target:
        self.starts.append(sunrise)
        return self.target


class TestProvider(Provider):
    scope = Scope.APP

    def __init__(self, bridge: TestBridge, clock: TestClock) -> None:
        super().__init__()
        self._bridge = bridge
        self._clock = clock

    @provide
    def bridge(self) -> Bridge:
        return self._bridge

    @provide
    def clock(self) -> Clock:
        return self._clock


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "profiles.yml"
    path.write_text("profiles: {morning: {scene: Bedroom/Dawn, duration: 30m}}")
    database = tmp_path / "alarms.sqlite3"
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    monkeypatch.setenv("HUERISE_CONFIG", str(path))
    monkeypatch.setenv("HUERISE_DATABASE", str(database))
    return database


@pytest.fixture
def bridge() -> TestBridge:
    return TestBridge()


@pytest.fixture
def clock() -> TestClock:
    return TestClock()


@pytest.fixture
def application(database: Path, bridge: TestBridge, clock: TestClock) -> Application:
    return create_application().override(TestProvider(bridge, clock))


@pytest.fixture
def isolated(application: Application) -> Application:
    return application.for_test(
        features=["platform", "health", "sunrise", "alarms"],
        integrations=[logs, Database.for_test(), create_mcp()],
    )


@pytest.fixture
def app(isolated: Application) -> FastAPI:
    return isolated.build(FastAPI(), background=False)


@pytest.fixture
async def api(app: FastAPI) -> AsyncIterator[httpx2.AsyncClient]:
    async with (
        running(app),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=app),
            base_url="http://testserver",
            headers={"Authorization": "Bearer test-api-key"},
        ) as client,
    ):
        yield client


@pytest.fixture
async def worker(api, app):
    container = app.state.dishka_container
    return await container.get(Dispatch)


@pytest.fixture
async def claim(api, app):
    claims = await app.state.dishka_container.get(Scoped[ClaimDue])

    async def claim_once():
        async with claims.open() as claim_due:
            return await claim_due()

    return claim_once
