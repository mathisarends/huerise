import json
import sys
from uuid import UUID

import httpx2
import pytest

from huerise import cli
from huerise.client import HueriseClient

ID = str(UUID(int=20))
ALARM = {
    "id": ID,
    "wakeTime": "07:30:00",
    "timezone": "Europe/Berlin",
    "onDate": None,
    "weekdays": ["mon", "fri"],
    "durationSeconds": 1800,
    "enabled": True,
    "profile": "morning",
    "scene": "Bedroom/Dawn",
    "nextStartAt": "2026-12-28T06:00:00Z",
    "nextWakeAt": "2026-12-28T06:30:00Z",
    "lastResult": None,
    "lastWakeAt": None,
}


@pytest.fixture
def run_cli(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HUERISE_API_KEY", "local-test-key")
    monkeypatch.setenv("HUERISE_URL", "http://example.test/")

    def invoke(args: str, response: httpx2.Response | None = None):
        requests = []

        def send(request: httpx2.Request) -> httpx2.Response:
            assert request.headers["authorization"] == "Bearer local-test-key"
            assert request.url.host == "example.test"
            assert response is not None
            requests.append(request)
            return response

        def client(url, **kwargs):
            return HueriseClient(
                url,
                http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(send)),
                **kwargs,
            )

        monkeypatch.setattr(cli, "HueriseClient", client)
        monkeypatch.setattr(sys, "argv", ["huerise", *args.split()])
        status = cli.main()
        return status, capsys.readouterr(), requests

    return invoke


def test_start_keeps_script_output(run_cli) -> None:
    result = {
        "scene": "Bedroom/Dawn",
        "profile": "morning",
        "durationSeconds": 90,
        "endsAt": "2026-12-28T06:30:00Z",
    }
    status, io, requests = run_cli(
        "start morning --duration 90s --json", httpx2.Response(200, json=result)
    )
    assert status == 0
    assert json.loads(io.out) == {
        "scene": "Bedroom/Dawn",
        "profile": "morning",
        "duration_seconds": 90,
        "ends_at": result["endsAt"],
    }
    assert requests[0].url.path == "/api/v1/sunrises"
    assert json.loads(requests[0].content)["durationSeconds"] == 90


@pytest.mark.parametrize(
    ("args", "method", "path", "status_code", "result"),
    [
        (
            "--json profiles",
            "GET",
            "/profiles",
            200,
            [
                {
                    "name": "morning",
                    "default": True,
                    "scene": "Dawn",
                    "durationSeconds": 1800,
                }
            ],
        ),
        (
            "scenes",
            "GET",
            "/scenes",
            200,
            [{"name": "Dawn", "group": "Bedroom", "kind": "room", "id": ID}],
        ),
        ("alarms", "GET", "/alarms", 200, [ALARM]),
        (
            "create-alarm --time 07:30 --timezone Europe/Berlin --weekdays mon fri --profile morning",
            "POST",
            "/alarms",
            201,
            ALARM,
        ),
        (
            f"update-alarm {ID} --no-enabled",
            "PATCH",
            f"/alarms/{ID}",
            200,
            {**ALARM, "enabled": False},
        ),
        (f"skip-next {ID}", "POST", f"/alarms/{ID}/skip-next", 200, ALARM),
        (f"delete-alarm {ID}", "DELETE", f"/alarms/{ID}", 204, None),
    ],
)
def test_cli_routes(run_cli, args, method, path, status_code, result) -> None:
    status, io, requests = run_cli(args, httpx2.Response(status_code, json=result))
    assert status == 0, io.err
    assert io.out
    assert requests[0].method == method
    assert requests[0].url.path == f"/api/v1{path}"
    if method == "PATCH":
        assert json.loads(requests[0].content) == {"enabled": False}
    if method == "POST" and path == "/alarms":
        assert json.loads(requests[0].content)["weekdays"] == ["mon", "fri"]
    if args.startswith("--json"):
        assert json.loads(io.out)[0]["duration_seconds"] == 1800


@pytest.mark.parametrize(
    "args",
    [
        "start --duration 101m",
        "start morning --scene Dawn",
        "create-alarm",
        f"update-alarm {ID}",
    ],
)
def test_invalid_cli_usage_before_request(run_cli, args) -> None:
    status, io, requests = run_cli(f"{args} --json")
    assert status == 2
    assert json.loads(io.err)["code"] == "usage"
    assert not requests


def test_cli_problem_details(run_cli) -> None:
    status, io, _ = run_cli(
        "start missing --json",
        httpx2.Response(
            404,
            headers={"content-type": "application/problem+json"},
            json={
                "status": 404,
                "type": "urn:fastapi-canon:problem/profile_not_found",
                "title": "Unknown profile",
                "code": "profile_not_found",
            },
        ),
    )
    assert status == 3
    assert json.loads(io.err) == {
        "error": "Unknown profile",
        "code": "profile_not_found",
    }
