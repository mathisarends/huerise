from dataclasses import replace
from uuid import UUID

from huerise.clock import Clock
from huerise.features.alarms.domain import (
    AlarmRun,
    Failure,
    RunInactive,
    RunNotFound,
    RunStatus,
    StopUnconfirmed,
)
from huerise.features.sunrise.application import Bridge
from huerise.features.sunrise.domain import (
    AmbiguousScene,
    BridgeNotConfigured,
    BridgeUnavailable,
    StopMode,
    UnknownScene,
)

from .access import RunAccess


class RunControl:
    def __init__(self, access: RunAccess, bridge: Bridge, clock: Clock) -> None:
        self.access = access
        self.bridge = bridge
        self.clock = clock

    async def cancel(self, run_id: UUID, mode: StopMode) -> AlarmRun:
        async with self.access.lock:
            run = await self._active(run_id)
            return await self._cancel(run, mode)

    async def snooze(self, run_id: UUID, minutes: int) -> AlarmRun:
        async with self.access.lock:
            run = await self._active(run_id)
            if not run.target:
                raise RunInactive
            cancelled = await self._cancel(run, StopMode.OFF)
            now = self.clock()
            child = run.snooze(now, minutes)
            async with self.access.scope() as runs:
                await runs.save(cancelled.finish(RunStatus.SNOOZED, now))
                await runs.add(child)
            return child

    async def _active(self, run_id: UUID) -> AlarmRun:
        run = await self.access.get(run_id)
        if run is None:
            raise RunNotFound
        if run.finished_at is not None or self.clock() >= run.wake_at:
            raise RunInactive
        return run

    async def _cancel(self, run: AlarmRun, mode: StopMode) -> AlarmRun:
        pending = Failure.STOP_UNCONFIRMED if run.target else None
        stopped = await self.access.save(
            run.finish(RunStatus.CANCELLED, self.clock(), pending)
        )
        if not run.target:
            return stopped
        try:
            await self.bridge.stop(run.target, mode)
        except (
            BridgeNotConfigured,
            BridgeUnavailable,
            UnknownScene,
            AmbiguousScene,
        ) as error:
            raise StopUnconfirmed from error
        return await self.access.save(replace(stopped, last_error=None))
