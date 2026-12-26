import asyncio
import re
from decimal import Decimal
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from huerise.features.sunrise.domain.errors import InvalidProfiles
from huerise.features.sunrise.domain.model import MAX_SECONDS, Profile

_PART = re.compile(r"(\d+(?:\.\d+)?|\.\d+)(ms|h|m|s)")
_SECONDS = {"h": 3600, "m": 60, "s": 1, "ms": Decimal("0.001")}


def parse_duration(value: str) -> int:
    total = Decimal(0)
    position = 0
    while position < len(value):
        part = _PART.match(value, position)
        if part is None:
            raise ValueError("Expected a duration such as 90s, 30m or 1h15m")
        total += Decimal(part[1]) * _SECONDS[part[2]]
        position = part.end()
    if not 1 <= total <= MAX_SECONDS or total != int(total):
        raise ValueError("Use whole seconds between 1s and 100m")
    return int(total)


class _ProfileLoader(yaml.BaseLoader):
    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep)
        if len(mapping) != len(node.value):
            raise InvalidProfiles
        return mapping


class _Entry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scene: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    duration: str


class _Document(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profiles: dict[Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]+$")], _Entry] = Field(
        min_length=1
    )


class YamlProfiles:
    def __init__(self, path: Path) -> None:
        self.path = path

    async def list_profiles(self) -> list[Profile]:
        return await asyncio.to_thread(self._load)

    def _load(self) -> list[Profile]:
        try:
            text = self.path.read_text(encoding="utf-8")
            entries = _Document.model_validate(
                yaml.load(text, Loader=_ProfileLoader)
            ).profiles
            return [
                Profile(
                    name=name,
                    scene=entry.scene,
                    duration_seconds=parse_duration(entry.duration),
                    default=len(entries) == 1 or name == "default",
                )
                for name, entry in sorted(entries.items())
            ]
        except FileNotFoundError:
            return []
        except (OSError, yaml.YAMLError, ValueError) as error:
            raise InvalidProfiles from error
