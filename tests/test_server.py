import sys
from unittest.mock import Mock, call

import pytest

from huerise import server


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
    canon = Mock(side_effect=[0, 3])
    monkeypatch.setattr(server, "canon", canon)

    assert server.main(["serve", "--port", "8123", *options]) == 3

    assert database.parent.is_dir()
    assert canon.call_args_list == [
        call(["db", "--app", "huerise.main:app", "upgrade", "head"]),
        call(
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
        ),
    ]


def test_failed_migration_prevents_startup(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("HUERISE_DATABASE", str(tmp_path))
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    monkeypatch.setattr(server, "_APP", "huerise.app:create_app")
    canon = Mock(wraps=server.canon)
    monkeypatch.setattr(server, "canon", canon)

    assert server.main(["serve"]) == 2
    canon.assert_called_once_with(
        ["db", "--app", "huerise.app:create_app", "upgrade", "head"]
    )
    assert "Database command failed" in capsys.readouterr().err


def test_negative_shutdown_timeout_is_rejected_before_migration(monkeypatch) -> None:
    canon = Mock()
    monkeypatch.setattr(server, "canon", canon)
    with pytest.raises(SystemExit) as error:
        server.main(["serve", "--timeout-graceful-shutdown", "-1"])
    assert error.value.code == 2
    canon.assert_not_called()


def test_bad_key_is_not_printed(monkeypatch, capsys) -> None:
    monkeypatch.setenv("HUERISE_API_KEY", "invalid secret")
    monkeypatch.setattr(sys, "argv", ["huerise", "serve"])
    with pytest.raises(SystemExit) as error:
        server.main()
    assert error.value.code == 2
    message = capsys.readouterr().err
    assert "HUERISE_API_KEY" in message
    assert "invalid secret" not in message
