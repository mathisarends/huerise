import asyncio
from collections.abc import Generator
from contextlib import contextmanager
from uuid import UUID

from hueify import (
    AmbiguousResourceError,
    AuthenticationError,
    Hue,
    HueifyError,
    ResourceNotFoundError,
)
from hueify import Scene as HueScene

from huerise.features.sunrise.domain.errors import (
    AmbiguousScene,
    BridgeNotConfigured,
    BridgeUnavailable,
    UnknownScene,
)
from huerise.features.sunrise.domain.model import Scene, Sunrise


@contextmanager
def _translate_errors() -> Generator[None]:
    try:
        yield
    except ResourceNotFoundError as error:
        raise UnknownScene from error
    except AmbiguousResourceError as error:
        raise AmbiguousScene from error
    except AuthenticationError as error:
        raise BridgeNotConfigured from error
    except HueifyError as error:
        raise BridgeUnavailable from error


class HueBridge:
    def __init__(self, hue: Hue | None) -> None:
        self._hue = hue
        self._recalls = asyncio.Lock()

    @property
    def hue(self) -> Hue:
        if self._hue is None:
            raise BridgeNotConfigured
        return self._hue

    async def list_scenes(self) -> list[Scene]:
        with _translate_errors():
            groups = {item.id: item.name for item in await self.hue.groups.list()}
            scenes = await self.hue.scenes.read_all()
        return [
            Scene(
                item.id, item.name, groups.get(item.group.rid), item.group.rtype.value
            )
            for item in scenes
        ]

    async def _resolve(self, target: str) -> HueScene:
        group, slash, name = target.partition("/")
        if slash:
            area = await self.hue.groups.by_name(group)
            return await area.scenes.by_name(name)
        try:
            scene_id = UUID(target)
        except ValueError:
            return await self.hue.scenes.by_name(target)
        return self.hue.scenes.by_id(scene_id)

    async def start(self, sunrise: Sunrise) -> None:
        with _translate_errors():
            scene = await self._resolve(sunrise.scene)
            async with self._recalls:
                await scene.activate(brightness=1, fade=0)
                # The bridge throttles group commands to about one per second.
                await asyncio.sleep(1)
                await scene.activate(fade=sunrise.duration_seconds)
