from huerise.features.sunrise.domain import (
    DEFAULT_SECONDS,
    InvalidSunrise,
    Sunrise,
    UnknownProfile,
)

from .ports import Profiles


class ResolveSunrise:
    def __init__(self, profiles: Profiles) -> None:
        self.profiles = profiles

    async def __call__(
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

        for item in await self.profiles():
            if item.name == profile or (profile is None and item.default):
                seconds = (
                    item.duration_seconds
                    if duration_seconds is None
                    else duration_seconds
                )
                return Sunrise(item.name, item.scene, seconds)
        raise UnknownProfile
