from asyncio import Lock, sleep
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from time import monotonic
from uuid import UUID

from hueify import (
    AmbiguousResourceError,
    AuthenticationError,
    Hue,
    HueifyError,
    ResourceNotFoundError,
)
from hueify import Scene as HueScene
from hueify.clip import models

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
    except AuthenticationError as error:
        raise BridgeNotConfigured from error
    except HueifyError as error:
        raise BridgeUnavailable from error


def _scene_info(scene: models.Scene, groups: Mapping[UUID, str | None]) -> Scene:
    return Scene(
        scene.id, scene.name, groups.get(scene.group.rid), scene.group.rtype.value
    )


class HueBridge:
    def __init__(self, hue: Hue | None) -> None:
        self._hue = hue
        self._recalls = Lock()
        self._next_recall = 0.0

    @property
    def hue(self) -> Hue:
        if self._hue is None:
            raise BridgeNotConfigured
        return self._hue

    async def list_scenes(self) -> list[Scene]:
        with _translate_errors():
            groups = {item.id: item.name for item in await self.hue.groups.list()}
            scenes = await self.hue.scenes.read_all()
        return [_scene_info(item, groups) for item in scenes]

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

    async def _recall(
        self, scene: HueScene, *, brightness: int | None = None, fade: int
    ) -> None:
        # Hue throttles group commands, including consecutive starts from different clients.
        delay = self._next_recall - monotonic()
        if delay > 0:
            await sleep(delay)
        try:
            await scene.activate(brightness=brightness, fade=fade)
        finally:
            self._next_recall = monotonic() + 1

    async def start(self, sunrise: Sunrise) -> None:
        with _translate_errors():
            try:
                scene = await self._resolve(sunrise.scene)
                async with self._recalls:
                    await self._recall(scene, brightness=1, fade=0)
                    await self._recall(scene, fade=sunrise.duration_seconds)
            except ResourceNotFoundError as error:
                raise UnknownScene from error
            except AmbiguousResourceError as error:
                raise AmbiguousScene from error
