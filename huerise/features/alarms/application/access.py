from asyncio import Lock
from contextlib import AbstractAsyncContextManager
from dataclasses import replace
from datetime import datetime
from typing import Protocol
from uuid import UUID

from huerise.features.alarms.domain import (
    AlarmRun,
    Failure,
    RunId,
    RunRepository,
    RunStatus,
)


class RunScope(Protocol):
    def open(self) -> AbstractAsyncContextManager[RunRepository]: ...


class RunAccess:
    def __init__(self, scope: RunScope) -> None:
        self.scope = scope
        self.lock = Lock()

    async def get(self, run_id: RunId) -> AlarmRun | None:
        async with self.scope.open() as runs:
            return await runs.get(run_id)

    async def track(self, run: AlarmRun) -> None:
        async with self.scope.open() as runs:
            others = await _overlapping(runs, run)
            await _retire(runs, others, run.updated_at)
            await runs.add(run)

    async def reserve(self, run: AlarmRun) -> AlarmRun:
        async with self.scope.open() as runs:
            others = await _overlapping(runs, run)
            if any(_newer(other, run) for other in others):
                return await runs.save(
                    run.finish(
                        RunStatus.INTERRUPTED, run.updated_at, Failure.SUPERSEDED
                    )
                )
            await _retire(runs, others, run.updated_at)
            return await runs.save(run)

    async def save(self, run: AlarmRun) -> AlarmRun:
        async with self.scope.open() as runs:
            return await runs.save(run)

    async def succeed(self, run: AlarmRun, successor: AlarmRun) -> None:
        async with self.scope.open() as runs:
            await runs.save(run)
            await runs.add(successor)

    async def recheck(self, light_id: UUID, now: datetime) -> None:
        async with self.lock, self.scope.open() as runs:
            for run in await runs.active():
                if (
                    run.status == RunStatus.RUNNING
                    and run.target
                    and run.target.includes(light_id)
                ):
                    await runs.save(replace(run, next_check_at=now))


async def _overlapping(runs: RunRepository, run: AlarmRun) -> list[AlarmRun]:
    if run.target is None:
        return []
    overlaps = []
    for other in await runs.active():
        if other.id != run.id and other.target and run.target.overlaps(other.target):
            overlaps.append(other)
    return overlaps


def _newer(other: AlarmRun, run: AlarmRun) -> bool:
    if other.scheduled_at != run.scheduled_at:
        return other.scheduled_at > run.scheduled_at
    return other.alarm_id is None


async def _retire(runs: RunRepository, others: list[AlarmRun], now: datetime) -> None:
    for other in others:
        await runs.save(other.finish(RunStatus.INTERRUPTED, now, Failure.SUPERSEDED))
