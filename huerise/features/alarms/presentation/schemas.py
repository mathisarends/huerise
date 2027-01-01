from datetime import date, datetime, time
from typing import Annotated

from pydantic import Field, StrictBool, StringConstraints

from huerise.features.alarms.domain import (
    AlarmId,
    Failure,
    Outcome,
    RunId,
    RunStatus,
    Weekday,
)
from huerise.features.sunrise.domain import StopMode
from huerise.features.sunrise.presentation import SunriseRequest
from huerise.presentation import Schema

type AlarmName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=64)]


class CreateAlarm(SunriseRequest):
    name: AlarmName | None = None
    wake_time: time = Field(
        description="Local time when full brightness should be reached, e.g. 07:30."
    )
    timezone: str = Field(description="IANA time zone, e.g. Europe/Berlin.")
    on_date: date | None = Field(
        default=None, description="For a single alarm, the local wake date."
    )
    weekdays: tuple[Weekday, ...] = Field(
        default=(), description="For weekly repeats, one or more distinct weekdays."
    )
    enabled: StrictBool = True


class UpdateAlarm(SunriseRequest):
    name: AlarmName | None = Field(
        default=None, description="Send an empty string to remove the name."
    )
    wake_time: time | None = None
    timezone: str | None = None
    on_date: date | None = None
    weekdays: Annotated[tuple[Weekday, ...], Field(min_length=1)] | None = None
    enabled: StrictBool | None = None


class AlarmResponse(Schema):
    id: AlarmId
    revision: int
    name: str | None
    wake_time: time
    timezone: str
    on_date: date | None
    weekdays: tuple[Weekday, ...]
    profile: str | None
    scene: str
    duration_seconds: int
    enabled: bool
    next_start_at: datetime | None
    next_wake_at: datetime | None
    skipped_wake_at: datetime | None
    last_wake_at: datetime | None
    last_result: Outcome | None


class CancelRun(Schema):
    mode: StopMode = StopMode.OFF


class Snooze(Schema):
    minutes: int = Field(ge=1, le=60, strict=True)


class RunResponse(Schema):
    id: RunId
    alarm_id: AlarmId | None
    alarm_name: str | None
    parent_id: RunId | None
    status: RunStatus
    scene: str
    profile: str | None
    duration_seconds: int
    scheduled_at: datetime
    wake_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    updated_at: datetime
    next_check_at: datetime | None
    attempts: int
    last_error: Failure | None


class StartedResponse(Schema):
    run_id: RunId
    profile: str | None
    scene: str
    duration_seconds: int
    ends_at: datetime


class StatusResponse(Schema):
    ready: bool
    database: bool
    scheduler: bool
    bridge: bool
    last_poll_at: datetime | None
    last_bridge_check_at: datetime | None
    next_start_at: datetime | None
    last_failure_at: datetime | None
