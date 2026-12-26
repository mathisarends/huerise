import logging
from dataclasses import dataclass, replace
from datetime import datetime
from math import ceil
from uuid import UUID

from huerise.features.alarms.application.service import Clock
from huerise.features.alarms.domain.alarm import Outcome
from huerise.features.alarms.domain.repository import AlarmRepository
from huerise.features.sunrise.application.service import StartSunrise
from huerise.features.sunrise.domain.errors import (
    AmbiguousScene,
    BridgeNotConfigured,
    BridgeUnavailable,
    UnknownScene,
)
from huerise.features.sunrise.domain.model import Sunrise

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Occurrence:
    alarm_id: UUID
    wake_at: datetime
    sunrise: Sunrise


class ClaimDue:
    def __init__(self, alarms: AlarmRepository, clock: Clock) -> None:
        self.alarms = alarms
        self.clock = clock

    async def __call__(self) -> Occurrence | None:
        now = self.clock.now()
        alarm = await self.alarms.due(now)
        if alarm is None or alarm.next_wake_at is None:
            return None
        if alarm.next_wake_at <= now:
            await self.alarms.save(alarm.advance(now, Outcome.MISSED))
            return None
        if not await self.alarms.save(alarm.advance(now, Outcome.CLAIMED)):
            return None
        return Occurrence(alarm.id, alarm.next_wake_at, alarm.sunrise)


class Dispatch:
    def __init__(
        self, start: StartSunrise, alarms: AlarmRepository, clock: Clock
    ) -> None:
        self.start = start
        self.alarms = alarms
        self.clock = clock

    async def __call__(self, occurrence: Occurrence) -> None:
        remaining = ceil((occurrence.wake_at - self.clock.now()).total_seconds())
        result = Outcome.MISSED
        if remaining > 0:
            try:
                duration = min(remaining, occurrence.sunrise.duration_seconds)
                await self.start(replace(occurrence.sunrise, duration_seconds=duration))
                result = Outcome.STARTED
            except (
                AmbiguousScene,
                BridgeNotConfigured,
                BridgeUnavailable,
                UnknownScene,
            ) as error:
                logger.warning(
                    "Alarm %s failed (%s)", occurrence.alarm_id, type(error).__name__
                )
                result = Outcome.FAILED
        await self.alarms.finish(occurrence.alarm_id, occurrence.wake_at, result)
