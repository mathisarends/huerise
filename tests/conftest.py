from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import httpx2
import pytest
from dishka import Provider, Scope, provide
from fastapi import FastAPI
from fastapi_canon import Composition
from fastapi_canon.integrations import Database
from fastapi_canon.testing import running
from pydantic import SecretStr

from huerise.composition import create_composition
from huerise.env import EnvSettings
from huerise.features.alarms.application.service import Clock
from huerise.features.sunrise.application.ports import Bridge
from huerise.features.sunrise.domain.model import Scene, Sunrise


class TestClock(Clock):
    instant = datetime(2026, 12, 27, 21, tzinfo=UTC)

    def now(self) -> datetime:
        return self.instant


class TestBridge:
    def __init__(self) -> None:
        self.starts: list[Sunrise] = []

    async def list_scenes(self) -> list[Scene]:
        return [Scene(UUID(int=10), "Dawn", "Bedroom", "room")]

    async def start(self, sunrise: Sunrise) -> None:
        self.starts.append(sunrise)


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
def env(tmp_path: Path) -> EnvSettings:
    path = tmp_path / "profiles.yml"
    path.write_text("profiles: {morning: {scene: Bedroom/Dawn, duration: 30m}}")
    return EnvSettings(
        api_key=SecretStr("test-api-key"),
        database=tmp_path / "alarms.sqlite3",
        config=path,
    )


@pytest.fixture
def bridge() -> TestBridge:
    return TestBridge()


@pytest.fixture
def clock() -> TestClock:
    return TestClock()


@pytest.fixture
def composition(env: EnvSettings, bridge: TestBridge, clock: TestClock) -> Composition:
    return create_composition(env).override(TestProvider(bridge, clock))


@pytest.fixture
def app(composition: Composition) -> FastAPI:
    return composition.for_test(
        features=["platform", "sunrise", "alarms"], database=Database.for_test()
    ).build(FastAPI(), jobs=False)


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
