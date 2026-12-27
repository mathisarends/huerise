from dataclasses import dataclass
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


@dataclass(frozen=True, slots=True)
class Target:
    scene_id: UUID
    lamps: tuple[Lamp, ...]


@dataclass(frozen=True, slots=True)
class Reading:
    id: UUID
    is_on: bool
    brightness: float | None
    reachable: bool
