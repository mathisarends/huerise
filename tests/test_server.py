import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi_canon.cli import main as canon

from huerise import server
from huerise.env import EnvSettings
from huerise.platform.database import upgrade_database


@pytest.mark.parametrize(
    "options",
    [[], ["--reload", "--timeout-graceful-shutdown", "0"]],
    ids=["defaults", "reload-with-immediate-shutdown"],
)
def test_serve_migrates_before_starting_the_server(
    tmp_path, monkeypatch, options
) -> None:
    database = tmp_path / "data" / "alarms.sqlite3"
    monkeypatch.setenv("HUERISE_DATABASE", str(database))
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    canon = Mock(return_value=3)
    monkeypatch.setattr(server, "canon", canon)

    assert server.main(["serve", "--port", "8123", *options]) == 3

    with closing(sqlite3.connect(database)) as connection:
        versions = connection.execute("SELECT version_num FROM alembic_version")
        assert versions.fetchall() == [("0003",)]
    canon.assert_called_once_with(
        [
            "serve",
            "--app",
            "huerise.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8123",
            *options,
        ]
    )


def test_unreadable_database_prevents_startup(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("HUERISE_DATABASE", str(tmp_path))
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    canon = Mock()
    monkeypatch.setattr(server, "canon", canon)

    assert server.main(["serve"]) == 2
    canon.assert_not_called()
    assert "Database upgrade failed" in capsys.readouterr().err


def test_database_from_a_newer_version_prevents_startup(
    tmp_path, monkeypatch, capsys
) -> None:
    database = tmp_path / "alarms.sqlite3"
    upgrade_database(database)
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("UPDATE alembic_version SET version_num = '9999'")
    monkeypatch.setenv("HUERISE_DATABASE", str(database))
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    canon = Mock()
    monkeypatch.setattr(server, "canon", canon)

    assert server.main(["serve"]) == 2
    canon.assert_not_called()
    assert "9999" in capsys.readouterr().err


def test_negative_shutdown_timeout_is_rejected_before_migration(monkeypatch) -> None:
    canon = Mock()
    monkeypatch.setattr(server, "canon", canon)
    with pytest.raises(SystemExit) as error:
        server.main(["serve", "--timeout-graceful-shutdown", "-1"])
    assert error.value.code == 2
    canon.assert_not_called()


def test_alarm_poll_interval(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    monkeypatch.delenv("HUERISE_POLL_SECONDS", raising=False)
    assert EnvSettings().poll_seconds == 1
    monkeypatch.setenv("HUERISE_POLL_SECONDS", "0.25")
    assert EnvSettings().poll_seconds == 0.25


@pytest.mark.parametrize("seconds", ["0", "0.01", "2"])
def test_invalid_poll_interval_prevents_startup(monkeypatch, seconds) -> None:
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    monkeypatch.setenv("HUERISE_POLL_SECONDS", seconds)
    migrate = Mock()
    monkeypatch.setattr(server, "upgrade_database", migrate)
    with pytest.raises(SystemExit) as error:
        server.main(["serve"])
    assert error.value.code == 2
    migrate.assert_not_called()


def test_bad_key_is_not_printed(monkeypatch, capsys) -> None:
    monkeypatch.setenv("HUERISE_API_KEY", "invalid secret")
    monkeypatch.setattr(sys, "argv", ["huerise", "serve"])
    with pytest.raises(SystemExit) as error:
        server.main()
    assert error.value.code == 2
    message = capsys.readouterr().err
    assert "HUERISE_API_KEY" in message
    assert "invalid secret" not in message


def test_example_environment_matches_the_settings(monkeypatch, capsys) -> None:
    monkeypatch.delenv("HUERISE_API_KEY", raising=False)
    target = "huerise.composition:create_application"
    assert canon(["settings", "export", target]) == 0
    example = Path(__file__).parents[1] / ".env.example"
    assert capsys.readouterr().out == example.read_text(encoding="utf-8")
