from collections.abc import AsyncIterator

from dishka import Provider, Scope, provide
from hueify import Hue, MissingCredentialsError
from pydantic import ValidationError

from huerise.env import EnvSettings, HueSettings
from huerise.features.sunrise.application import (
    Bridge,
    Profiles,
    ResolveSunrise,
)

from .bridge import HueBridge
from .profiles import YamlProfiles


class SunriseProvider(Provider):
    scope = Scope.APP
    plans = provide(ResolveSunrise)
    bridge = provide(HueBridge, provides=Bridge)

    @provide
    def profiles(self, env: EnvSettings) -> Profiles:
        return YamlProfiles(env.config)

    @provide
    async def hue(self, settings: HueSettings) -> AsyncIterator[Hue | None]:
        key = settings.app_key.get_secret_value() if settings.app_key else None
        try:
            hue = Hue(settings.bridge_ip, key, timeout=3.0)
        except MissingCredentialsError, ValidationError:
            yield None
            return
        async with hue:
            yield hue
