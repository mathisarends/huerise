from datetime import UTC, date, datetime, time, timedelta

import pytest

from huerise.features.alarms.domain.alarm import Alarm, Outcome
from huerise.features.alarms.domain.errors import InvalidSchedule, NoNextOccurrence
from huerise.features.alarms.domain.schedule import Schedule, Weekday
from huerise.features.sunrise.domain.model import Sunrise

NOW = datetime(2026, 12, 27, 21, tzinfo=UTC)
DAWN = Sunrise("default", "Sun", 1800)


def test_next_weekday_is_local_and_start_may_cross_midnight() -> None:
    schedule = Schedule(time(0, 15), "Europe/Berlin", weekdays=(Weekday.MON,))
    alarm = Alarm.create(schedule, DAWN, NOW, enabled=True)
    assert alarm.next_wake_at == datetime(2026, 12, 27, 23, 15, tzinfo=UTC)
    assert alarm.next_start_at == datetime(2026, 12, 27, 22, 45, tzinfo=UTC)
    skipped = alarm.advance(NOW, Outcome.SKIPPED)
    assert skipped.next_wake_at == datetime(2027, 1, 3, 23, 15, tzinfo=UTC)
    assert skipped.last_wake_at == alarm.next_wake_at
    assert (
        skipped.update(schedule, DAWN, NOW, enabled=True).next_wake_at
        == skipped.next_wake_at
    )


def test_reordering_weekdays_does_not_restore_a_skipped_alarm() -> None:
    schedule = Schedule(time(7), "UTC", weekdays=(Weekday.FRI, Weekday.MON))
    alarm = Alarm.create(schedule, DAWN, NOW, enabled=True)
    skipped = alarm.advance(NOW, Outcome.SKIPPED)
    reordered = Schedule(time(7), "UTC", weekdays=(Weekday.MON, Weekday.FRI))
    edited = skipped.update(reordered, DAWN, NOW, enabled=True)
    assert edited.next_wake_at == datetime(2027, 1, 1, 7, tzinfo=UTC)


def test_repeated_hour_only_runs_once() -> None:
    schedule = Schedule(time(2, 30), "Europe/Berlin", weekdays=(Weekday.SUN,))
    first = datetime(2026, 10, 25, 0, 30, tzinfo=UTC)
    assert schedule.next_after(first - timedelta(minutes=1)) == first
    assert schedule.next_after(first) == datetime(2026, 11, 1, 1, 30, tzinfo=UTC)


def test_nonexistent_hour_shifts_by_the_gap() -> None:
    schedule = Schedule(time(2, 30), "Europe/Berlin", date(2026, 3, 29))
    assert schedule.next_after(datetime(2026, 3, 28, tzinfo=UTC)) == datetime(
        2026, 3, 29, 1, 30, tzinfo=UTC
    )


def test_one_off_is_exhausted_when_skipped() -> None:
    schedule = Schedule(time(7, 30), "Europe/Berlin", date(2026, 12, 28))
    alarm = Alarm.create(schedule, DAWN, NOW, enabled=True)
    skipped = alarm.advance(NOW, Outcome.SKIPPED)
    assert not skipped.enabled
    assert skipped.next_start_at is None
    with pytest.raises(NoNextOccurrence):
        skipped.advance(NOW, Outcome.SKIPPED)
    with pytest.raises(InvalidSchedule):
        skipped.update(schedule, DAWN, NOW + timedelta(days=1), enabled=True)
    with pytest.raises(InvalidSchedule):
        Alarm.create(schedule, DAWN, NOW + timedelta(days=1), enabled=True)


@pytest.mark.parametrize(
    ("wake_time", "zone", "day", "weekdays"),
    [
        (time(7), "UTC", None, ()),
        (time(7), "UTC", NOW.date(), (Weekday.MON,)),
        (time(7), "UTC", None, (Weekday.MON, Weekday.MON)),
        (time(7), "Nowhere", NOW.date(), ()),
        (time(7), "../UTC", NOW.date(), ()),
        (time(7, tzinfo=UTC), "UTC", NOW.date(), ()),
        (time(7, microsecond=1), "UTC", NOW.date(), ()),
    ],
)
def test_bad_schedule(wake_time, zone, day, weekdays) -> None:
    with pytest.raises(InvalidSchedule):
        Schedule(wake_time, zone, day, weekdays)
