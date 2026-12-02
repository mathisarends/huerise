from collections.abc import Generator, Iterator
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from uuid import UUID

import pytest
from dishka import Provider, Scope, provide
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi_canon import Feature
from pydantic import SecretStr

from huerise import __version__
from huerise.app import create_app
from huerise.features.lighting.domain import (
    HueBridge,
    HueClientFactory,
    OnboardingGateway,
    Room,
    Scene,
)
from huerise.platform.configuration.yaml import YamlConfiguration
from huerise.platform.settings import AppSettings, HueEnvironment
from tests.huerise.features.lighting.fakes import (
    FakeHueClient,
    FakeHueClientFactory,
    FakeOnboardingGateway,
)

API_KEY = "test-api-key"
AUTH = {"X-API-Key": API_KEY}
SCENE_ID = UUID(int=1)
ROOM_ID = UUID(int=2)
OTHER_ROOM_ID = UUID(int=3)
OTHER_SCENE_ID = UUID(int=4)


class AppTestProvider(Provider):
    scope = Scope.APP

    def __init__(self, path: Path, client: FakeHueClient) -> None:
        super().__init__()
        self._path = path
        self._client = client

    @provide(override=True)
    def settings(self) -> AppSettings:
        return AppSettings(
            api_key=SecretStr(API_KEY), config_path=self._path, _env_file=None
        )

    @provide(override=True)
    def environment(self) -> HueEnvironment:
        return HueEnvironment(_env_file=None)

    @provide(override=True)
    def configuration(self) -> YamlConfiguration:
        return YamlConfiguration(self._path)

    @provide(override=True)
    def clients(self) -> HueClientFactory:
        return FakeHueClientFactory(self._client)

    @provide(override=True)
    def onboarding_gateway(self) -> OnboardingGateway:
        return FakeOnboardingGateway((HueBridge("bridge-1", "192.0.2.10"),))


@pytest.fixture
def hue_client() -> FakeHueClient:
    return FakeHueClient([Room(ROOM_ID, "Bedroom", (Scene(SCENE_ID, "Sunrise", 80),))])


@contextmanager
def _client(tmp_path: Path, hue_client: FakeHueClient) -> Generator[TestClient]:
    path = tmp_path / "huerise.yml"
    path.write_text(
        f"""\
hue:
  bridge_id: bridge-1
  bridge_ip: 192.0.2.10
  app_key: a-valid-hue-app-key-123
daylight_alarm:
  room:
    id: {ROOM_ID}
    name: Bedroom
  scene:
    id: {SCENE_ID}
    name: Sunrise
  duration_seconds: 1800
""",
        encoding="utf-8",
    )
    overrides = Feature(
        name="test_overrides",
        providers=[AppTestProvider(path, hue_client)],
    )
    with TestClient(create_app(overrides)) as test_client:
        yield test_client


@pytest.fixture
def client(tmp_path: Path, hue_client: FakeHueClient) -> Iterator[TestClient]:
    with _client(tmp_path, hue_client) as test_client:
        yield test_client


@pytest.fixture
def two_room_client(tmp_path: Path) -> Iterator[TestClient]:
    hue_client = FakeHueClient(
        [
            Room(ROOM_ID, "Bedroom", (Scene(SCENE_ID, "Sunrise", 80),)),
            Room(OTHER_ROOM_ID, "Kitchen", (Scene(OTHER_SCENE_ID, "Bright", 100),)),
        ]
    )
    with _client(tmp_path, hue_client) as test_client:
        yield test_client


def test_shutdown_stops_the_alarm_and_closes_the_hue_client(
    tmp_path: Path, hue_client: FakeHueClient
) -> None:
    with _client(tmp_path, hue_client) as client:
        response = client.post("/daylight-alarm/start", headers=AUTH)
        assert response.status_code == 202
        assert not hue_client.closed

    assert hue_client.closed


def test_unused_alarm_does_not_connect_to_hue_on_shutdown(
    tmp_path: Path, hue_client: FakeHueClient
) -> None:
    with _client(tmp_path, hue_client):
        pass

    assert not hue_client.closed
    assert hue_client.commands == []


