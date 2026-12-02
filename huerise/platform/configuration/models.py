from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    IPvAnyAddress,
    StrictInt,
    StrictStr,
    model_validator,
)


class ConfigurationIssue(BaseModel):
    location: str
    message: str
    type: str


class ConfigurationError(Exception):
    def __init__(self, message: str, issues: list[ConfigurationIssue] | None = None):
        super().__init__(message)
        self.issues = issues or []


class NamedResourceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    name: StrictStr = Field(min_length=1)


class AfterAlarmConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    room: NamedResourceConfig
    scene: NamedResourceConfig
    delay_seconds: StrictInt = Field(ge=0)


class DaylightAlarmConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    room: NamedResourceConfig
    scene: NamedResourceConfig
    duration_seconds: StrictInt = Field(gt=0)
    after_alarm: AfterAlarmConfig | None = None


class HueConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bridge_id: StrictStr | None = Field(default=None, min_length=1)
    bridge_ip: IPvAnyAddress
    app_key: StrictStr | None = Field(default=None, min_length=20)


class HueriseConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    daylight_alarm: DaylightAlarmConfig
    hue: HueConfig | None = None


class FollowUpScene(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scene_id: UUID
    delay_seconds: StrictInt = Field(ge=0)


class AlarmProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scene_id: UUID
    duration_seconds: StrictInt = Field(gt=0)
    after_alarm: FollowUpScene | None = None

    @classmethod
    def from_alarm(cls, alarm: DaylightAlarmConfig) -> AlarmProfile:
        after = alarm.after_alarm
        return cls(
            scene_id=alarm.scene.id,
            duration_seconds=alarm.duration_seconds,
            after_alarm=FollowUpScene(
                scene_id=after.scene.id, delay_seconds=after.delay_seconds
            )
            if after
            else None,
        )


class ProfileDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Literal[1]
    profiles: dict[Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]+$")], AlarmProfile] = (
        Field(min_length=1)
    )

    @model_validator(mode="after")
    def check_default(self) -> ProfileDocument:
        if self.default_name not in self.profiles:
            raise ValueError("Multiple profiles require a profile named 'default'")
        return self

    @property
    def default_name(self) -> str:
        if len(self.profiles) == 1:
            return next(iter(self.profiles))
        return "default"
