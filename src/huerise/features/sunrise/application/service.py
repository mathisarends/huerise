from datetime import UTC, datetime, timedelta

from huerise.features.sunrise.application.ports import Bridge, Profiles
from huerise.features.sunrise.domain.errors import InvalidSunrise, UnknownProfile
from huerise.features.sunrise.domain.model import DEFAULT_SECONDS, Started, Sunrise


class SunrisePlans:
    def __init__(self, profiles: Profiles) -> None:
        self.profiles = profiles

    async def resolve(
        self,
        *,
        profile: str | None = None,
        scene: str | None = None,
        duration_seconds: int | None = None,
    ) -> Sunrise:
        if scene is not None:
            if profile is not None:
                raise InvalidSunrise
            seconds = DEFAULT_SECONDS if duration_seconds is None else duration_seconds
            return Sunrise(None, scene.strip(), seconds)

        for item in await self.profiles.list_profiles():
            if item.name == profile or (profile is None and item.default):
                seconds = (
                    item.duration_seconds
                    if duration_seconds is None
                    else duration_seconds
                )
                return Sunrise(item.name, item.scene, seconds)
        raise UnknownProfile


class StartSunrise:
    def __init__(self, bridge: Bridge) -> None:
        self.bridge = bridge

    async def __call__(self, sunrise: Sunrise) -> Started:
        await self.bridge.start(sunrise)
        ends_at = datetime.now(UTC) + timedelta(seconds=sunrise.duration_seconds)
        return Started(sunrise, ends_at)
