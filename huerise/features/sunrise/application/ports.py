from collections.abc import AsyncIterator
from typing import Protocol
from uuid import UUID

from huerise.features.sunrise.domain import (
    Profile,
    Reading,
    Scene,
    StopMode,
    Sunrise,
    Target,
)


class Profiles(Protocol):
    async def __call__(self) -> list[Profile]: ...


class Bridge(Protocol):
    async def list_scenes(self) -> list[Scene]: ...

    async def start(self, sunrise: Sunrise) -> Target: ...

    async def resolve(self, scene: str) -> Target: ...

    async def observe(self, target: Target) -> tuple[Reading, ...]: ...

    async def dim(self, target: Target) -> None: ...

    async def fade(self, target: Target, duration_seconds: int) -> None: ...

    async def stop(self, target: Target, mode: StopMode) -> None: ...

    def changes(self) -> AsyncIterator[UUID]: ...
