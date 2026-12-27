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


class SceneResponse(Schema):
    id: UUID
    name: str
    group: str | None
    kind: str


class StartedResponse(Schema):
    run_id: UUID
    profile: str | None
    scene: str
    duration_seconds: int
    ends_at: datetime
