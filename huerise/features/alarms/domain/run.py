from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum
from typing import NewType, Self
from uuid import UUID, uuid4

from huerise.features.sunrise.domain import Sunrise, Target

from .alarm import Alarm, AlarmId
from .errors import NoNextOccurrence

RunId = NewType("RunId", UUID)


class RunStatus(StrEnum):
    PENDING = "pending"
    STARTING = "starting"
    DIMMED = "dimmed"
    FADING = "fading"
    RUNNING = "running"
    COMPLETED = "completed"
    MISSED = "missed"
    FAILED = "failed"
    INTERRUPTED = "interrupted"
    CANCELLED = "cancelled"
    SNOOZED = "snoozed"
    SKIPPED = "skipped"
    RESTORED = "restored"


class Failure(StrEnum):
    BRIDGE_UNAVAILABLE = "bridge_unavailable"
    BRIDGE_NOT_CONFIGURED = "bridge_not_configured"
    SCENE_NOT_FOUND = "scene_not_found"
    AMBIGUOUS_SCENE = "ambiguous_scene"
    UNREACHABLE = "light_unreachable"
    UNCONFIRMED = "unconfirmed"
    OVERRIDDEN = "light_changed"
    SUPERSEDED = "superseded"
    STOP_UNCONFIRMED = "stop_unconfirmed"


@dataclass(frozen=True, slots=True, kw_only=True)
class AlarmRun:
    id: RunId
    alarm_id: AlarmId | None
    scheduled_at: datetime
    wake_at: datetime
    sunrise: Sunrise
    status: RunStatus
    updated_at: datetime
    next_check_at: datetime | None
    parent_id: RunId | None = None
    alarm_name: str | None = None
    target: Target | None = None
    attempts: int = 0
    started_at: datetime | None = None
    finished_at: datetime | None = None
    last_error: Failure | None = None
    revision: int = 0

    @classmethod
    def scheduled(cls, alarm: Alarm, now: datetime) -> Self:
        wake = alarm.next_wake_at
        start = alarm.next_start_at
        if wake is None or start is None:
            raise NoNextOccurrence
        return cls(
            id=RunId(uuid4()),
            alarm_id=alarm.id,
            alarm_name=alarm.name,
            sunrise=alarm.sunrise,
            scheduled_at=start,
            wake_at=wake,
            updated_at=now,
            status=RunStatus.PENDING,
            next_check_at=start,
        )

    def finish(
        self, status: RunStatus, now: datetime, error: Failure | None = None
    ) -> Self:
        return replace(
            self,
            status=status,
            updated_at=now,
            finished_at=now,
            last_error=error,
            next_check_at=None,
        )

    def snooze(self, now: datetime, minutes: int) -> Self:
        wake = now + timedelta(minutes=minutes)
        duration = min(self.sunrise.duration_seconds, 30)
        start = wake - timedelta(seconds=duration)
        return type(self)(
            id=RunId(uuid4()),
            alarm_id=self.alarm_id,
            alarm_name=self.alarm_name,
            parent_id=self.id,
            sunrise=replace(
                self.sunrise,
                duration_seconds=duration,
                scene=str(self.target.scene_id) if self.target else self.sunrise.scene,
            ),
            scheduled_at=start,
            wake_at=wake,
            updated_at=now,
            status=RunStatus.PENDING,
            next_check_at=start,
        )
