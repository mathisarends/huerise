from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from huerise.features.daylight_alarm.application.service import RunState


class StartRequest(BaseModel):
    duration_seconds: int | None = Field(default=None, ge=1)
    profile: str | None = Field(default=None, min_length=1)
    request_id: UUID | None = None


class AlarmStatusResponse(BaseModel):
    status: Literal["started"] = "started"
    duration_seconds: int
    run_id: UUID


class RunResponse(BaseModel):
    run_id: UUID
    duration_seconds: int
    state: RunState


class ProfileInput(BaseModel):
    contents: str


class ProfileRevision(BaseModel):
    revision: str


class NamedResourceResponse(BaseModel):
    id: UUID
    name: str


class AfterAlarmConfigurationResponse(BaseModel):
    room: NamedResourceResponse
    scene: NamedResourceResponse
    delay_seconds: int


class DaylightAlarmConfigurationResponse(BaseModel):
    room: NamedResourceResponse
    scene: NamedResourceResponse
    duration_seconds: int
    after_alarm: AfterAlarmConfigurationResponse | None = None


class AfterAlarmConfigurationRequest(BaseModel):
    room_id: UUID
    scene_id: UUID
    delay_seconds: int = Field(ge=0)


class DaylightAlarmConfigurationRequest(BaseModel):
    room_id: UUID
    scene_id: UUID
    duration_seconds: int = Field(ge=1)
    after_alarm: AfterAlarmConfigurationRequest | None = None
