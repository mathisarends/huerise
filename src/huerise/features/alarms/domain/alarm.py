from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID, uuid4

from huerise.features.alarms.domain.errors import InvalidSchedule, NoNextOccurrence
from huerise.features.alarms.domain.schedule import Schedule
from huerise.features.sunrise.domain.model import Sunrise


class Outcome(StrEnum):
    CLAIMED = "claimed"
    STARTED = "started"
    FAILED = "failed"
    MISSED = "missed"
    SKIPPED = "skipped"


@dataclass(frozen=True, slots=True)
class Alarm:
    id: UUID
    schedule: Schedule
    sunrise: Sunrise
    next_wake_at: datetime | None
    last_wake_at: datetime | None = None
    last_result: Outcome | None = None
    revision: int = 0

    @property
    def enabled(self) -> bool:
        return self.next_wake_at is not None

    @property
    def next_start_at(self) -> datetime | None:
        if self.next_wake_at is None:
            return None
        return self.next_wake_at - timedelta(seconds=self.sunrise.duration_seconds)

    @classmethod
    def create(
        cls, schedule: Schedule, sunrise: Sunrise, now: datetime, enabled: bool
    ) -> Alarm:
        wake = schedule.next_after(now)
        if wake is None:
            raise InvalidSchedule
        return cls(uuid4(), schedule, sunrise, wake if enabled else None)

    def update(
        self, schedule: Schedule, sunrise: Sunrise, now: datetime, enabled: bool
    ) -> Alarm:
        wake = self.next_wake_at
        if not enabled:
            wake = None
        elif schedule != self.schedule or not self.enabled:
            wake = schedule.next_after(now)
            if wake is None:
                raise InvalidSchedule
        return replace(
            self,
            schedule=schedule,
            sunrise=sunrise,
            next_wake_at=wake,
            revision=self.revision + 1,
        )

    def advance(self, now: datetime, outcome: Outcome) -> Alarm:
        if self.next_wake_at is None:
            raise NoNextOccurrence
        return replace(
            self,
            next_wake_at=self.schedule.next_after(max(now, self.next_wake_at)),
            last_wake_at=self.next_wake_at,
            last_result=outcome,
            revision=self.revision + 1,
        )
