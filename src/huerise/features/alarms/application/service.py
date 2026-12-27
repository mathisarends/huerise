from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time
from uuid import UUID

from huerise.features.alarms.domain.alarm import Alarm, Outcome
from huerise.features.alarms.domain.errors import AlarmChanged, AlarmNotFound
from huerise.features.alarms.domain.repository import AlarmRepository
from huerise.features.alarms.domain.schedule import Schedule, Weekday
from huerise.features.sunrise.application.service import SunrisePlans


class Clock:
    def now(self) -> datetime:
        return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class Changes:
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
        self, alarms: AlarmRepository, plans: SunrisePlans, clock: Clock
    ) -> None:
        self.alarms = alarms
        self.plans = plans
        self.clock = clock

    async def get_alarm(self, alarm_id: UUID) -> Alarm:
        alarm = await self.alarms.get_by_id(alarm_id)
        if alarm is None:
            raise AlarmNotFound
        return alarm

    async def create(
        self,
        schedule: Schedule,
        *,
        profile: str | None = None,
        scene: str | None = None,
        duration_seconds: int | None = None,
        enabled: bool = True,
    ) -> Alarm:
        sunrise = await self.plans.resolve(
            profile=profile, scene=scene, duration_seconds=duration_seconds
        )
        alarm = Alarm.create(schedule, sunrise, self.clock.now(), enabled)
        await self.alarms.add(alarm)
        return alarm

    async def update(self, alarm_id: UUID, changes: Changes) -> Alarm:
        alarm = await self.get_alarm(alarm_id)
        schedule = changes.apply_to(alarm.schedule)
        sunrise = alarm.sunrise
        if changes.profile is not None or changes.scene is not None:
            duration = changes.duration_seconds
            if changes.scene is not None and duration is None:
                duration = sunrise.duration_seconds
            sunrise = await self.plans.resolve(
                profile=changes.profile,
                scene=changes.scene,
                duration_seconds=duration,
            )
        elif changes.duration_seconds is not None:
            sunrise = replace(sunrise, duration_seconds=changes.duration_seconds)
        enabled = alarm.enabled if changes.enabled is None else changes.enabled
        return await self._save(
            alarm.update(schedule, sunrise, self.clock.now(), enabled)
        )

    async def skip_next(self, alarm_id: UUID) -> Alarm:
        alarm = await self.get_alarm(alarm_id)
        return await self._save(alarm.advance(self.clock.now(), Outcome.SKIPPED))

    async def _save(self, alarm: Alarm) -> Alarm:
        if not await self.alarms.save(alarm):
            raise AlarmChanged
        return alarm

    async def delete(self, alarm_id: UUID) -> None:
        if not await self.alarms.delete(alarm_id):
            raise AlarmNotFound
