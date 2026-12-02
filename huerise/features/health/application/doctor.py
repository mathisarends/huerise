from contextlib import suppress
from dataclasses import dataclass
from typing import Literal

from huerise.features.daylight_alarm.application.configuration import (
    SceneDoesNotBelongToRoomError,
    resolve_profile,
)
from huerise.features.lighting.domain.models import (
    HueClientFactory,
    HueCredentialsSource,
    HueUnavailableError,
    SceneNotFoundError,
)
from huerise.platform.configuration import (
    ConfigurationError,
    ConfigurationSource,
    HueriseConfig,
)


@dataclass(frozen=True, slots=True)
class DoctorCheck:
    name: str
    status: Literal["ok"] = "ok"


@dataclass(frozen=True, slots=True)
class DoctorReport:
    status: Literal["ok"]
    checks: tuple[DoctorCheck, ...]


class Doctor:
    def __init__(
        self,
        configuration: ConfigurationSource,
        credentials: HueCredentialsSource,
        clients: HueClientFactory,
    ) -> None:
        self._configuration = configuration
        self._credentials = credentials
        self._clients = clients

    async def check(self) -> DoctorReport:
        config = self._configuration.load()
        credentials = self._credentials.get()
        try:
            client = self._clients.create(credentials)
        except Exception as error:
            raise HueUnavailableError(
                "Could not initialize Hue Bridge connection"
            ) from error
        try:
            rooms = await client.list_rooms()
            profiles = (
                (config.daylight_alarm,)
                if isinstance(config, HueriseConfig)
                else config.profiles.values()
            )
            for profile in profiles:
                resolve_profile(profile, rooms)
        except SceneDoesNotBelongToRoomError as error:
            raise ConfigurationError(str(error)) from error
        except SceneNotFoundError, HueUnavailableError:
            raise
        except Exception as error:
            raise HueUnavailableError(
                "Could not connect to or authenticate with Hue Bridge"
            ) from error
        finally:
            with suppress(Exception):
                await client.close()

        return DoctorReport(
            status="ok",
            checks=(
                DoctorCheck("configuration"),
                DoctorCheck("hue_credentials"),
                DoctorCheck("hue_bridge"),
                DoctorCheck("scene"),
            ),
        )
