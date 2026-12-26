import asyncio
from datetime import UTC, datetime, timedelta

import httpx2
import pytest
from fastapi import FastAPI
from fastapi_canon.integrations.database import installed_database
from fastapi_canon.testing import running

from huerise.app import create_app
from huerise.features.sunrise.domain.model import Sunrise


async def migrate(app: FastAPI) -> None:
    db = installed_database(app)
    assert db and db.migrations
    async with db.database.open_engine() as engine:
        await db.migrations.upgrade(engine)


async def test_real_job_claims_one_alarm_after_restart(
    composition, clock, bridge
) -> None:
    first = composition.build(FastAPI(), jobs=False)
    await migrate(first)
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
                "timezone": "Europe/Berlin",
                "onDate": "2026-12-28",
            },
        )
        assert response.status_code == 201, response.text
    assert not bridge.starts

    clock.instant = datetime(2026, 12, 28, 6, 10, tzinfo=UTC)
    second = composition.build(FastAPI())
    async with (
        running(second),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(second),
            base_url="http://testserver",
            headers=headers,
        ) as client,
    ):
        async with asyncio.timeout(10):
            while True:
                (alarm,) = (await client.get("/api/v1/alarms")).json()
                if alarm["lastResult"] == "started":
                    break
                await asyncio.sleep(0.05)
        assert not alarm["enabled"]
        assert bridge.starts == [Sunrise("morning", "Bedroom/Dawn", 1200)]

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
    assert len(bridge.starts) == 1


@pytest.mark.parametrize(
    "credentials", [None, ("", ""), ("192.0.2.1", "invalid-secret")]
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
    monkeypatch.setenv("HUERISE_DATABASE", str(tmp_path / "test.sqlite3"))
    app = create_app()
    await migrate(app)
    async with (
        running(app),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app), base_url="http://testserver"
        ) as client,
    ):
        assert (await client.get("/health")).json() == {"status": "ok"}
        page = await client.get("/")
        assert page.status_code == 200 and "test-api-key" not in page.text
        assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        for asset in ("app.js", "style.css", "dawn.svg", "sun.svg"):
            assert (await client.get(f"/assets/{asset}")).status_code == 200
        assert (await client.get("/assets/index.html")).status_code == 404
        assert (await client.get("/api/v1/scenes")).status_code == 401
        result = await client.get(
            "/api/v1/scenes", headers={"Authorization": "Bearer test-api-key"}
        )
        assert result.status_code == 503
        assert result.json()["code"] == "bridge_not_configured"
        assert "invalid-secret" not in result.text
        assert "invalid-secret" not in caplog.text
