from .auth import AuthContext as AuthContext
from .auth import ClientAuth as ClientAuth
from .client import HueriseClient as HueriseClient
from .http_errors import AlarmChangedError as AlarmChangedError
from .http_errors import AlarmNotFoundError as AlarmNotFoundError
from .http_errors import AuthenticationRequiredError as AuthenticationRequiredError
from .http_errors import BridgeNotConfiguredError as BridgeNotConfiguredError
from .http_errors import BridgeUnavailableError as BridgeUnavailableError
from .http_errors import ConfigInvalidError as ConfigInvalidError
from .http_errors import InternalServerError as InternalServerError
from .http_errors import InvalidScheduleError as InvalidScheduleError
from .http_errors import InvalidSunriseError as InvalidSunriseError
from .http_errors import NoNextOccurrenceError as NoNextOccurrenceError
from .http_errors import ProfileNotFoundError as ProfileNotFoundError
from .http_errors import RequestValidationError as RequestValidationError
from .http_errors import SceneAmbiguousError as SceneAmbiguousError
from .http_errors import SceneNotFoundError as SceneNotFoundError
from .models import AlarmChangedProblem as AlarmChangedProblem
from .models import AlarmNotFoundProblem as AlarmNotFoundProblem
from .models import AlarmResponse as AlarmResponse
from .models import AuthenticationRequiredProblem as AuthenticationRequiredProblem
from .models import BridgeNotConfiguredProblem as BridgeNotConfiguredProblem
from .models import BridgeUnavailableProblem as BridgeUnavailableProblem
from .models import ConfigInvalidProblem as ConfigInvalidProblem
from .models import CreateAlarm as CreateAlarm
from .models import Health as Health
from .models import HueriseListAlarmsResponse as HueriseListAlarmsResponse
from .models import HueriseListProfilesResponse as HueriseListProfilesResponse
from .models import HueriseListScenesResponse as HueriseListScenesResponse
from .models import InternalServerProblem as InternalServerProblem
from .models import InvalidScheduleProblem as InvalidScheduleProblem
from .models import InvalidSunriseProblem as InvalidSunriseProblem
from .models import NoNextOccurrenceProblem as NoNextOccurrenceProblem
from .models import Outcome as Outcome
from .models import ProfileNotFoundProblem as ProfileNotFoundProblem
from .models import ProfileResponse as ProfileResponse
from .models import RequestValidationProblem as RequestValidationProblem
from .models import (
    RequestValidationProblemIssuesItem as RequestValidationProblemIssuesItem,
)
from .models import SceneAmbiguousProblem as SceneAmbiguousProblem
from .models import SceneNotFoundProblem as SceneNotFoundProblem
from .models import SceneResponse as SceneResponse
from .models import StartedResponse as StartedResponse
from .models import SunriseRequest as SunriseRequest
from .models import UpdateAlarm as UpdateAlarm
from .models import Weekday as Weekday
from .problem import ApiError as ApiError
from .problem import HttpError as HttpError
from .problem import Problem as Problem
from .problem import ProblemError as ProblemError
from .problem import ProtocolError as ProtocolError
from .problem import TransportError as TransportError
from .problem import ValidationIssue as ValidationIssue

HueriseCreateAlarmErrors = (
    AuthenticationRequiredError,
    ConfigInvalidError,
    InvalidScheduleError,
    InvalidSunriseError,
    ProfileNotFoundError,
)
HueriseDeleteAlarmErrors = (AlarmNotFoundError, AuthenticationRequiredError)
HueriseListAlarmsErrors = (AuthenticationRequiredError,)
HueriseListProfilesErrors = (AuthenticationRequiredError, ConfigInvalidError)
HueriseListScenesErrors = (
    AuthenticationRequiredError,
    BridgeNotConfiguredError,
    BridgeUnavailableError,
)
HueriseSkipNextErrors = (
    AlarmChangedError,
    AlarmNotFoundError,
    AuthenticationRequiredError,
    NoNextOccurrenceError,
)
HueriseStartErrors = (
    AuthenticationRequiredError,
    BridgeNotConfiguredError,
    BridgeUnavailableError,
    ConfigInvalidError,
    InvalidSunriseError,
    ProfileNotFoundError,
    SceneAmbiguousError,
    SceneNotFoundError,
)
HueriseUpdateAlarmErrors = (
    AlarmChangedError,
    AlarmNotFoundError,
    AuthenticationRequiredError,
    ConfigInvalidError,
    InvalidScheduleError,
    InvalidSunriseError,
    ProfileNotFoundError,
)
SystemHealthCheckErrors = ()

__all__ = [
    "AlarmChangedError",
    "AlarmChangedProblem",
    "AlarmNotFoundError",
    "AlarmNotFoundProblem",
    "AlarmResponse",
    "ApiError",
    "AuthContext",
    "AuthenticationRequiredError",
    "AuthenticationRequiredProblem",
    "BridgeNotConfiguredError",
    "BridgeNotConfiguredProblem",
    "BridgeUnavailableError",
    "BridgeUnavailableProblem",
    "ClientAuth",
    "ConfigInvalidError",
    "ConfigInvalidProblem",
    "CreateAlarm",
    "Health",
    "HttpError",
    "HueriseClient",
    "HueriseCreateAlarmErrors",
    "HueriseDeleteAlarmErrors",
    "HueriseListAlarmsErrors",
    "HueriseListAlarmsResponse",
    "HueriseListProfilesErrors",
    "HueriseListProfilesResponse",
    "HueriseListScenesErrors",
    "HueriseListScenesResponse",
    "HueriseSkipNextErrors",
    "HueriseStartErrors",
    "HueriseUpdateAlarmErrors",
    "InternalServerError",
    "InternalServerProblem",
    "InvalidScheduleError",
    "InvalidScheduleProblem",
    "InvalidSunriseError",
    "InvalidSunriseProblem",
    "NoNextOccurrenceError",
    "NoNextOccurrenceProblem",
    "Outcome",
    "Problem",
    "ProblemError",
    "ProfileNotFoundError",
    "ProfileNotFoundProblem",
    "ProfileResponse",
    "ProtocolError",
    "RequestValidationError",
    "RequestValidationProblem",
    "RequestValidationProblemIssuesItem",
    "SceneAmbiguousError",
    "SceneAmbiguousProblem",
    "SceneNotFoundError",
    "SceneNotFoundProblem",
    "SceneResponse",
    "StartedResponse",
    "SunriseRequest",
    "SystemHealthCheckErrors",
    "TransportError",
    "UpdateAlarm",
    "ValidationIssue",
    "Weekday",
]
