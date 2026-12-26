from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field, StringConstraints

from huerise.features.sunrise.domain.model import MAX_SECONDS
from huerise.presentation.schema import Schema

ProfileName = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]+$")]
SceneTarget = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Duration = Annotated[int, Field(ge=1, le=MAX_SECONDS, strict=True)]


class SunriseRequest(Schema):
    profile: ProfileName | None = None
    scene: SceneTarget | None = Field(
        default=None,
        description="Scene UUID, name or Room/Scene. Omit profile when setting scene.",
    )
    duration_seconds: Duration | None = None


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
    profile: str | None
    scene: str
    duration_seconds: int
    ends_at: datetime
