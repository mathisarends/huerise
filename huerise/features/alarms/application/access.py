from asyncio import Lock
from dataclasses import replace
from datetime import datetime
from uuid import UUID

from fastapi_canon import ServiceScope

from huerise.features.alarms.domain import (
    AlarmRun,
    Failure,
    RunRepository,
    RunStatus,
)


class RunAccess:
    def __init__(self, scope: ServiceScope[RunRepository]) -> None:
        self.scope = scope
        self.lock = Lock()

    async def get(self, run_id: UUID) -> AlarmRun | None:
        async with self.scope() as runs:
            return await runs.get(run_id)

    async def track(self, run: AlarmRun) -> None:
        async with self.scope() as runs:
            await _supersede(runs, run)
            await runs.add(run)

    async def save(self, run: AlarmRun) -> AlarmRun:
        async with self.scope() as runs:
            if run.status == RunStatus.STARTING and not run.last_error:
                await _supersede(runs, run)
            return await runs.save(run)

    async def recheck(self, light_id: UUID, now: datetime) -> None:
        async with self.lock, self.scope() as runs:
            for run in await runs.active():
                if (
                    run.status == RunStatus.RUNNING
                    and run.target
                    and run.target.includes(light_id)
                ):
                    await runs.save(replace(run, next_check_at=now))


async def _supersede(runs: RunRepository, run: AlarmRun) -> None:
    if run.target is None:
        return
    for other in await runs.active():
        if other.id == run.id or other.target is None:
            continue
        if run.target.overlaps(other.target):
            await runs.save(
                other.finish(RunStatus.INTERRUPTED, run.updated_at, Failure.SUPERSEDED)
            )
