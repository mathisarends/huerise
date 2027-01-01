from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID

import pytest
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import async_sessionmaker

from huerise.features.alarms.domain import (
    Alarm,
    AlarmId,
    AlarmRun,
    Outcome,
    RunChanged,
    RunId,
    RunStatus,
    Schedule,
)
from huerise.features.alarms.infrastructure.repository import SqlAlarmRepository
from huerise.features.alarms.infrastructure.runs import SqlRuns
from huerise.features.sunrise.domain import Lamp, Sunrise, Target
from huerise.platform.database import create_database, upgrade_database

START = datetime(2026, 12, 28, 6, tzinfo=UTC)
PLAN = Sunrise("morning", "Bedroom/Dawn", 1800)
SCHEDULE = Schedule(time(7, 30), "Europe/Berlin", date(2026, 12, 28))


async def test_runs_keep_their_snapshot_and_reject_stale_writes(sessions) -> None:
    alarm = Alarm.create(SCHEDULE, PLAN, START, enabled=True)
    run = AlarmRun.scheduled(alarm, START)
    async with sessions.begin() as session:
        alarms = SqlAlarmRepository(session)
        await alarms.add(alarm)
        assert await alarms.save(alarm.advance(START, Outcome.CLAIMED))
        await SqlRuns(session).add(run)

    target = Target(UUID(int=4), (Lamp(UUID(int=7), 70),))
    async with sessions.begin() as session:
        runs = SqlRuns(session)
        assert await runs.due(START - timedelta(seconds=1)) is None
        assert await runs.due(START) == run.id
        assert await runs.get(run.id) == run
        current = await runs.save(replace(run, status=RunStatus.RUNNING, target=target))
        assert current.revision > run.revision

    async with sessions.begin() as session:
        runs = SqlRuns(session)
        alarms = SqlAlarmRepository(session)
        stored = await alarms.get_by_id(alarm.id)
        assert stored and stored.last_result == Outcome.STARTED
        assert await runs.active() == [current]
        with pytest.raises(RunChanged):
            await runs.save(run.finish(RunStatus.FAILED, START))
        assert await alarms.delete(alarm.id)
        final = await runs.save(current.finish(RunStatus.COMPLETED, run.wake_at))

    async with sessions.begin() as session:
        runs = SqlRuns(session)
        assert not await runs.active()
        assert await runs.due(run.wake_at) is None
        assert await runs.history(alarm_id=alarm.id, limit=1) == [final]
        assert await runs.history(alarm_id=AlarmId(UUID(int=0)), limit=1) == []


async def test_rolled_back_claim_never_consumes_the_alarm(sessions) -> None:
    alarm = Alarm.create(SCHEDULE, PLAN, START, enabled=True)
    async with sessions.begin() as session:
        await SqlAlarmRepository(session).add(alarm)
    async with sessions() as session:
        assert await SqlAlarmRepository(session).save(
            alarm.advance(START, Outcome.CLAIMED)
        )
        await SqlRuns(session).add(AlarmRun.scheduled(alarm, START))
        await session.rollback()
    async with sessions.begin() as session:
        assert await SqlRuns(session).active() == []
        assert await SqlAlarmRepository(session).due(START) == alarm


async def test_upgrade_preserves_existing_alarms_without_guessing_past_runs(
    database,
) -> None:
    upgrade_database(database, "0001")
    alarm = Alarm.create(SCHEDULE, PLAN, START, enabled=True)
    async with create_database(database).open_engine() as engine:
        sessions = async_sessionmaker(engine)
        async with engine.begin() as connection:
            await connection.exec_driver_sql(
                "INSERT INTO alarms (id, wake_time, timezone, on_date, weekdays, "
                "profile, scene, duration_seconds, next_start_utc, revision) "
                "VALUES (?, '07:30:00', 'Europe/Berlin', '2026-12-28', '[]', "
                "'morning', 'Bedroom/Dawn', 1800, ?, 0)",
                (alarm.id.hex, int(START.timestamp())),
            )
        upgrade_database(database)
        async with sessions.begin() as session:
            assert await SqlAlarmRepository(session).get_by_id(alarm.id) == alarm
            assert await SqlRuns(session).history(alarm_id=None, limit=1) == []


async def test_existing_runs_survive_the_name_migration(database) -> None:
    upgrade_database(database, "0002")
    async with create_database(database).open_engine() as engine:
        async with engine.begin() as connection:
            await connection.exec_driver_sql(
                "INSERT INTO alarm_runs (id, scene, duration_seconds, scheduled_utc, "
                "wake_utc, updated_utc, finished_utc, status, attempts, revision) "
                "VALUES (?, 'Bedroom/Dawn', 1800, 0, 1800, 1800, 1800, 'completed', 1, 0)",
                (UUID(int=42).hex,),
            )
        upgrade_database(database)
        async with async_sessionmaker(engine).begin() as session:
            run = await SqlRuns(session).get(RunId(UUID(int=42)))
            assert run and run.status == RunStatus.COMPLETED
            assert run.alarm_name is None
            assert run.sunrise.scene == "Bedroom/Dawn"


async def test_failed_upgrade_leaves_the_database_unchanged(database) -> None:
    upgrade_database(database, "0002")
    async with create_database(database).open_engine() as engine:
        async with engine.begin() as connection:
            await connection.exec_driver_sql(
                "ALTER TABLE alarm_runs ADD COLUMN alarm_name VARCHAR"
            )
        with pytest.raises(OperationalError, match="alarm_name"):
            upgrade_database(database)
        async with engine.connect() as connection:
            versions = await connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version"
            )
            assert versions.scalars().all() == ["0002"]
            columns = await connection.exec_driver_sql(
                "SELECT name FROM pragma_table_info('alarms')"
            )
            assert "name" not in columns.scalars().all()
