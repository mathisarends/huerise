from dataclasses import dataclass
from uuid import UUID

from .errors import InvalidSunrise

MAX_SECONDS = 6000
DEFAULT_SECONDS = 1800


@dataclass(frozen=True, slots=True)
class Profile:
    name: str
    scene: str
    duration_seconds: int
    default: bool


@dataclass(frozen=True, slots=True)
class SceneLight:
    brightness: float | None
    color_x: float | None = None
    color_y: float | None = None
    mirek: int | None = None


@dataclass(frozen=True, slots=True)
class Scene:
    id: UUID
    name: str
    group: str | None
    kind: str
    lights: tuple[SceneLight, ...] = ()


@dataclass(frozen=True, slots=True)
class Sunrise:
    profile: str | None
    scene: str
    duration_seconds: int

    def __post_init__(self) -> None:
        if not self.scene.strip() or not 1 <= self.duration_seconds <= MAX_SECONDS:
            raise InvalidSunrise
