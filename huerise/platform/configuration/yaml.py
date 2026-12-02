import os
import tempfile
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ValidationError

from huerise.platform.configuration.models import (
    AlarmProfile,
    ConfigurationError,
    ConfigurationIssue,
    DaylightAlarmConfig,
    HueConfig,
    HueriseConfig,
    ProfileDocument,
)
from huerise.platform.configuration.ports import ConfigurationStore


class YamlConfiguration(ConfigurationStore):
    def __init__(self, path: Path) -> None:
        self.path = path

    @property
    def credentials_path(self) -> Path:
        return self.path.with_name(self.path.name + ".hue")

    def load(self) -> HueriseConfig | ProfileDocument:
        raw = self._read(self.path)
        if "profiles" in raw or "version" in raw:
            return self._validate(ProfileDocument, raw)
        return self._validate(HueriseConfig, raw)

    def parse_profiles(self, contents: str) -> ProfileDocument:
        return self._validate(ProfileDocument, self._parse(contents))

    def load_hue(self) -> HueConfig | None:
        if self.credentials_path.exists():
            return self._validate(HueConfig, self._read(self.credentials_path))
        raw = self._read(self.path, required=False)
        if "hue" not in raw:
            return None
        return self._validate(HueConfig, raw["hue"], prefix="hue")

    def save_hue(self, hue: HueConfig) -> None:
        self._write(
            self.credentials_path, hue.model_dump(mode="json", exclude_none=True)
        )

    def save_profiles(self, document: ProfileDocument) -> None:
        if not self.credentials_path.exists():
            hue = self.load_hue()
            if hue is not None:
                self.save_hue(hue)
        self._write(self.path, document.model_dump(mode="json", exclude_none=True))

    def save_daylight_alarm(self, alarm: DaylightAlarmConfig) -> None:
        raw = self._read(self.path, required=False)
        if "version" in raw or "profiles" in raw:
            document = self._validate(ProfileDocument, raw)
            document.profiles[document.default_name] = AlarmProfile.from_alarm(alarm)
            self.save_profiles(document)
            return
        raw["daylight_alarm"] = alarm.model_dump(mode="json")
        self._write(self.path, raw)

    def _read(self, path: Path, *, required: bool = True) -> dict[str, Any]:
        try:
            contents = path.read_text(encoding="utf-8")
        except FileNotFoundError as error:
            if not required:
                return {}
            raise ConfigurationError(f"Configuration file not found: {path}") from error
        return self._parse(contents, required=required)

    @staticmethod
    def _parse(contents: str, *, required: bool = True) -> dict[str, Any]:
        try:
            raw = yaml.safe_load(contents)
        except yaml.MarkedYAMLError as error:
            mark = error.problem_mark
            location = (
                f"line {mark.line + 1}, column {mark.column + 1}"
                if mark
                else "document"
            )
            issue = ConfigurationIssue(
                location=location, message="Invalid YAML syntax", type="yaml_syntax"
            )
            raise ConfigurationError("Invalid YAML", [issue]) from error
        except yaml.YAMLError as error:
            raise ConfigurationError("Invalid YAML") from error

        if raw is None and not required:
            return {}
        if not isinstance(raw, dict):
            raise ConfigurationError("Configuration root must be a mapping")
        return raw

    @staticmethod
    def _validate[T: BaseModel](
        model: type[T], raw: Any, *, prefix: str | None = None
    ) -> T:
        try:
            return model.model_validate(raw)
        except ValidationError as error:
            issues = [
                ConfigurationIssue(
                    location=".".join(
                        str(part)
                        for part in ((prefix,) if prefix else ()) + item["loc"]
                    ),
                    message=item["msg"],
                    type=item["type"],
                )
                for item in error.errors()
            ]
            raise ConfigurationError("Configuration is invalid", issues) from error

    @staticmethod
    def _write(path: Path, raw: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                dir=path.parent,
                prefix=f".{path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                yaml.safe_dump(raw, temporary, sort_keys=False)
            os.replace(temporary_path, path)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()
