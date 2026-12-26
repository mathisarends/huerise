from typing import Protocol

from huerise.features.sunrise.domain.model import Profile, Scene, Sunrise


class Profiles(Protocol):
    async def list_profiles(self) -> list[Profile]: ...


class Bridge(Protocol):
    async def list_scenes(self) -> list[Scene]: ...

    async def start(self, sunrise: Sunrise) -> None: ...
