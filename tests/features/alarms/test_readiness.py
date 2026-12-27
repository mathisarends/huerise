from datetime import timedelta

from sqlalchemy import text

from huerise.features.alarms.application import CheckReadiness, Heartbeat
from huerise.features.alarms.infrastructure.readiness import CheckStorage


async def test_readable_but_read_only_sqlite_cannot_pass_readiness(sessions) -> None:
    async with sessions.begin() as session:
        await session.execute(text("PRAGMA query_only=ON"))
        assert await session.scalar(text("SELECT count(*) FROM alarms")) == 0
        storage = CheckStorage(session)
        assert not (await storage()).writable


async def test_fresh_poll_expires_even_if_database_and_bridge_work(
    sessions, clock, bridge
) -> None:
    heartbeat = Heartbeat()
    heartbeat.last_poll = clock.instant
    async with sessions.begin() as session:
        probe = CheckReadiness(heartbeat, bridge, CheckStorage(session), clock=clock)
        assert (await probe()).ready
        clock.instant += timedelta(seconds=16)
        status = await probe()
        assert not status.ready
        assert not status.scheduler
        assert status.database and status.bridge