def test_operation_ids_are_explicit_and_stable(client: TestClient) -> None:
    assert isinstance(client.app, FastAPI)
    operations = {
        operation["operationId"]
        for path in client.app.openapi()["paths"].values()
        for operation in path.values()
    }

    assert operations == {
        "getAlarmRun",
        "applyProfiles",
        "validateProfiles",
        "doctor",
        "getHealth",
        "getReadiness",
        "getHueBridge",
        "getDaylightAlarmConfiguration",
        "listHueBridges",
        "listRooms",
        "registerHueBridge",
        "selectHueBridge",
        "setDaylightAlarmConfiguration",
        "startDaylightAlarm",
        "stopDaylightAlarm",
    }


def test_api_uses_package_version(client: TestClient) -> None:
    assert isinstance(client.app, FastAPI)
    assert client.app.version == __version__ == version("huerise")


def test_errors_are_documented_on_their_routes(client: TestClient) -> None:
    assert isinstance(client.app, FastAPI)
    responses = client.app.openapi()["paths"]["/daylight-alarm/start"]["post"][
        "responses"
    ]

    assert responses["404"]["description"] == ("The selected Hue scene does not exist.")
    conflict = responses["409"]["content"]["application/problem+json"]["schema"]
    base = "urn:huerise:problem"
    schemas = "#/components/schemas"
    assert conflict["discriminator"]["mapping"] == {
        f"{base}/request_id_conflict": f"{schemas}/RequestIdConflictProblem",
        f"{base}/alarm_already_running": f"{schemas}/AlarmAlreadyRunningProblem",
        f"{base}/lighting_overridden": "#/components/schemas/LightingOverriddenProblem",
    }
    schema = responses["422"]["content"]["application/problem+json"]["schema"]
    assert set(schema["discriminator"]["mapping"].values()) == {
        f"{schemas}/ConfigurationInvalidProblem",
        f"{schemas}/SceneRoomMismatchProblem",
        f"{schemas}/RequestValidationProblem",
    }
    assert responses["503"]["description"] == (
        "The Hue Bridge is not configured, reachable, or authenticated."
    )


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}])
@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/doctor"),
        ("GET", "/hue/rooms"),
        ("GET", "/hue/bridges"),
        ("GET", "/hue/bridge"),
        ("PUT", "/hue/bridge"),
        ("POST", "/hue/bridge/register"),
        ("GET", "/daylight-alarm/configuration"),
        ("PUT", "/daylight-alarm/configuration"),
        ("POST", "/daylight-alarm/start"),
        ("GET", f"/daylight-alarm/runs/{ROOM_ID}"),
        ("POST", "/daylight-alarm/configuration/validate"),
        ("PUT", "/daylight-alarm/profiles"),
        ("POST", "/daylight-alarm/stop"),
    ],
)
def test_protected_routes_require_api_key(
    client: TestClient, headers: dict[str, str], method: str, path: str
) -> None:
    response = client.request(method, path, headers=headers)

    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
    assert response.headers["www-authenticate"] == 'ApiKey realm="huerise"'
    assert response.json()["code"] == "authentication_required"


def test_liveness_is_public_and_independent_of_configuration_and_hue(
    client: TestClient, tmp_path: Path, hue_client: FakeHueClient
) -> None:
    (tmp_path / "huerise.yml").write_text("invalid: [", encoding="utf-8")
    hue_client.list_rooms_error = OSError("offline")

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert not hue_client.closed
    assert hue_client.commands == []


def test_readiness_is_public_and_checks_dependencies_without_changing_lights(
    client: TestClient, hue_client: FakeHueClient
) -> None:
    response = client.get("/readiness")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert hue_client.closed
    assert hue_client.commands == []


@pytest.mark.parametrize(
    "failure",
    [
        "configuration_missing",
        "configuration_invalid",
        "credentials_missing",
        "bridge_unavailable",
        "scene_missing",
    ],
)
def test_readiness_reports_unavailable_dependencies_as_503(
    client: TestClient, tmp_path: Path, hue_client: FakeHueClient, failure: str
) -> None:
    path = tmp_path / "huerise.yml"
    match failure:
        case "configuration_missing":
            path.unlink()
        case "configuration_invalid":
            path.write_text("invalid: [", encoding="utf-8")
        case "credentials_missing":
            contents = path.read_text(encoding="utf-8")
            path.write_text(
                contents[contents.index("daylight_alarm:") :], encoding="utf-8"
            )
        case "bridge_unavailable":
            hue_client.list_rooms_error = OSError("private upstream response")
        case "scene_missing":
            hue_client.rooms = []

    response = client.get("/readiness")

    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "urn:huerise:problem/not_ready",
        "title": "Service not ready",
        "status": 503,
        "code": "not_ready",
        "detail": "The application is not ready to run daylight alarms.",
    }
    assert hue_client.commands == []
    assert client.get("/health").status_code == 200


