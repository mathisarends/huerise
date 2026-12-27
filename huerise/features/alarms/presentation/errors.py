from fastapi_canon import Error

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
from huerise.features.sunrise.presentation import PLAN_ERRORS, START_ERRORS

_ALARM_MISSING = Error(error=AlarmNotFound, status=404, code="alarm_not_found")
_CONFLICT = Error(
    error=AlarmChanged,
    status=409,
    code="alarm_changed",
    detail="The alarm changed. Refresh it before trying again.",
)
_NO_NEXT = Error(
    error=NoNextOccurrence,
    status=409,
    code="no_next_occurrence",
    detail="This alarm has no upcoming occurrence.",
)
_NO_SKIP = Error(
    error=NoSkippedOccurrence,
    status=409,
    code="no_skipped_occurrence",
    detail="There is no future skipped occurrence to restore.",
)
_BAD_SCHEDULE = Error(
    error=InvalidSchedule,
    status=422,
    code="invalid_schedule",
    detail="Use local time, an IANA zone and a future date or unique weekdays.",
)

CREATE_ERRORS = (*PLAN_ERRORS, _BAD_SCHEDULE)
DELETE_ERRORS = (_ALARM_MISSING, _CONFLICT)
UPDATE_ERRORS = (*CREATE_ERRORS, *DELETE_ERRORS)
SKIP_ERRORS = (*DELETE_ERRORS, _NO_NEXT)
UNDO_ERRORS = (*DELETE_ERRORS, _NO_SKIP)


_MISSING_RUN = Error(error=RunNotFound, status=404, code="run_not_found")
_CHANGED_RUN = Error(
    error=RunChanged,
    status=409,
    code="run_changed",
    detail="The run changed. Refresh active runs.",
)
_INACTIVE_RUN = Error(
    error=RunInactive,
    status=409,
    code="run_inactive",
    detail="This run is no longer eligible for that action.",
)
_STOP_UNCONFIRMED = Error(
    error=StopUnconfirmed,
    status=502,
    code="stop_unconfirmed",
    detail="Run cancelled. Check the lights manually. No snooze was set.",
)
START_RUN_ERRORS = (*START_ERRORS, _CHANGED_RUN)
CONTROL_ERRORS = (_MISSING_RUN, _CHANGED_RUN, _INACTIVE_RUN, _STOP_UNCONFIRMED)
