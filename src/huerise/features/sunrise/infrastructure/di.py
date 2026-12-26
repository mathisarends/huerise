from collections.abc import AsyncIterator

from dishka import Provider, Scope, provide
from hueify import Hue, MissingCredentialsError
from pydantic import ValidationError

from huerise.env import EnvSettings
from huerise.features.sunrise.application.ports import Bridge, Profiles
from huerise.features.sunrise.application.service import StartSunrise, SunrisePlans
from huerise.features.sunrise.infrastructure.bridge import HueBridge
from huerise.features.sunrise.infrastructure.profiles import YamlProfiles


class SunriseProvider(Provider):
    scope = Scope.APP
    plans = provide(SunrisePlans)
    start = provide(StartSunrise)
    bridge = provide(HueBridge, provides=Bridge)

    @provide
    def profiles(self, env: EnvSettings) -> Profiles:
        return YamlProfiles(env.config)

    @provide
    async def hue(self) -> AsyncIterator[Hue | None]:
        try:
            hue = Hue()
        except MissingCredentialsError, ValidationError:
            yield None
            return
        async with hue:
            yield hue
