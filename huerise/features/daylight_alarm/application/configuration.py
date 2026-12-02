from dataclasses import dataclass
from hashlib import sha256
from uuid import UUID

from huerise.features.lighting.application import SceneService
from huerise.features.lighting.domain import (
    HueUnavailableError,
    Room,
    Scene,
    room_for_scene,
)
from huerise.platform.configuration import (
    AfterAlarmConfig,
    ConfigurationStore,
    DaylightAlarmConfig,
    NamedResourceConfig,
)
from huerise.platform.configuration.models import (
    AlarmProfile,
    ConfigurationError,
    ConfigurationIssue,
    HueriseConfig,
    ProfileDocument,
)


class SceneDoesNotBelongToRoomError(Exception):
    def __init__(self, scene_id: UUID, room_id: UUID) -> None:
        super().__init__(f"Hue scene {scene_id} does not belong to room {room_id}")
        self.scene_id = scene_id
        self.room_id = room_id


class DaylightAlarmConfiguration:
    def __init__(
        self,
        configuration: ConfigurationStore,
        scenes: SceneService,
    ) -> None:
        self._configuration = configuration
        self._scenes = scenes

    async def get(self) -> DaylightAlarmConfig:
        document = self._configuration.load()
        if isinstance(document, HueriseConfig):
            return document.daylight_alarm
        profile = select_profile(document, None)
        assert isinstance(profile, AlarmProfile)
        return resolve_profile(profile, await self._scenes.list_rooms()).config

    async def check_profiles(self, contents: str, *, apply: bool) -> str:
        document = self._configuration.parse_profiles(contents)
        rooms = await self._scenes.list_rooms()
        for profile in document.profiles.values():
            resolve_profile(profile, rooms)
        if apply:
            self._configuration.save_profiles(document)
        return sha256(document.model_dump_json().encode()).hexdigest()

    async def save(
        self,
        *,
        room_id: UUID,
        scene_id: UUID,
        duration_seconds: int,
        after_alarm_room_id: UUID | None = None,
        after_alarm_scene_id: UUID | None = None,
        after_alarm_delay_seconds: int | None = None,
    ) -> DaylightAlarmConfig:
        rooms = await self._scenes.list_rooms()
        room, scene = _selected_scene(rooms, room_id, scene_id)
        after_alarm = None
        if after_alarm_scene_id is not None:
            assert after_alarm_room_id is not None
            assert after_alarm_delay_seconds is not None
            after_alarm_room, after_alarm_scene = _selected_scene(
                rooms, after_alarm_room_id, after_alarm_scene_id
            )
            after_alarm = AfterAlarmConfig(
                room=NamedResourceConfig(
                    id=after_alarm_room.id, name=after_alarm_room.name
                ),
                scene=NamedResourceConfig(
                    id=after_alarm_scene.id, name=after_alarm_scene.name
                ),
                delay_seconds=after_alarm_delay_seconds,
            )
        alarm = DaylightAlarmConfig(
            room=NamedResourceConfig(id=room.id, name=room.name),
            scene=NamedResourceConfig(id=scene.id, name=scene.name),
            duration_seconds=duration_seconds,
            after_alarm=after_alarm,
        )
        self._configuration.save_daylight_alarm(alarm)
        return alarm


def _selected_scene(
    rooms: list[Room], room_id: UUID | None, scene_id: UUID
) -> tuple[Room, Scene]:
    room = room_for_scene(rooms, scene_id)
    if room_id is not None and room.id != room_id:
        raise SceneDoesNotBelongToRoomError(scene_id, room_id)
    scene = next(scene for scene in room.scenes if scene.id == scene_id)
    return room, scene


def select_profile(
    document: HueriseConfig | ProfileDocument, name: str | None
) -> DaylightAlarmConfig | AlarmProfile:
    if isinstance(document, HueriseConfig):
        if name in (None, "default"):
            return document.daylight_alarm
    else:
        name = name or document.default_name
        if name in document.profiles:
            return document.profiles[name]
    raise ConfigurationError(
        "Unknown profile",
        [
            ConfigurationIssue(
                location="profile",
                message=f"Unknown profile: {name}",
                type="unknown_profile",
            )
        ],
    )


@dataclass(frozen=True)
class ResolvedAlarm:
    config: DaylightAlarmConfig
    brightness: float
    after_brightness: float | None


def resolve_profile(
    profile: AlarmProfile | DaylightAlarmConfig, rooms: list[Room]
) -> ResolvedAlarm:
    legacy = profile if isinstance(profile, DaylightAlarmConfig) else None
    if isinstance(profile, DaylightAlarmConfig):
        profile = AlarmProfile.from_alarm(profile)

    def resources(
        scene_id: UUID, expected_room: UUID | None, label: str
    ) -> tuple[NamedResourceConfig, NamedResourceConfig, float]:
        room, scene = _selected_scene(rooms, expected_room, scene_id)
        if scene.brightness is None:
            raise HueUnavailableError(f"The configured {label} has no brightness")
        return (
            NamedResourceConfig(id=room.id, name=room.name),
            NamedResourceConfig(id=scene.id, name=scene.name),
            scene.brightness,
        )

    room, scene, brightness = resources(
        profile.scene_id, legacy.room.id if legacy else None, "Hue scene"
    )
    after_alarm = None
    after_brightness = None
    if after := profile.after_alarm:
        after_room, after_scene, after_brightness = resources(
            after.scene_id,
            legacy.after_alarm.room.id if legacy and legacy.after_alarm else None,
            "after-alarm Hue scene",
        )
        after_alarm = AfterAlarmConfig(
            room=after_room, scene=after_scene, delay_seconds=after.delay_seconds
        )
    config = DaylightAlarmConfig(
        room=room,
        scene=scene,
        duration_seconds=profile.duration_seconds,
        after_alarm=after_alarm,
    )
    return ResolvedAlarm(config, brightness, after_brightness)
