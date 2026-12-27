from collections.abc import AsyncIterator, Iterator
from uuid import UUID

from hueify import AuthenticationError, Hue, HueifyError
from hueify.clip import models
from hueify.handles import results
from pydantic import ValidationError

from huerise.features.sunrise.domain import (
    BridgeUnavailable,
    Lamp,
    Reading,
    StopMode,
    Target,
    UnknownScene,
)

_UNREACHABLE = {"disconnected", "connectivity_issue"}


def on_actions(scene: models.Scene) -> Iterator[models.SceneActionTarget]:
    for item in scene.actions:
        if item.target.rtype == models.ResourceType.LIGHT and item.action.is_on:
            yield item


def scene_target(scene: models.Scene) -> Target:
    lamps = [
        Lamp(item.target.rid, item.action.brightness) for item in on_actions(scene)
    ]
    if not lamps:
        raise UnknownScene
    return Target(scene.id, tuple(sorted(lamps, key=lambda lamp: lamp.id)))


async def stop_lamps(hue: Hue, target: Target, mode: StopMode) -> None:
    current = await readings(hue, target) if mode == StopMode.HOLD else ()
    levels = {state.id: state for state in current if state.reachable}
    failed = False
    for lamp in target.lamps:
        light = hue.lights.by_id(lamp.id)
        try:
            if mode == StopMode.OFF:
                await light.off(fade=0)
            elif (state := levels.get(lamp.id)) is None:
                failed = True
            elif state.is_on and state.brightness is not None:
                await light.set(brightness=state.brightness, fade=0)
        except AuthenticationError:
            raise
        except HueifyError, ValidationError:
            failed = True
    if failed:
        raise BridgeUnavailable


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
