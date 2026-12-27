from fastapi_canon import Error

from huerise.features.sunrise.domain import (
    AmbiguousScene,
    BridgeNotConfigured,
    BridgeUnavailable,
    InvalidProfiles,
    InvalidSunrise,
    SunriseInterrupted,
    UnknownProfile,
    UnknownScene,
)

PROFILES_INVALID = Error(
    error=InvalidProfiles,
    status=503,
    code="config_invalid",
    detail="Check the profiles YAML file.",
)
_PROFILE_MISSING = Error(
    error=UnknownProfile,
    status=404,
    code="profile_not_found",
    detail="Choose a configured profile or specify a scene.",
)
_INVALID_SUNRISE = Error(
    error=InvalidSunrise,
    status=422,
    code="invalid_sunrise",
    detail="Use either a profile or a scene, with a duration of 1 to 6000 seconds.",
)
_NO_BRIDGE = Error(
    error=BridgeNotConfigured,
    status=503,
    code="bridge_not_configured",
    detail="Check HUE_BRIDGE_IP and HUE_APP_KEY on the server.",
)
_BRIDGE_UNAVAILABLE = Error(
    error=BridgeUnavailable,
    status=502,
    code="bridge_unavailable",
    detail="The Hue Bridge did not complete the request.",
)
_SCENE_MISSING = Error(
    error=UnknownScene,
    status=404,
    code="scene_not_found",
    detail="Choose a scene from the bridge.",
)
_SCENE_AMBIGUOUS = Error(
    error=AmbiguousScene,
    status=409,
    code="scene_ambiguous",
    detail="Use a room or zone prefix, or the scene UUID.",
)

_INTERRUPTED = Error(
    error=SunriseInterrupted,
    status=409,
    code="sunrise_interrupted",
    detail="The lights changed before the fade. No second command was sent.",
)

PLAN_ERRORS = (PROFILES_INVALID, _PROFILE_MISSING, _INVALID_SUNRISE)
BRIDGE_ERRORS = (_NO_BRIDGE, _BRIDGE_UNAVAILABLE)
START_ERRORS = (
    *PLAN_ERRORS,
    *BRIDGE_ERRORS,
    _SCENE_MISSING,
    _SCENE_AMBIGUOUS,
    _INTERRUPTED,
)
