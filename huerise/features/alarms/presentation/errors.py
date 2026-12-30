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
from huerise.features.sunrise.domain import (
    AmbiguousScene,
    InvalidSunrise,
    SunriseInterrupted,
    UnknownProfile,
    UnknownScene,
)
from huerise.features.sunrise.presentation.errors import (
    BRIDGE_UNAVAILABLE as BRIDGE_UNAVAILABLE,
    NO_BRIDGE as NO_BRIDGE,
    PROFILES_INVALID as PROFILES_INVALID,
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
PROFILE_MISSING = NotFound(
    UnknownProfile,
    code="profile_not_found",
    detail="Choose a configured profile or specify a scene.",
)
INVALID_SUNRISE = InvalidArgument(
    InvalidSunrise,
    detail="Use either a profile or a scene, with a duration of 1 to 6000 seconds.",
)
SCENE_MISSING = NotFound(
    UnknownScene,
    code="scene_not_found",
    detail="Choose a scene from the bridge.",
)
SCENE_AMBIGUOUS = Conflict(
    AmbiguousScene,
    code="scene_ambiguous",
    detail="Use a room or zone prefix, or the scene UUID.",
)
INTERRUPTED = Conflict(
    SunriseInterrupted,
    detail="The lights changed before the fade. No second command was sent.",
)
