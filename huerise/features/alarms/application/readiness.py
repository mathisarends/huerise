import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from huerise.clock import Clock
from huerise.features.sunrise.application import Bridge
from huerise.features.sunrise.domain import BridgeNotConfigured, BridgeUnavailable

_MAX_POLL_AGE = timedelta(seconds=15)
_BRIDGE_TIMEOUT_SECONDS = 4


@dataclass(frozen=True, slots=True)
class StorageStatus:
    writable: bool
    next_start_at: datetime | None = None
    last_failure_at: datetime | None = None


class ProbeStorage(Protocol):
    async def __call__(self) -> StorageStatus: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class Readiness:
    database: bool
    scheduler: bool
    bridge: bool
    last_poll_at: datetime | None
    last_bridge_check_at: datetime | None
    next_start_at: datetime | None
    last_failure_at: datetime | None

    @property
    def ready(self) -> bool:
        return self.database and self.scheduler and self.bridge


class Heartbeat:
    def __init__(self) -> None:
        self.last_poll: datetime | None = None
        self.last_bridge_check: datetime | None = None


class CheckReadiness:
    def __init__(
        self,
        heartbeat: Heartbeat,
        bridge: Bridge,
        storage: ProbeStorage,
        *,
        clock: Clock,
    ) -> None:
        self.heartbeat = heartbeat
        self.bridge = bridge
        self.storage = storage
        self.clock = clock

    async def __call__(self) -> Readiness:
        online = await self._bridge_online()
        database = await self.storage()
        last_poll = self.heartbeat.last_poll
        recent = (
            last_poll is not None
            and timedelta(0) <= self.clock() - last_poll <= _MAX_POLL_AGE
        )
        return Readiness(
            database=database.writable,
            scheduler=recent,
            bridge=online,
            last_poll_at=last_poll,
            last_bridge_check_at=self.heartbeat.last_bridge_check,
            next_start_at=database.next_start_at,
            last_failure_at=database.last_failure_at,
        )

    async def _bridge_online(self) -> bool:
        try:
            async with asyncio.timeout(_BRIDGE_TIMEOUT_SECONDS):
                await self.bridge.list_scenes()
        except BridgeNotConfigured, BridgeUnavailable, TimeoutError:
            return False
        self.heartbeat.last_bridge_check = self.clock()
        return True
