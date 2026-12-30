from fastapi_canon import Error
from fastapi_canon.error import Conflict, InvalidArgument, NotFound

from huerise.features.alarms.domain import (
    AlarmChanged,
    AlarmNotFound,
    InvalidSchedule,
    NoNextOccurrence,
    NoSkippedOccurrence,
    RunChanged,
    RunInactive,
    RunNotFound,
    StopUnconfirmed,
)

ALARM_MISSING = NotFound(AlarmNotFound)
ALARM_CHANGED = Conflict(
    AlarmChanged,
    detail="The alarm changed. Refresh it before trying again.",
)
NO_NEXT = Conflict(
    NoNextOccurrence,
    detail="This alarm has no upcoming occurrence.",
)
NO_SKIP = Conflict(
    NoSkippedOccurrence,
    detail="There is no future skipped occurrence to restore.",
)
BAD_SCHEDULE = InvalidArgument(
    InvalidSchedule,
    detail="Use local time, an IANA zone and a future date or unique weekdays.",
)
RUN_MISSING = NotFound(RunNotFound)
RUN_CHANGED = Conflict(
    RunChanged,
    detail="The run changed. Refresh active runs.",
)
RUN_INACTIVE = Conflict(
    RunInactive,
    detail="This run is no longer eligible for that action.",
)
STOP_UNCONFIRMED = Error(
    error=StopUnconfirmed,
    status=502,
    code="stop_unconfirmed",
    detail="Run cancelled. Check the lights manually. No snooze was set.",
)
