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
    Scene as HueScene,
)
from hueify.clip import models

from huerise.features.sunrise.domain import (
    AmbiguousScene,
    BridgeNotConfigured,
    BridgeUnavailable,
    Scene,
    Sunrise,
    UnknownScene,
)

_RECALL_INTERVAL_SECONDS = 1


@contextmanager
def _translate_errors() -> Generator[None]:
    try:
        yield
    except AuthenticationError as error:
        raise BridgeNotConfigured from error
    except HueifyError as error:
        raise BridgeUnavailable from error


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
            hue = self.hue
            groups = {item.id: item.name for item in await hue.groups.list()}
            scenes = await hue.scenes.read_all()
        return [_scene_info(item, groups) for item in scenes]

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

    async def _resolve(self, target: str) -> HueScene:
        hue = self.hue
        group, slash, name = target.partition("/")
        if slash:
            area = await hue.groups.by_name(group)
            return await area.scenes.by_name(name)
        try:
            scene_id = UUID(target)
        except ValueError:
            return await hue.scenes.by_name(target)
        return hue.scenes.by_id(scene_id)

    async def _recall(
        self, scene: HueScene, *, brightness: int | None = None, fade: int
    ) -> None:
        delay = self._next_recall - monotonic()
        if delay > 0:
            await sleep(delay)
        try:
            await scene.activate(brightness=brightness, fade=fade)
        finally:
            self._next_recall = monotonic() + _RECALL_INTERVAL_SECONDS


def _scene_info(scene: models.Scene, groups: Mapping[UUID, str | None]) -> Scene:
    return Scene(
        scene.id, scene.name, groups.get(scene.group.rid), scene.group.rtype.value
    )