def test_probes_have_public_openapi_security(client: TestClient) -> None:
    assert isinstance(client.app, FastAPI)
    paths = client.app.openapi()["paths"]

    assert "security" not in paths["/health"]["get"]
    assert "security" not in paths["/readiness"]["get"]
    assert paths["/doctor"]["get"]["security"] == [{"APIKeyHeader": []}]
    retry_header = paths["/readiness"]["get"]["responses"]["503"]["headers"][
        "Retry-After"
    ]
    assert retry_header["schema"] == {"type": "integer", "minimum": 0}


def test_exposes_doctor_rooms_and_configuration(client: TestClient) -> None:
    doctor = client.get("/doctor", headers=AUTH)
    rooms = client.get("/hue/rooms", headers=AUTH)
    configuration = client.get("/daylight-alarm/configuration", headers=AUTH)

    assert doctor.status_code == 200
    assert [check["name"] for check in doctor.json()["checks"]] == [
        "configuration",
        "hue_credentials",
        "hue_bridge",
        "scene",
    ]
    assert rooms.json() == [
        {
            "id": str(ROOM_ID),
            "name": "Bedroom",
            "scenes": [
                {"id": str(SCENE_ID), "name": "Sunrise", "brightness": 80.0},
            ],
        }
    ]
    assert configuration.json() == {
        "room": {"id": str(ROOM_ID), "name": "Bedroom"},
        "scene": {"id": str(SCENE_ID), "name": "Sunrise"},
        "duration_seconds": 1800,
        "after_alarm": None,
    }


