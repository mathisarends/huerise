from importlib.metadata import version

from dishka import Provider, Scope, provide
from fastapi_canon import Application, Feature, Service
from fastapi_canon.integrations.logging import JobLogging, Logging, RequestLogging

from .clock import Clock
from .env import EnvSettings
from .features.alarms.feature import feature as alarms
from .features.alarms.presentation.background import background as alarm_jobs, run_alarm
from .features.health.feature import feature as health
from .features.sunrise.feature import feature as sunrise
from .platform.database import create_database
from .presentation import create_mcp

logs = Logging(
    requests=RequestLogging(
        exclude_success=["/health", "/ready"], server_error="ERROR"
    ),
    jobs=JobLogging(exclude_success=[run_alarm], slow_ms=5000),
)


class SettingsProvider(Provider):
    clock = provide(Clock, scope=Scope.APP)

    def __init__(self, env: EnvSettings) -> None:
        super().__init__()
        self.env = env

    @provide(scope=Scope.APP)
    def settings(self) -> EnvSettings:
        return self.env


def create_application(env: EnvSettings) -> Application:
    return Application(
        features=[
            Feature(name="platform", providers=[SettingsProvider(env)]),
            health,
            sunrise,
            alarms,
        ],
        background=[alarm_jobs],
        service=Service(name="huerise", version=version("huerise")),
        integrations=[logs, create_database(env), create_mcp(env)],
    )
