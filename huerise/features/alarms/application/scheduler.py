from uuid import UUID

from huerise.clock import Clock
from huerise.features.alarms.domain import (
    AlarmRepository,
    AlarmRun,
    Outcome,
    RunRepository,
    RunStatus,
)


class ClaimDue:
    def __init__(
        self, alarms: AlarmRepository, runs: RunRepository, clock: Clock
    ) -> None:
        self.alarms = alarms
        self.runs = runs
        self.clock = clock

    async def __call__(self) -> UUID | None:
        now = self.clock()
        alarm = await self.alarms.due(now)
        if alarm and alarm.next_wake_at:
            run = AlarmRun.scheduled(alarm, now)
            outcome = Outcome.CLAIMED
            if run.wake_at <= now:
                run = run.finish(RunStatus.MISSED, now)
                outcome = Outcome.MISSED
            if await self.alarms.save(alarm.advance(now, outcome)):
                await self.runs.add(run)
        return await self.runs.due(now)