def test_saves_configuration_from_the_selected_scene(client: TestClient) -> None:
    response = client.put(
        "/daylight-alarm/configuration",
        headers=AUTH,
        json={
            "room_id": str(ROOM_ID),
            "scene_id": str(SCENE_ID),
            "duration_seconds": 900,
            "after_alarm": {
                "room_id": str(ROOM_ID),
                "scene_id": str(SCENE_ID),
                "delay_seconds": 60,
            },
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "room": {"id": str(ROOM_ID), "name": "Bedroom"},
        "scene": {"id": str(SCENE_ID), "name": "Sunrise"},
        "duration_seconds": 900,
        "after_alarm": {
            "room": {"id": str(ROOM_ID), "name": "Bedroom"},
            "scene": {"id": str(SCENE_ID), "name": "Sunrise"},
            "delay_seconds": 60,
        },
    }


def test_rejects_a_scene_from_another_room(two_room_client: TestClient) -> None:
    response = two_room_client.put(
        "/daylight-alarm/configuration",
        headers=AUTH,
        json={
            "room_id": str(ROOM_ID),
            "scene_id": str(OTHER_SCENE_ID),
            "duration_seconds": 900,
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "scene_room_mismatch"
    assert response.json()["detail"] == (
        f"Hue scene {OTHER_SCENE_ID} does not belong to room {ROOM_ID}"
    )


def test_rejects_an_after_alarm_scene_from_another_room(
    two_room_client: TestClient,
) -> None:
    response = two_room_client.put(
        "/daylight-alarm/configuration",
        headers=AUTH,
        json={
            "room_id": str(ROOM_ID),
            "scene_id": str(SCENE_ID),
            "duration_seconds": 900,
            "after_alarm": {
                "room_id": str(ROOM_ID),
                "scene_id": str(OTHER_SCENE_ID),
                "delay_seconds": 60,
            },
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "scene_room_mismatch"
    assert response.json()["detail"] == (
        f"Hue scene {OTHER_SCENE_ID} does not belong to room {ROOM_ID}"
    )


def test_rejects_an_unknown_scene(two_room_client: TestClient) -> None:
    unknown_scene_id = UUID(int=5)
    response = two_room_client.put(
        "/daylight-alarm/configuration",
        headers=AUTH,
        json={
            "room_id": str(ROOM_ID),
            "scene_id": str(unknown_scene_id),
            "duration_seconds": 900,
        },
    )

    assert response.status_code == 404
    assert response.json()["code"] == "scene_not_found"
    assert response.json()["detail"] == f"Hue scene not found: {unknown_scene_id}"


def test_starts_and_stops_daylight_alarm(
    client: TestClient, hue_client: FakeHueClient
) -> None:
    started = client.post("/daylight-alarm/start", headers=AUTH)
    stopped = client.post("/daylight-alarm/stop", headers=AUTH)

    assert started.status_code == 202
    assert UUID(started.json()["run_id"])
    assert started.json() == {
        "run_id": started.json()["run_id"],
        "status": "started",
        "duration_seconds": 1800,
    }
    assert stopped.status_code == 204
    assert hue_client.commands == [("activate", SCENE_ID, 1)]


def test_overrides_duration_for_one_run(client: TestClient) -> None:
    started = client.post(
        "/daylight-alarm/start",
        headers=AUTH,
        json={"duration_seconds": 10},
    )
    stopped = client.post("/daylight-alarm/stop", headers=AUTH)

    assert started.status_code == 202
    assert UUID(started.json()["run_id"])
    assert started.json() == {
        "run_id": started.json()["run_id"],
        "status": "started",
        "duration_seconds": 10,
    }
    assert stopped.status_code == 204


def test_rejects_a_second_alarm_with_the_documented_error(client: TestClient) -> None:
    first = client.post("/daylight-alarm/start", headers=AUTH)
    second = client.post("/daylight-alarm/start", headers=AUTH)
    client.post("/daylight-alarm/stop", headers=AUTH)

    assert first.status_code == 202
    assert second.status_code == 409
    assert second.headers["content-type"] == "application/problem+json"
    assert second.json() == {
        "type": "urn:huerise:problem/alarm_already_running",
        "title": "Alarm already running",
        "status": 409,
        "code": "alarm_already_running",
        "detail": "Daylight alarm is already running",
    }


def test_reports_a_control_takeover_during_start(tmp_path: Path) -> None:
    class OverriddenClient(FakeHueClient):
        async def watch_room(self, room_id: UUID) -> None:
            await super().watch_room(room_id)
            self.overridden.set()

    hue_client = OverriddenClient(
        [Room(ROOM_ID, "Bedroom", (Scene(SCENE_ID, "Sunrise", 80),))]
    )
    with _client(tmp_path, hue_client) as client:
        response = client.post("/daylight-alarm/start", headers=AUTH)

    assert response.status_code == 409
    assert response.json()["code"] == "lighting_overridden"
    assert hue_client.commands == []
    assert hue_client.closed


def test_request_validation_matches_documented_error(client: TestClient) -> None:
    response = client.post(
        "/daylight-alarm/start",
        headers=AUTH,
        json={"duration_seconds": 0},
    )

    assert response.status_code == 422
    assert response.json() == {
        "type": "urn:huerise:problem/request_validation_error",
        "title": "Request validation failed",
        "status": 422,
        "code": "request_validation_error",
        "errors": [
            {
                "pointer": "#/duration_seconds",
                "detail": "Input should be greater than or equal to 1",
                "code": "greater_than_equal",
            }
        ],
    }


def test_exposes_onboarding_state(client: TestClient) -> None:
    response = client.get("/hue/bridge", headers=AUTH)

    assert response.status_code == 200
    assert response.json() == {
        "state": "ready",
        "bridge_id": "bridge-1",
        "ip_address": "192.0.2.10",
        "read_only": False,
    }


def test_supports_complete_client_onboarding_flow(client: TestClient) -> None:
    bridges = client.get("/hue/bridges", headers=AUTH)
    selected = client.put("/hue/bridge", headers=AUTH, json={"bridge_id": "bridge-1"})
    registered = client.post("/hue/bridge/register", headers=AUTH)

    assert bridges.status_code == 200
    assert bridges.json() == [
        {"id": "bridge-1", "ip_address": "192.0.2.10", "selected": True}
    ]
    assert selected.json()["state"] == "link_button_required"
    assert registered.json()["state"] == "ready"


def test_apply_validate_reload_and_retry(
    client: TestClient, tmp_path: Path, hue_client: FakeHueClient
) -> None:
    document = f"""version: 1
profiles:
  gentle:
    scene_id: {SCENE_ID}
    duration_seconds: 900
"""
    path = tmp_path / "huerise.yml"
    previous = path.read_bytes()
    validate = client.post(
        "/daylight-alarm/configuration/validate",
        headers=AUTH,
        json={"contents": document},
    )
    assert validate.status_code == 200
    assert path.read_bytes() == previous
    apply = client.put(
        "/daylight-alarm/profiles", headers=AUTH, json={"contents": document}
    )
    assert apply.status_code == 200
    assert apply.json() == validate.json()
    assert "app_key" not in path.read_text()
    assert client.get("/readiness").status_code == 200
    assert (
        client.get("/daylight-alarm/configuration", headers=AUTH).json()[
            "duration_seconds"
        ]
        == 900
    )

    active = path.read_bytes()
    for invalid in [
        document.replace("900", "-1"),
        document.replace(str(SCENE_ID), str(OTHER_SCENE_ID)),
    ]:
        response = client.put(
            "/daylight-alarm/profiles", headers=AUTH, json={"contents": invalid}
        )
        assert response.status_code in (404, 422)
        assert path.read_bytes() == active
    assert hue_client.commands == []
    request_id = str(UUID(int=20))
    body = {"profile": "gentle", "request_id": request_id}

    def start(body):
        return client.post("/daylight-alarm/start", headers=AUTH, json=body)

    run = start(body)
    assert run.status_code == 202
    path.write_text(document.replace("900", "600"), encoding="utf-8")
    assert start(body).json() == run.json()
    assert (
        start({**body, "duration_seconds": 2}).json()["code"] == "request_id_conflict"
    )
    url = f"/daylight-alarm/runs/{request_id}"
    assert client.get(url, headers=AUTH).json()["state"] == "running"
    client.post("/daylight-alarm/stop", headers=AUTH)
    assert client.get(url, headers=AUTH).json()["state"] == "stopped"
    assert start(body).json() == run.json()
    assert len(hue_client.commands) == 1
    assert start({"profile": "missing"}).status_code == 422
    assert start({"profile": "gentle"}).json()["duration_seconds"] == 600
    assert (
        client.get(f"/daylight-alarm/runs/{OTHER_ROOM_ID}", headers=AUTH).status_code
        == 404
    )


def test_setting_default_keeps_other_profiles(client: TestClient) -> None:
    document = f"""version: 1
profiles:
  default:
    scene_id: {SCENE_ID}
    duration_seconds: 600
  weekend:
    scene_id: {SCENE_ID}
    duration_seconds: 900
    after_alarm:
      scene_id: {SCENE_ID}
      delay_seconds: 10
"""
    invalid = document.replace("  default:", "  weekday:")
    response = client.put(
        "/daylight-alarm/profiles", headers=AUTH, json={"contents": invalid}
    )
    assert response.status_code == 422
    response = client.put(
        "/daylight-alarm/profiles", headers=AUTH, json={"contents": document}
    )
    assert response.status_code == 200
    updated = client.put(
        "/daylight-alarm/configuration",
        headers=AUTH,
        json={
            "room_id": str(ROOM_ID),
            "scene_id": str(SCENE_ID),
            "duration_seconds": 300,
        },
    )
    assert updated.status_code == 200
    assert (
        client.get("/daylight-alarm/configuration", headers=AUTH).json()[
            "duration_seconds"
        ]
        == 300
    )
    weekend = client.post(
        "/daylight-alarm/start", headers=AUTH, json={"profile": "weekend"}
    )
    assert weekend.json()["duration_seconds"] == 900


def test_direct_room_mismatch_prevents_start(
    client: TestClient, hue_client: FakeHueClient, tmp_path: Path
) -> None:
    path = tmp_path / "huerise.yml"
    path.write_text(
        path.read_text().replace(str(ROOM_ID), str(OTHER_ROOM_ID)), encoding="utf-8"
    )
    response = client.post("/daylight-alarm/start", headers=AUTH)
    assert response.status_code == 422
    assert response.json()["code"] == "scene_room_mismatch"
    assert client.get("/readiness").status_code == 503
    assert hue_client.commands == []
