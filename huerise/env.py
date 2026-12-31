from pathlib import Path

from fastapi_canon.integrations.settings import Settings
from platformdirs import user_config_path
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import SettingsConfigDict


def _default_config() -> Path:
    return user_config_path("huerise", appauthor=False, roaming=True) / "profiles.yml"


class EnvSettings(Settings):
    model_config = SettingsConfigDict(
        env_prefix="HUERISE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_key: SecretStr
    config: Path = Field(default_factory=_default_config)
    database: Path = Path("huerise.sqlite3")
    poll_seconds: float = Field(default=1.0, ge=0.1, le=1.0)

    @field_validator("api_key")
    @classmethod
    def validate_key(cls, key: SecretStr) -> SecretStr:
        value = key.get_secret_value()
        if not value or not all("!" <= char <= "~" for char in value):
            raise ValueError("HUERISE_API_KEY must contain a non-empty bearer token")
        return key
