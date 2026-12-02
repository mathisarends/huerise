from abc import ABC, abstractmethod

from huerise.platform.configuration.models import (
    DaylightAlarmConfig,
    HueConfig,
    HueriseConfig,
    ProfileDocument,
)


class ConfigurationSource(ABC):
    @abstractmethod
    def load(self) -> HueriseConfig | ProfileDocument: ...


class ConfigurationStore(ConfigurationSource):
    @abstractmethod
    def parse_profiles(self, contents: str) -> ProfileDocument: ...

    @abstractmethod
    def save_profiles(self, document: ProfileDocument) -> None: ...

    @abstractmethod
    def load_hue(self) -> HueConfig | None: ...

    @abstractmethod
    def save_hue(self, hue: HueConfig) -> None: ...

    @abstractmethod
    def save_daylight_alarm(self, alarm: DaylightAlarmConfig) -> None: ...
