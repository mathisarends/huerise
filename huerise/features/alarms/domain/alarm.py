from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Self
from uuid import UUID, uuid4

from huerise.features.sunrise.domain import Sunrise

from .errors import InvalidSchedule, NoNextOccurrence
from .schedule import Schedule


class Outcome(StrEnum):
    CLAIMED = "claimed"
    STARTED = "started"
    FAILED = "failed"
    MISSED = "missed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"
    INTERRUPTED = "interrupted"
    SNOOZED = "snoozed"


@dataclass(frozen=True, slots=True)
class Alarm:
    id: UUID
    schedule: Schedule
    sunrise: Sunrise
    next_wake_at: datetime | None
    last_wake_at: datetime | None = None
    last_result: Outcome | None = None
    revision: int = 0
    name: str | None = None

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
        cls,
        schedule: Schedule,
        sunrise: Sunrise,
        now: datetime,
        *,
        enabled: bool,
        name: str | None = None,
    ) -> Self:
        wake = schedule.next_after(now)
        if wake is None:
            raise InvalidSchedule
        return cls(
            uuid4(),
            schedule,
            sunrise,
            wake if enabled else None,
            name=None if name == "" else name,
        )

    def update(
        self,
        schedule: Schedule,
        sunrise: Sunrise,
        now: datetime,
        *,
        enabled: bool,
        name: str | None = None,
    ) -> Self:
        wake = self.next_wake_at
        if not enabled:
            wake = None
        elif schedule != self.schedule or not self.enabled:
            wake = schedule.next_after(now)
            if wake is None:
                raise InvalidSchedule
        if name is None:
            name = self.name
        return replace(
            self,
            schedule=schedule,
            sunrise=sunrise,
            name=None if name == "" else name,
            next_wake_at=wake,
            revision=self.revision + 1,
        )

    def advance(self, now: datetime, outcome: Outcome) -> Self:
        if self.next_wake_at is None:
            raise NoNextOccurrence
        return replace(
            self,
            next_wake_at=self.schedule.next_after(max(now, self.next_wake_at)),
            last_wake_at=self.next_wake_at,
            last_result=outcome,
            revision=self.revision + 1,
        )
