from importlib.metadata import version

from dishka import Provider, Scope, provide
from fastapi_canon import Composition, Feature, Service
from fastapi_canon.integrations import JobLogging, Logging, Mcp, RequestLogging

from .clock import Clock
from .env import EnvSettings
from .features.alarms.feature import feature as alarms
from .features.alarms.jobs import jobs as alarm_jobs, run_alarm
from .features.sunrise.feature import feature as sunrise
from .platform.database import create_database
from .presentation import ApiKeyVerifier


class SettingsProvider(Provider):
    clock = provide(Clock, scope=Scope.APP)

    def __init__(self, env: EnvSettings) -> None:
        super().__init__()
        self.env = env

    @provide(scope=Scope.APP)
    def settings(self) -> EnvSettings:
        return self.env


def create_composition(env: EnvSettings) -> Composition:
    platform = Feature(name="platform", providers=[SettingsProvider(env)])
    return Composition(
        features=[platform, sunrise, alarms],
        background=[alarm_jobs],
        prefix="/api/v1",
        service=Service(name="huerise", version=version("huerise")),
        logging=Logging(
            overrides={"huerise": "INFO"},
            requests=RequestLogging(exclude_success=["/health", "/ready"]),
            jobs=JobLogging(exclude_success=[run_alarm], slow_ms=5000),
        ),
        database=create_database(env),
        mcp=Mcp(
            name="Huerise",
            instructions=(
                "Use local wake times and IANA time zones. The sunrise finishes "
                "at the wake time. Use scene IDs for ambiguous names."
            ),
            auth=ApiKeyVerifier(env),
            stateless_http=True,
            mask_error_details=True,
        ),
    )
