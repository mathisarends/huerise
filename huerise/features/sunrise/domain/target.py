from dataclasses import dataclass, field, replace
from enum import StrEnum
from uuid import UUID


class StopMode(StrEnum):
    OFF = "off"
    HOLD = "hold"
    FINISH = "finish"


@dataclass(frozen=True, slots=True)
class Lamp:
    id: UUID
    brightness: float | None
    peak: float = field(default=0, compare=False)


@dataclass(frozen=True, slots=True)
class Target:
    scene_id: UUID
    lamps: tuple[Lamp, ...]

    def includes(self, light_id: UUID) -> bool:
        return any(lamp.id == light_id for lamp in self.lamps)

    def overlaps(self, other: Target) -> bool:
        return any(other.includes(lamp.id) for lamp in self.lamps)

    def check(self, readings: tuple[Reading, ...]) -> Observation:
        by_id = {reading.id: reading for reading in readings if reading.reachable}
        lamps = []
        changed = False
        reached = True
        dim = True
        for lamp in self.lamps:
            reading = by_id.get(lamp.id)
            if reading is None:
                lamps.append(lamp)
                reached = False
                continue
            level = reading.brightness
            if not reading.is_on or _changed(lamp, level):
                changed = True
            if lamp.brightness is not None and not _matches(lamp.brightness, level):
                reached = False
            if level is not None and level > 3:
                dim = False
            peak = lamp.peak if level is None else max(lamp.peak, level)
            lamps.append(replace(lamp, peak=peak))
        return Observation(
            target=Target(self.scene_id, tuple(lamps)),
            changed=changed,
            reached=reached,
            dim=dim,
            available=bool(by_id),
            partial=len(by_id) < len(self.lamps),
        )


@dataclass(frozen=True, slots=True)
class Reading:
    id: UUID
    is_on: bool
    brightness: float | None
    reachable: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class Observation:
    target: Target
    changed: bool
    reached: bool
    dim: bool
    available: bool
    partial: bool


def _changed(lamp: Lamp, level: float | None) -> bool:
    if level is None:
        return False
    if level < lamp.peak - 2:
        return True
    return lamp.brightness is not None and level > lamp.brightness + 2


def _matches(brightness: float, level: float | None) -> bool:
    return level is not None and abs(brightness - level) <= 2
