from collections.abc import AsyncIterator
from uuid import UUID

from hueify import Hue
from hueify.clip import models
from hueify.handles import results

from huerise.features.sunrise.domain import (
    Lamp,
    Reading,
    StopMode,
    Target,
    UnknownScene,
)

_UNREACHABLE = {"disconnected", "connectivity_issue"}


def scene_target(scene: models.Scene) -> Target:
    lamps = []
    for item in scene.actions:
        if item.target.rtype == models.ResourceType.LIGHT and item.action.is_on:
            lamps.append(Lamp(item.target.rid, item.action.brightness))
    if not lamps:
        raise UnknownScene
    return Target(scene.id, tuple(sorted(lamps, key=lambda lamp: lamp.id)))


async def stop_lamps(hue: Hue, target: Target, mode: StopMode) -> None:
    if mode == StopMode.OFF:
        for lamp in target.lamps:
            await hue.lights.by_id(lamp.id).off(fade=0)
        return
    for light in await readings(hue, target):
        if light.is_on and light.brightness is not None:
            await hue.lights.by_id(light.id).set(brightness=light.brightness, fade=0)


async def readings(hue: Hue, target: Target) -> tuple[Reading, ...]:
    lights = await results(hue.clip.lights.list())
    links = await results(hue.clip.zigbee_connectivity.list())
    missing = {
        link.owner.rid for link in links if link.owner and link.status in _UNREACHABLE
    }
    members = {lamp.id for lamp in target.lamps}
    return tuple(
        Reading(light.id, light.on.on, light.brightness, light.owner.rid not in missing)
        for light in lights
        if light.id in members
    )


async def changes(hue: Hue) -> AsyncIterator[UUID]:
    levels: dict[UUID, float] = {}
    async with hue.lights.watch() as events:
        async for event in events:
            previous = levels.get(event.id)
            current = event.brightness
            if current is not None:
                levels[event.id] = current
            if event.is_on is False or event.operation == "delete":
                levels.pop(event.id, None)
                yield event.id
            elif (
                previous is not None and current is not None and current < previous - 2
            ):
                yield event.id
