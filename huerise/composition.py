from importlib.metadata import version

from dishka import Provider, Scope, provide
from fastapi_canon import Application, Feature, Service
from fastapi_canon.integrations.logging import JobLogging, Logging, RequestLogging

from .clock import Clock
from .env import DatabaseSettings, EnvSettings, HueSettings
from .features.alarms.feature import feature as alarms
from .features.alarms.presentation.background import background as alarm_jobs, run_alarm
from .features.health.feature import feature as health
from .features.sunrise.feature import feature as sunrise
from .platform.database import create_database
from .presentation import create_mcp

logs = Logging(
    requests=RequestLogging(exclude_success=["/health", "/ready"]),
    jobs=JobLogging(exclude_success=[run_alarm], slow_ms=5000),
)


class SettingsProvider(Provider):
    scope = Scope.APP
    clock = provide(Clock)

    @provide
    def env(self) -> EnvSettings:
        return EnvSettings()

    @provide
    def database(self) -> DatabaseSettings:
        return DatabaseSettings()

    @provide
    def hue(self) -> HueSettings:
        return HueSettings()


def create_application() -> Application:
    database = create_database(DatabaseSettings().database)
    return Application(
        features=[
            Feature(name="platform", providers=[SettingsProvider]),
            health,
            sunrise,
            alarms,
        ],
        background=[alarm_jobs],
        service=Service(name="huerise", version=version("huerise")),
        integrations=[logs, database, create_mcp()],
    )
