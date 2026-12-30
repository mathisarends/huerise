from fastapi_canon import Error
from fastapi_canon.error import Unavailable

from huerise.features.sunrise.domain import (
    BridgeNotConfigured,
    BridgeUnavailable,
    InvalidProfiles,
)

PROFILES_INVALID = Unavailable(
    InvalidProfiles,
    code="config_invalid",
    detail="Check the profiles YAML file.",
)
NO_BRIDGE = Unavailable(
    BridgeNotConfigured,
    detail="Check HUE_BRIDGE_IP and HUE_APP_KEY on the server.",
)
BRIDGE_UNAVAILABLE = Error(
    error=BridgeUnavailable,
    status=502,
    code="bridge_unavailable",
    detail="The Hue Bridge did not complete the request.",
)
