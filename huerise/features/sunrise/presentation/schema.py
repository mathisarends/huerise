from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field, StringConstraints

from huerise.features.sunrise.domain import MAX_SECONDS
from huerise.presentation import Schema


class SunriseRequest(Schema):
    profile: Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]+$")] | None = None
    scene: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | None
    ) = Field(
        default=None,
        description="Scene UUID, name or Room/Scene. Omit profile when setting scene.",
    )
    duration_seconds: (
        Annotated[int, Field(ge=1, le=MAX_SECONDS, strict=True)] | None
    ) = None


class ProfileResponse(Schema):
    name: str
    scene: str
    duration_seconds: int
    default: bool


class SceneLightResponse(Schema):
    brightness: float | None = Field(description="Saved brightness in percent, if set.")
    color_x: float | None
    color_y: float | None
    mirek: int | None = Field(
        description="Saved colour temperature in reciprocal megakelvin, if set."
    )


class SceneResponse(Schema):
    id: UUID
    name: str
    group: str | None
    kind: str
    lights: tuple[SceneLightResponse, ...] = Field(
        description="Only lights this scene explicitly turns on."
    )


class StartedResponse(Schema):
    run_id: UUID
    profile: str | None
    scene: str
    duration_seconds: int
    ends_at: datetime
