from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

from huerise.clock import Clock
from huerise.features.alarms.domain import (
    AlarmRun,
    Failure,
    RunId,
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
    Sunrise,
    UnknownScene,
)

from .access import RunAccess
from .progress import running


class RunControl:
    def __init__(self, access: RunAccess, bridge: Bridge, clock: Clock) -> None:
        self.access = access
        self.bridge = bridge
        self.clock = clock

    async def start(self, plan: Sunrise) -> AlarmRun:
        async with self.access.lock:
            requested = self.clock()
            target = await self.bridge.start(plan)
            now = self.clock()
            run = AlarmRun(
                id=RunId(uuid4()),
                alarm_id=None,
                sunrise=plan,
                target=target,
                scheduled_at=requested,
                wake_at=now + timedelta(seconds=plan.duration_seconds),
                updated_at=now,
                status=RunStatus.RUNNING,
                next_check_at=now,
                attempts=1,
            )
            active = running(run, now)
            await self.access.track(active)
            return active

    async def cancel(self, run_id: RunId, mode: StopMode) -> AlarmRun:
        async with self.access.lock:
            run = await self._active(run_id)
            return await self._cancel(run, mode)

    async def snooze(self, run_id: RunId, minutes: int) -> AlarmRun:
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

    async def _active(self, run_id: RunId) -> AlarmRun:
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
