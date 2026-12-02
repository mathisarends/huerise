from fastapi_canon import Error

from huerise.features.daylight_alarm.application import (
    AlarmAlreadyRunningError,
    SceneDoesNotBelongToRoomError,
)
from huerise.features.daylight_alarm.application.service import (
    RequestConflictError,
    RunNotFoundError,
)
from huerise.features.lighting.domain import LightingOverrideError
from huerise.features.lighting.presentation.errors import (
    HUE_UNAVAILABLE,
    SCENE_NOT_FOUND,
)
from huerise.platform.api.errors import CONFIGURATION_INVALID

RUN_NOT_FOUND = Error(RunNotFoundError, status=404, code="run_not_found", detail=str)
REQUEST_CONFLICT = Error(
    RequestConflictError, status=409, code="request_id_conflict", detail=str
)

ALARM_ALREADY_RUNNING = Error(
    AlarmAlreadyRunningError,
    status=409,
    code="alarm_already_running",
    title="Alarm already running",
    detail=str,
    description="A daylight alarm is already running.",
)
SCENE_ROOM_MISMATCH = Error(
    SceneDoesNotBelongToRoomError,
    status=422,
    code="scene_room_mismatch",
    title="Scene does not belong to room",
    detail=str,
    description="The selected scene does not belong to the selected room.",
)

LIGHTING_OVERRIDDEN = Error(
    LightingOverrideError,
    status=409,
    code="lighting_overridden",
    title="Lights controlled elsewhere",
    detail="Another control changed the alarm lights.",
)


start_alarm_errors = [
    REQUEST_CONFLICT,
    SCENE_ROOM_MISMATCH,
    ALARM_ALREADY_RUNNING,
    LIGHTING_OVERRIDDEN,
    SCENE_NOT_FOUND,
    CONFIGURATION_INVALID,
    HUE_UNAVAILABLE,
]
configuration_errors = [
    SCENE_ROOM_MISMATCH,
    SCENE_NOT_FOUND,
    CONFIGURATION_INVALID,
    HUE_UNAVAILABLE,
]
