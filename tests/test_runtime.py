import asyncio
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import httpx2
import pytest
from fastapi import FastAPI
from fastapi_canon import inspect_app
from fastapi_canon.integrations import Database
from fastapi_canon.testing import running

from huerise.app import create_app
from huerise.features.health.presentation.router import router as health_router
from huerise.platform.database import upgrade_database


async def test_real_job_claims_one_alarm_after_restart(
    composition, env, clock, bridge
) -> None:
    first = composition.build(FastAPI(), background=False)
    upgrade_database(env.database)
    headers = {"Authorization": "Bearer test-api-key"}
    async with (
        running(first),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(first),
            base_url="http://testserver",
            headers=headers,
        ) as client,
    ):
        response = await client.post(
            "/api/v1/alarms",
            json={
                "wakeTime": "07:30",
                "name": "Arbeit",
                "timezone": "Europe/Berlin",
                "onDate": "2026-12-28",
            },
        )
        assert response.status_code == 201, response.text
    assert not bridge.starts

    clock.instant = datetime(2026, 12, 28, 6, 10, tzinfo=UTC)
    server = FastAPI()
    server.include_router(health_router)
    second = composition.build(server)
    async with (
        running(second),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(second),
            base_url="http://testserver",
            headers=headers,
        ) as client,
    ):
        async with asyncio.timeout(10):
            await bridge.dimmed.wait()
            clock.instant += timedelta(seconds=1)
            while True:
                (alarm,) = (await client.get("/api/v1/alarms")).json()
                if alarm["lastResult"] == "started":
                    break
                await asyncio.sleep(0.05)
        assert not alarm["enabled"]
        assert alarm["name"] == "Arbeit"
        assert bridge.dims == [bridge.target]
        assert bridge.fades == [1199]
        assert (await client.get("/ready")).status_code == 200
        details = (await client.get("/api/v1/status")).json()
        assert details["ready"] and details["lastPollAt"]
        assert details["lastBridgeCheckAt"]
        bridge.fail = "list"
        assert (await client.get("/ready")).status_code == 503
        offline = (await client.get("/api/v1/status")).json()
        assert not offline["bridge"] and offline["scheduler"]
        assert offline["lastBridgeCheckAt"] == details["lastBridgeCheckAt"]
        bridge.fail = None

    clock.instant += timedelta(minutes=1)
    third = composition.build(FastAPI())
    async with (
        running(third),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(third),
            base_url="http://testserver",
            headers=headers,
        ) as client,
    ):
        (alarm,) = (await client.get("/api/v1/alarms")).json()
        assert alarm["lastResult"] == "started"
    assert len(bridge.dims) == len(bridge.fades) == 1


async def test_access_log_keeps_only_failed_probes(composition, bridge, capsys) -> None:
    server = FastAPI()
    server.include_router(health_router)
    app = composition.for_test(
        features=["platform", "sunrise", "alarms"], database=Database.for_test()
    ).build(server)
    async with (
        running(app),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app), base_url="http://testserver"
        ) as client,
    ):
        assert (await client.get("/health")).status_code == 200
        async with asyncio.timeout(10):
            while (await client.get("/ready")).status_code != 200:
                await asyncio.sleep(0.05)
        capsys.readouterr()
        assert (await client.get("/ready")).status_code == 200
        assert (await client.get("/health")).status_code == 200
        bridge.fail = "list"
        assert (await client.get("/ready")).status_code == 503
    output = capsys.readouterr()
    assert not output.out
    records = [json.loads(line) for line in output.err.splitlines()]
    requests = [
        (record["route"], record["status"])
        for record in records
        if record["logger"] == "fastapi_canon.access"
    ]
    assert requests == [("/ready", 503)]


