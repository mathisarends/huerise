from dataclasses import dataclass, replace
from datetime import date, time

from huerise.clock import Clock
from huerise.features.alarms.domain import (
    Alarm,
    AlarmChanged,
    AlarmId,
    AlarmNotFound,
    AlarmRepository,
    AlarmRun,
    Outcome,
    RunRepository,
    RunStatus,
    Schedule,
    Weekday,
)
from huerise.features.sunrise.application import ResolveSunrise


@dataclass(frozen=True, slots=True)
class Changes:
    name: str | None = None
    wake_time: time | None = None
    timezone: str | None = None
    on_date: date | None = None
    weekdays: tuple[Weekday, ...] | None = None
    profile: str | None = None
    scene: str | None = None
    duration_seconds: int | None = None
    enabled: bool | None = None

    def apply_to(self, previous: Schedule) -> Schedule:
        on_date, weekdays = previous.on_date, previous.weekdays
        if self.on_date is not None or self.weekdays is not None:
            on_date, weekdays = self.on_date, self.weekdays or ()
        return Schedule(
            wake_time=self.wake_time or previous.wake_time,
            timezone=previous.timezone if self.timezone is None else self.timezone,
            on_date=on_date,
            weekdays=weekdays,
        )


class AlarmService:
    def __init__(
        self,
        alarms: AlarmRepository,
        plans: ResolveSunrise,
        clock: Clock,
        *,
        runs: RunRepository,
    ) -> None:
        self.alarms = alarms
        self.runs = runs
        self.plans = plans
        self.clock = clock

    async def update(
        self,
        alarm_id: AlarmId,
        changes: Changes,
        *,
        expected_revision: int | None = None,
    ) -> Alarm:
        alarm = await self.get_alarm(alarm_id, expected_revision=expected_revision)
        schedule = changes.apply_to(alarm.schedule)
        sunrise = alarm.sunrise
        if changes.profile is not None or changes.scene is not None:
            duration = changes.duration_seconds
            if changes.scene is not None and duration is None:
                duration = sunrise.duration_seconds
            sunrise = await self.plans(
                profile=changes.profile,
                scene=changes.scene,
                duration_seconds=duration,
            )
        elif changes.duration_seconds is not None:
            sunrise = replace(sunrise, duration_seconds=changes.duration_seconds)
        enabled = alarm.enabled if changes.enabled is None else changes.enabled
        return await self._save(
            alarm.update(
                schedule, sunrise, self.clock(), enabled=enabled, name=changes.name
            )
        )

    async def skip_next(
        self, alarm_id: AlarmId, *, expected_revision: int | None = None
    ) -> Alarm:
        alarm = await self.get_alarm(alarm_id, expected_revision=expected_revision)
        now = self.clock()
        skipped = await self._save(alarm.advance(now, Outcome.SKIPPED))
        run = AlarmRun.scheduled(alarm, now)
        await self.runs.add(run.finish(RunStatus.SKIPPED, now))
        return skipped

    async def undo_skip(
        self, alarm_id: AlarmId, *, expected_revision: int | None = None
    ) -> Alarm:
        alarm = await self.get_alarm(alarm_id, expected_revision=expected_revision)
        now = self.clock()
        restored = await self._save(alarm.undo_skip(now))
        assert restored.next_wake_at is not None
        await self.runs.restore_skip(alarm_id, restored.next_wake_at, now)
        return restored

    async def get_alarm(
        self, alarm_id: AlarmId, *, expected_revision: int | None = None
    ) -> Alarm:
        alarm = await self.alarms.get_by_id(alarm_id)
        if alarm is None:
            raise AlarmNotFound
        if expected_revision is not None and alarm.revision != expected_revision:
            raise AlarmChanged
        return alarm

    async def create(
        self,
        schedule: Schedule,
        *,
        name: str | None = None,
        profile: str | None = None,
        scene: str | None = None,
        duration_seconds: int | None = None,
        enabled: bool = True,
    ) -> Alarm:
        sunrise = await self.plans(
            profile=profile, scene=scene, duration_seconds=duration_seconds
        )
        alarm = Alarm.create(
            schedule, sunrise, self.clock(), enabled=enabled, name=name
        )
        await self.alarms.add(alarm)
        return alarm

    async def delete(
        self, alarm_id: AlarmId, *, expected_revision: int | None = None
    ) -> None:
        if not await self.alarms.delete(alarm_id, revision=expected_revision):
            if expected_revision is not None and await self.alarms.get_by_id(alarm_id):
                raise AlarmChanged
            raise AlarmNotFound

    async def _save(self, alarm: Alarm) -> Alarm:
        if not await self.alarms.save(alarm):
            raise AlarmChanged
        return alarm
