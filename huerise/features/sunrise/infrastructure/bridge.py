from asyncio import Lock, sleep
from collections.abc import AsyncGenerator, Generator, Mapping
from contextlib import contextmanager
from time import monotonic
from uuid import UUID

import httpx2
from hueify import (
    AmbiguousResourceError,
    AuthenticationError,
    Hue,
    HueifyError,
    ResourceNotFoundError,
    Scene as HueScene,
)
from hueify.clip import models
from pydantic import ValidationError

from huerise.features.sunrise.domain import (
    AmbiguousScene,
    BridgeNotConfigured,
    BridgeUnavailable,
    Reading,
    Scene,
    SceneLight,
    StopMode,
    Sunrise,
    SunriseInterrupted,
    Target,
    UnknownScene,
)

from .lights import changes, on_actions, readings, scene_target, stop_lamps

_RECALL_INTERVAL_SECONDS = 1


@contextmanager
def _translate_errors() -> Generator[None]:
    try:
        yield
    except AuthenticationError as error:
        raise BridgeNotConfigured from error
    except (HueifyError, ValidationError) as error:
        unsent = isinstance(
            error.__cause__,
            (httpx2.ConnectError, httpx2.ConnectTimeout, httpx2.PoolTimeout),
        )
        raise BridgeUnavailable(unsent=unsent) from error


@contextmanager
def _scene_errors() -> Generator[None]:
    with _translate_errors():
        try:
            yield
        except ResourceNotFoundError as error:
            raise UnknownScene from error
        except AmbiguousResourceError as error:
            raise AmbiguousScene from error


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

    async def start(self, sunrise: Sunrise) -> Target:
        with _scene_errors():
            scene = await self._resolve(sunrise.scene)
            async with self._recalls:
                await self._wait_for_slot()
                resource = await scene.read()
                target = scene_target(resource)
                await self._recall(scene, brightness=1, fade=0)
                await self._wait_for_slot()
                current = await readings(self.hue, target)
                observation = target.check(current)
                if not observation.available:
                    raise BridgeUnavailable
                if observation.changed or not observation.dim:
                    raise SunriseInterrupted
                await self._recall(scene, fade=sunrise.duration_seconds)
                return target

    async def resolve(self, scene: str) -> Target:
        with _scene_errors():
            handle = await self._resolve(scene)
            resource = await handle.read()
            return scene_target(resource)

    async def observe(self, target: Target) -> tuple[Reading, ...]:
        with _translate_errors():
            return await readings(self.hue, target)

    async def dim(self, target: Target) -> None:
        with _scene_errors():
            scenes = self.hue.scenes
            async with self._recalls:
                await self._wait_for_slot()
                await self._recall(scenes.by_id(target.scene_id), brightness=1, fade=0)

    async def stop(self, target: Target, mode: StopMode) -> None:
        if mode == StopMode.FINISH:
            await self.fade(target, 0)
            return
        with _translate_errors():
            async with self._recalls:
                await stop_lamps(self.hue, target, mode)

    async def fade(self, target: Target, duration_seconds: int) -> None:
        with _scene_errors():
            scenes = self.hue.scenes
            async with self._recalls:
                await self._wait_for_slot()
                scene = scenes.by_id(target.scene_id)
                current = await scene.read()
                if scene_target(current) != target:
                    raise UnknownScene
                await self._recall(scene, fade=duration_seconds)

    async def changes(self) -> AsyncGenerator[UUID]:
        if self._hue is None:
            return
        with _translate_errors():
            async for light_id in changes(self._hue):
                yield light_id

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

    async def _wait_for_slot(self) -> None:
        delay = self._next_recall - monotonic()
        if delay > 0:
            await sleep(delay)

    async def _recall(
        self, scene: HueScene, *, brightness: int | None = None, fade: int
    ) -> None:
        try:
            await scene.activate(brightness=brightness, fade=fade)
        finally:
            self._next_recall = monotonic() + _RECALL_INTERVAL_SECONDS


def _scene_info(scene: models.Scene, groups: Mapping[UUID, str | None]) -> Scene:
    lights = []
    for item in on_actions(scene):
        action = item.action
        xy = action.xy
        lights.append(
            SceneLight(
                brightness=action.brightness,
                color_x=xy.x if xy else None,
                color_y=xy.y if xy else None,
                mirek=action.mirek,
            )
        )
    return Scene(
        scene.id,
        scene.name,
        groups.get(scene.group.rid),
        scene.group.rtype.value,
        tuple(lights),
    )
