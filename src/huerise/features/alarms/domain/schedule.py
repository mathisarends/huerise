from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from huerise.features.alarms.domain.errors import InvalidSchedule


class Weekday(StrEnum):
    MON = "mon"
    TUE = "tue"
    WED = "wed"
    THU = "thu"
    FRI = "fri"
    SAT = "sat"
    SUN = "sun"


_DAYS = tuple(Weekday)


@dataclass(frozen=True, slots=True)
class Schedule:
    wake_time: time
    timezone: str
    on_date: date | None = None
    weekdays: tuple[Weekday, ...] = ()

    def __post_init__(self) -> None:
        if self.wake_time.tzinfo is not None or self.wake_time.microsecond:
            raise InvalidSchedule
        if (self.on_date is None) != bool(self.weekdays):
            raise InvalidSchedule
        if len(set(self.weekdays)) != len(self.weekdays):
            raise InvalidSchedule
        object.__setattr__(
            self, "weekdays", tuple(sorted(self.weekdays, key=_DAYS.index))
        )
        if self.on_date and self.on_date.year in (1, 9999):
            raise InvalidSchedule
        try:
            ZoneInfo(self.timezone)
        except (OSError, ValueError, ZoneInfoNotFoundError) as error:
            raise InvalidSchedule from error

    def next_after(self, instant: datetime) -> datetime | None:
        zone = ZoneInfo(self.timezone)
        today = instant.astimezone(zone).date()
        if self.on_date is not None:
            days = [self.on_date]
        else:
            days = [today + timedelta(days=i) for i in range(8)]
        for day in days:
            if self.weekdays and _DAYS[day.weekday()] not in self.weekdays:
                continue
            # fold=0 chooses the first repeated time and moves a missing time forward by the DST gap.
            local = datetime.combine(day, self.wake_time, zone).replace(fold=0)
            wake = local.astimezone(UTC)
            if wake > instant:
                return wake
        return None
