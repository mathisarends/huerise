from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from huerise.features.alarms.application.scheduler import ClaimDue, Dispatch
from huerise.features.alarms.application.service import AlarmService, Changes, Clock
from huerise.features.alarms.domain.alarm import Outcome
from huerise.features.alarms.domain.errors import AlarmNotFound
from huerise.features.alarms.domain.schedule import Schedule, Weekday
from huerise.features.alarms.infrastructure.orm import Base
from huerise.features.alarms.infrastructure.repository import SqlAlarmRepository
from huerise.features.sunrise.application.service import StartSunrise, SunrisePlans
from huerise.features.sunrise.domain.errors import BridgeUnavailable
from huerise.features.sunrise.domain.model import Scene, Sunrise
from huerise.features.sunrise.infrastructure.profiles import YamlProfiles

WAKE = datetime(2026, 12, 28, 6, 30, tzinfo=UTC)
SCHEDULE = Schedule(time(7, 30), "Europe/Berlin", date(2026, 12, 28))


class FakeClock(Clock):
    instant = WAKE - timedelta(hours=1)

    def now(self) -> datetime:
        return self.instant


class FakeBridge:
    def __init__(self) -> None:
        self.starts: list[Sunrise] = []
        self.fail = False

    async def list_scenes(self) -> list[Scene]:
        return []

    async def start(self, sunrise: Sunrise) -> None:
        self.starts.append(sunrise)
        if self.fail:
            raise BridgeUnavailable


@pytest.fixture
async def sessions(tmp_path: Path) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'alarms.sqlite3'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    try:
        yield async_sessionmaker(engine)
    finally:
        await engine.dispose()


@pytest.mark.parametrize(
    ("delay", "fail", "outcome"),
    [
        (0, False, Outcome.STARTED),
        (60, False, Outcome.STARTED),
        (120, True, Outcome.FAILED),
        (1800, False, Outcome.MISSED),
    ],
)
async def test_claim_survives_new_sessions_and_never_replays(
    tmp_path, sessions, delay, fail, outcome
) -> None:
    path = tmp_path / "profiles.yml"
    path.write_text("profiles: {morning: {scene: Dawn, duration: 30m}}")
    plans = SunrisePlans(YamlProfiles(path))
    clock = FakeClock()
    bridge = FakeBridge()
    bridge.fail = fail
    async with sessions.begin() as session:
        repo = SqlAlarmRepository(session)
        alarm = await AlarmService(repo, plans, clock).create(SCHEDULE)
        assert await ClaimDue(repo, clock)() is None
    path.unlink()

    clock.instant = WAKE - timedelta(seconds=1800 - delay)
    async with sessions.begin() as session:
        occurrence = await ClaimDue(SqlAlarmRepository(session), clock)()

    async with sessions.begin() as session:
        repo = SqlAlarmRepository(session)
        assert await ClaimDue(repo, clock)() is None
        if occurrence:
            await Dispatch(StartSunrise(bridge), repo, clock)(occurrence)

    async with sessions.begin() as session:
        saved = await SqlAlarmRepository(session).get_by_id(alarm.id)
        assert saved and not saved.enabled
        assert saved.last_result == outcome
        assert saved.last_wake_at == WAKE
        expected = [Sunrise("morning", "Dawn", 1800 - delay)] if delay < 1800 else []
        assert bridge.starts == expected


async def test_two_workers_cannot_claim_the_same_occurrence(tmp_path, sessions) -> None:
    clock = FakeClock()
    async with sessions.begin() as session:
        service = AlarmService(
            SqlAlarmRepository(session),
            SunrisePlans(YamlProfiles(tmp_path / "missing")),
            clock,
        )
        await service.create(SCHEDULE, scene="Sun")
    clock.instant = WAKE - timedelta(minutes=30)
    async with sessions.begin() as stale_session:
        stale = SqlAlarmRepository(stale_session)
        old = await stale.due(clock.instant)
        assert old
        async with sessions.begin() as session:
            assert await ClaimDue(SqlAlarmRepository(session), clock)()
        assert not await stale.save(old.advance(clock.instant, Outcome.CLAIMED))


async def test_edit_once_to_weekly_skip_disable_reenable_delete(
    tmp_path, sessions
) -> None:
    clock = FakeClock()
    async with sessions.begin() as session:
        repo = SqlAlarmRepository(session)
        service = AlarmService(
            repo, SunrisePlans(YamlProfiles(tmp_path / "missing")), clock
        )
        initial = await service.create(SCHEDULE, scene="Sun")
        weekly = await service.update(
            initial.id, Changes(weekdays=(Weekday.MON,), duration_seconds=10)
        )
        assert weekly.schedule.on_date is None
        assert weekly.next_wake_at == WAKE
        assert weekly.next_start_at == WAKE - timedelta(seconds=10)
        assert await repo.list_alarms() == [weekly]
        skipped = await service.skip_next(weekly.id)
        assert skipped.next_wake_at == WAKE + timedelta(weeks=1)
        disabled = await service.update(skipped.id, Changes(enabled=False))
        assert not disabled.enabled
        single = await service.update(
            disabled.id, Changes(enabled=True, on_date=WAKE.date(), scene="Other")
        )
        assert single.schedule.weekdays == ()
        assert single.sunrise.scene == "Other"
        await service.delete(single.id)
        assert await repo.list_alarms() == []
        with pytest.raises(AlarmNotFound):
            await service.delete(single.id)
        with pytest.raises(AlarmNotFound):
            await service.get_alarm(single.id)
