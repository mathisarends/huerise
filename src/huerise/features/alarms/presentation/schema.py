from datetime import date, datetime, time
from typing import Annotated
from uuid import UUID

from pydantic import Field, StrictBool

from huerise.features.alarms.domain.alarm import Outcome
from huerise.features.alarms.domain.schedule import Weekday
from huerise.features.sunrise.presentation.schema import SunriseRequest
from huerise.presentation.schema import Schema


class CreateAlarm(SunriseRequest):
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
    wake_time: time | None = None
    timezone: str | None = None
    on_date: date | None = None
    weekdays: Annotated[tuple[Weekday, ...], Field(min_length=1)] | None = None
    enabled: StrictBool | None = None


class AlarmResponse(Schema):
    id: UUID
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
    last_wake_at: datetime | None
    last_result: Outcome | None
