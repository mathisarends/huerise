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

    api_key: SecretStr = Field(
        description="Bearer token for HTTP and MCP. Printable ASCII without spaces."
    )
    config: Path = Field(
        default_factory=_default_config,
        description=(
            "YAML profiles, e.g. config/profiles.yml. Defaults to "
            "huerise/profiles.yml in the user's configuration directory."
        ),
    )
    poll_seconds: float = Field(
        default=1.0,
        ge=0.1,
        le=1.0,
        description="Seconds between checks when no alarm is due, from 0.1 to 1.",
    )

    @field_validator("api_key")
    @classmethod
    def validate_key(cls, key: SecretStr) -> SecretStr:
        value = key.get_secret_value()
        if not value or not all("!" <= char <= "~" for char in value):
            raise ValueError("HUERISE_API_KEY must contain a non-empty bearer token")
        return key


class DatabaseSettings(Settings):
    model_config = SettingsConfigDict(
        env_prefix="HUERISE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database: Path = Field(
        default=Path("huerise.sqlite3"),
        description=(
            "SQLite file, e.g. data/huerise.sqlite3. Defaults to huerise.sqlite3 "
            "in the working directory."
        ),
    )


class HueSettings(Settings):
    model_config = SettingsConfigDict(
        env_prefix="HUE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bridge_ip: str | None = Field(
        default=None,
        description="IPv4 address of the Hue Bridge. 'huerise setup' prints it.",
    )
    app_key: SecretStr | None = Field(
        default=None,
        description="Application key of the Hue Bridge. 'huerise setup' prints it.",
    )
