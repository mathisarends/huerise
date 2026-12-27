from datetime import UTC, date, datetime, time, timedelta

import pytest

from huerise.features.alarms.application import (
    AlarmService,
    Changes,
    ClaimDue,
)
from huerise.features.alarms.domain import AlarmNotFound, Outcome, Schedule, Weekday
from huerise.features.alarms.infrastructure.repository import SqlAlarmRepository
from huerise.features.alarms.infrastructure.runs import SqlRuns
from huerise.features.sunrise.application import ResolveSunrise
from huerise.features.sunrise.infrastructure.profiles import YamlProfiles

WAKE = datetime(2026, 12, 28, 6, 30, tzinfo=UTC)
SCHEDULE = Schedule(time(7, 30), "Europe/Berlin", date(2026, 12, 28))


async def test_two_workers_cannot_claim_the_same_occurrence(
    tmp_path, sessions, clock
) -> None:
    async with sessions.begin() as session:
        service = AlarmService(
            SqlAlarmRepository(session),
            ResolveSunrise(YamlProfiles(tmp_path / "missing")),
            clock,
            runs=SqlRuns(session),
        )
        await service.create(SCHEDULE, scene="Sun")
    clock.instant = WAKE - timedelta(minutes=30)
    async with sessions.begin() as stale_session:
        stale = SqlAlarmRepository(stale_session)
        old = await stale.due(clock.instant)
        assert old
        async with sessions.begin() as session:
            assert await ClaimDue(
                SqlAlarmRepository(session), SqlRuns(session), clock
            )()
        assert not await stale.save(old.advance(clock.instant, Outcome.CLAIMED))


async def test_edit_once_to_weekly_skip_disable_reenable_delete(
    tmp_path, sessions, clock
) -> None:
    async with sessions.begin() as session:
        repo = SqlAlarmRepository(session)
        service = AlarmService(
            repo,
            ResolveSunrise(YamlProfiles(tmp_path / "missing")),
            clock,
            runs=SqlRuns(session),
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