async def test_job_log_keeps_only_failed_alarm_checks(
    composition, bridge, capsys, monkeypatch
) -> None:
    app = composition.for_test(
        features=["platform", "sunrise", "alarms"], database=Database.for_test()
    ).build(FastAPI())
    checked = asyncio.Event()

    async def observe(target):
        checked.set()
        return bridge.readings

    async def crash(target):
        checked.set()
        monkeypatch.setattr(bridge, "observe", observe)
        raise RuntimeError("lamp state is broken")

    async def check_lights(result) -> None:
        checked.clear()
        monkeypatch.setattr(bridge, "observe", result)
        bridge.events.put_nowait(bridge.readings[0].id)
        async with asyncio.timeout(10):
            await checked.wait()

    async with (
        running(app),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app),
            base_url="http://testserver",
            headers={"Authorization": "Bearer test-api-key"},
        ) as client,
    ):
        started = await client.post("/api/v1/sunrises", json={})
        assert started.status_code == 200, started.text
        await check_lights(observe)
        await check_lights(crash)
    records = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    (failure,) = [record for record in records if record.get("job_name") == "run_alarm"]
    assert failure["event"] == "job.failed"
    assert "lamp state is broken" in json.dumps(failure["exception"])


async def test_real_listener_interrupts_a_run_when_its_lamp_is_switched_off(
    composition, bridge
) -> None:
    app = composition.for_test(
        features=["platform", "sunrise", "alarms"], database=Database.for_test()
    ).build(FastAPI())
    async with (
        running(app),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app),
            base_url="http://testserver",
            headers={"Authorization": "Bearer test-api-key"},
        ) as client,
    ):
        started = await client.post("/api/v1/sunrises", json={})
        assert started.status_code == 200, started.text
        (lamp,) = bridge.readings
        bridge.readings = (replace(lamp, is_on=False),)
        bridge.events.put_nowait(lamp.id)
        async with asyncio.timeout(10):
            while (await client.get("/api/v1/alarm-runs/active")).json():
                await asyncio.sleep(0.05)
        (run,) = (await client.get("/api/v1/alarm-runs")).json()
    assert run["status"] == "interrupted"
    assert run["lastError"] == "light_changed"


def test_only_the_probes_work_without_the_key(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    description = inspect_app(create_app())
    operations = [
        operation
        for feature in description.features
        for operation in (*feature.operations, *feature.websocket_operations)
    ]
    tools = [
        tool for feature in description.features for tool in feature.mcp_operations
    ]
    assert {item.operation_id for item in operations if not item.gates} == {
        "system.health_check",
        "system.ready",
    }
    assert tools and all(tool.gates for tool in tools)
    assert [(item.path, item.authenticated) for item in description.mcp_endpoints] == [
        ("/api/v1/mcp", True)
    ]


@pytest.mark.parametrize(
    "credentials",
    [None, ("", ""), ("192.0.2.1", "invalid-secret")],
    ids=["missing", "empty", "invalid"],
)
async def test_real_app_health_and_missing_credentials(
    tmp_path, monkeypatch, credentials, caplog
) -> None:
    monkeypatch.chdir(tmp_path)
    for name in ("HUE_BRIDGE_IP", "HUE_APP_KEY", "HUE_CLIENT_KEY"):
        monkeypatch.delenv(name, raising=False)
    if credentials is not None:
        monkeypatch.setenv("HUE_BRIDGE_IP", credentials[0])
        monkeypatch.setenv("HUE_APP_KEY", credentials[1])
    monkeypatch.setenv("HUERISE_API_KEY", "test-api-key")
    database = tmp_path / "test.sqlite3"
    monkeypatch.setenv("HUERISE_DATABASE", str(database))
    app = create_app()
    upgrade_database(database)
    async with (
        running(app),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app), base_url="http://testserver"
        ) as client,
    ):
        assert (await client.get("/health")).json() == {"status": "ok"}
        readiness = await client.get("/ready")
        assert readiness.status_code == 503
        assert readiness.json() == {"status": "unavailable"}
        assert (await client.get("/docs")).status_code == 200
        schema = await client.get("/openapi.json")
        assert "/api/v1/alarms" in schema.json()["paths"]
        assert "test-api-key" not in schema.text
        assert (await client.get("/api/v1/scenes")).status_code == 401
        result = await client.get(
            "/api/v1/scenes", headers={"Authorization": "Bearer test-api-key"}
        )
        assert result.status_code == 503
        assert result.json()["code"] == "bridge_not_configured"
        assert "invalid-secret" not in result.text
        assert "invalid-secret" not in caplog.text
