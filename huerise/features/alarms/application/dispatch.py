import logging
from dataclasses import replace
from datetime import timedelta
from math import ceil

from huerise.clock import Clock
from huerise.features.alarms.domain import (
    AlarmRun,
    Failure,
    RunChanged,
    RunId,
    RunStatus,
)
from huerise.features.sunrise.application import Bridge
from huerise.features.sunrise.domain import (
    AmbiguousScene,
    BridgeNotConfigured,
    BridgeUnavailable,
    UnknownScene,
)

from .access import RunAccess
from .progress import reconcile, retry, running, writing

logger = logging.getLogger(__name__)

_PERMANENT: dict[type[Exception], Failure] = {
    BridgeNotConfigured: Failure.BRIDGE_NOT_CONFIGURED,
    UnknownScene: Failure.SCENE_NOT_FOUND,
    AmbiguousScene: Failure.AMBIGUOUS_SCENE,
}
_SETTLE = timedelta(seconds=1)


class Dispatch:
    def __init__(self, access: RunAccess, bridge: Bridge, clock: Clock) -> None:
        self.access = access
        self.bridge = bridge
        self.clock = clock

    async def __call__(self, run_id: RunId) -> None:
        async with self.access.lock:
            run = await self.access.get(run_id)
            if not run or not run.next_check_at or run.next_check_at > self.clock():
                return
            try:
                await self._step(run)
            except RunChanged:
                logger.info("Run %s changed before dispatch", run_id)

    async def _step(self, run: AlarmRun) -> None:
        initial_revision = run.revision
        if run.status != RunStatus.RUNNING:
            run = replace(run, attempts=run.attempts + 1)
        try:
            decision = await self._decide(run)
            if not decision.last_error and decision.status in (
                RunStatus.STARTING,
                RunStatus.FADING,
            ):
                run = await self.access.reserve(decision)
                if run.finished_at is not None:
                    return
                decision = await self._write(run)
        except BridgeUnavailable as error:
            if (
                error.unsent
                and run.status == RunStatus.STARTING
                and run.revision != initial_revision
            ):
                run = replace(run, status=RunStatus.PENDING, target=None)
            decision = retry(run, self.clock(), Failure.BRIDGE_UNAVAILABLE)
        except (BridgeNotConfigured, UnknownScene, AmbiguousScene) as error:
            decision = run.finish(
                RunStatus.FAILED, self.clock(), _PERMANENT[type(error)]
            )
        if decision.last_error and decision.last_error != run.last_error:
            logger.warning("Run %s: %s", run.id, decision.last_error)
        await self.access.save(replace(decision, updated_at=self.clock()))

    async def _decide(self, run: AlarmRun) -> AlarmRun:
        now = self.clock()
        if run.status == RunStatus.PENDING:
            if now >= run.wake_at:
                if run.last_error:
                    return run.finish(RunStatus.FAILED, now, run.last_error)
                return run.finish(RunStatus.MISSED, now)
            target = await self.bridge.resolve(run.sunrise.scene)
            now = self.clock()
            if now >= run.wake_at:
                return run.finish(RunStatus.MISSED, now)
            direct = run.wake_at - now <= _SETTLE
            status = RunStatus.FADING if direct else RunStatus.STARTING
            return writing(replace(run, target=target), now, status)
        if not run.target:
            return run.finish(RunStatus.FAILED, now, Failure.UNCONFIRMED)
        observed = await self.bridge.observe(run.target)
        return reconcile(run, self.clock(), run.target.check(observed))

    async def _write(self, run: AlarmRun) -> AlarmRun:
        target = run.target
        if not target:
            return run.finish(RunStatus.FAILED, self.clock(), Failure.UNCONFIRMED)
        if run.status == RunStatus.STARTING:
            await self.bridge.dim(target)
            return replace(
                run, status=RunStatus.DIMMED, next_check_at=self.clock() + _SETTLE
            )
        remaining = ceil((run.wake_at - self.clock()).total_seconds())
        duration = min(run.sunrise.duration_seconds, max(0, remaining))
        await self.bridge.fade(target, duration)
        return running(run, self.clock())
