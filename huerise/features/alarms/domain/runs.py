from datetime import datetime
from typing import Protocol

from .alarm import AlarmId
from .run import AlarmRun, RunId


class RunRepository(Protocol):
    async def add(self, run: AlarmRun) -> None: ...

    async def get(self, run_id: RunId) -> AlarmRun | None: ...

    async def due(self, now: datetime) -> RunId | None: ...

    async def active(self) -> list[AlarmRun]: ...

    async def restore_skip(
        self, alarm_id: AlarmId, wake_at: datetime, now: datetime
    ) -> None: ...

    async def history(
        self, *, alarm_id: AlarmId | None, limit: int
    ) -> list[AlarmRun]: ...

    async def save(self, run: AlarmRun) -> AlarmRun: ...
