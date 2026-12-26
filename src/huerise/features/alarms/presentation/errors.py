from fastapi_canon import Error

from huerise.features.alarms.domain.errors import (
    AlarmChanged,
    AlarmNotFound,
    InvalidSchedule,
    NoNextOccurrence,
)
from huerise.features.sunrise.presentation.errors import PLAN_ERRORS

ALARM_MISSING = Error(error=AlarmNotFound, status=404, code="alarm_not_found")
CONFLICT = Error(
    error=AlarmChanged,
    status=409,
    code="alarm_changed",
    detail="The alarm changed. Refresh it before trying again.",
)
NO_NEXT = Error(
    error=NoNextOccurrence,
    status=409,
    code="no_next_occurrence",
    detail="This alarm has no upcoming occurrence.",
)
BAD_SCHEDULE = Error(
    error=InvalidSchedule,
    status=422,
    code="invalid_schedule",
    detail="Choose a local wake time, IANA time zone and either a future date or unique weekdays.",
)

CREATE_ERRORS = (*PLAN_ERRORS, BAD_SCHEDULE)
UPDATE_ERRORS = (*CREATE_ERRORS, ALARM_MISSING, CONFLICT)
SKIP_ERRORS = (ALARM_MISSING, NO_NEXT, CONFLICT)
