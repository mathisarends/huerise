import sys
from unittest.mock import Mock, call

import pytest

from huerise import server


def test_serve_migrates_before_starting_the_server(tmp_path, monkeypatch) -> None:
    database = tmp_path / "data" / "alarms.sqlite3"
    monkeypatch.setenv("HUERISE_DATABASE", str(database))
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    process = Mock(spec=["migrate", "canon"])
    process.canon.return_value = 3
    monkeypatch.setattr(server, "run_migrations", process.migrate)
    monkeypatch.setattr(server, "canon", process.canon)

    assert server.main(["serve", "--port", "8123"]) == 3

    assert database.parent.is_dir()
    assert process.mock_calls == [
        call.migrate("huerise.main:app", "upgrade", "head"),
        call.canon(
            [
                "serve",
                "--app",
                "huerise.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8123",
            ]
        ),
    ]


def test_bad_key_is_not_printed(monkeypatch, capsys) -> None:
    monkeypatch.setenv("HUERISE_API_KEY", "invalid secret")
    monkeypatch.setattr(sys, "argv", ["huerise", "serve"])
    with pytest.raises(SystemExit) as error:
        server.main()
    assert error.value.code == 2
    message = capsys.readouterr().err
    assert "HUERISE_API_KEY" in message
    assert "invalid secret" not in message
