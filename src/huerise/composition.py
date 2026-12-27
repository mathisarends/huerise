from importlib.metadata import version

from dishka import Provider, Scope, provide
from fastapi_canon import Composition, Feature, Service
from fastapi_canon.integrations import Logging, Mcp

from huerise.env import EnvSettings
from huerise.features.alarms.feature import feature as alarms
from huerise.features.sunrise.feature import feature as sunrise
from huerise.platform.auth import ApiKeyVerifier
from huerise.platform.database import create_database


class SettingsProvider(Provider):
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
        prefix="/api/v1",
        service=Service(name="huerise", version=version("huerise")),
        logging=Logging(),
        database=create_database(env),
        mcp=Mcp(
            name="Huerise",
            instructions="Use local wake times and IANA time zones. The sunrise finishes at the wake time. Use scene IDs for names that occur in more than one room.",
            auth=ApiKeyVerifier(env),
            stateless_http=True,
            mask_error_details=True,
        ),
    )
