"""Usual departures and returns (routine.py)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from custom_components.fresh_air_advisor.routine import (
    Routine,
    Trip,
    Usual,
    absences,
    home_periods,
    learn_routine,
    next_trip,
)

START = datetime(2026, 11, 23, 0, 0, tzinfo=UTC)  # a Monday
END = START + timedelta(days=10)


def at(day: int, hour: float) -> datetime:
    return START + timedelta(days=day, hours=hour)


def weekday(day: date) -> bool:
    return day.weekday() < 5


DAYS = [(START + timedelta(days=i)).date() for i in range(10)]


def test_home_periods_union_of_people() -> None:
    changes = {
        "person.a": [(at(-1, 20), True), (at(0, 7.5), False), (at(0, 17), True)],
        "person.b": [(at(-1, 20), True), (at(0, 8), False), (at(0, 16), True)],
    }
    assert home_periods(changes, START, at(1, 0)) == [(START, at(0, 8)), (at(0, 16), at(1, 0))]
    # one arrives exactly when the other leaves: no gap
    handover = {"person.a": [(at(0, 0), True), (at(0, 9), False)], "person.b": [(at(0, 9), True)]}
    assert home_periods(handover, START, at(1, 0)) == [(START, at(1, 0))]
    # nobody home at all, or a change after the end
    assert home_periods({"person.a": [(at(0, 0), False), (at(2, 0), True)]}, START, at(1, 0)) == []
    assert home_periods({}, START, END) == []


def test_absences() -> None:
    periods = [(START, at(0, 8)), (at(0, 9), at(0, 12)), (at(0, 16), at(0, 22))]
    assert absences(periods, at(1, 0)) == [(at(0, 12), at(0, 16)), (at(0, 22), None)]
    assert absences(periods, at(0, 23.99)) == [(at(0, 12), at(0, 16))]  # 22:00 is not two hours yet
    assert absences(periods, at(1, 0), timedelta(minutes=60)) == [
        (at(0, 8), at(0, 9)),
        (at(0, 12), at(0, 16)),
        (at(0, 22), None),
    ]
    assert absences([(START, at(0, 10))], at(0, 12)) == [(at(0, 10), None)]
    assert absences([(START, at(0, 10))], at(0, 11.99)) == []


def _workweek(departures: dict[int, float], back: float = 16.5) -> list[tuple[datetime, datetime | None]]:
    return [(at(day, hour), at(day, back)) for day, hour in departures.items()]


def test_regular_workdays() -> None:
    # Mon-Fri, Mon-Fri of the second week: leaves 7:20-7:40, back 16:30
    away = _workweek({0: 7.5, 1: 7.33, 2: 7.66, 3: 7.5, 4: 7.4, 7: 7.5, 8: 7.6})
    routine = learn_routine(away, DAYS, weekday, UTC)
    assert routine.workday == Usual(time(7, 30), time(16, 30), 7, 8)
    assert routine.other is None


def test_irregular_or_too_few() -> None:
    assert learn_routine(_workweek({0: 7.5, 1: 7.5}), DAYS, weekday, UTC).workday is None
    # four of eight workdays is not most of them
    assert learn_routine(_workweek({0: 7.5, 1: 7.5, 2: 7.5, 3: 7.5}), DAYS, weekday, UTC).workday is None
    # five of eight is
    five = learn_routine(_workweek({0: 7.5, 1: 7.5, 2: 7.5, 3: 7.5, 4: 7.5}), DAYS, weekday, UTC)
    assert five.workday == Usual(time(7, 30), time(16, 30), 5, 8)
    # times all over the day
    scattered = _workweek({0: 6, 1: 8, 2: 10, 3: 12, 4: 14, 7: 16, 8: 9})
    assert learn_routine(scattered, DAYS, weekday, UTC).workday is None


def test_tolerance_is_thirty_minutes() -> None:
    edge = _workweek({0: 7.0, 1: 7.5, 2: 7.5, 3: 8.0, 4: 7.5})
    assert learn_routine(edge, DAYS, weekday, UTC).workday.days == 5
    beyond = _workweek({0: 6.98, 1: 7.5, 2: 7.5, 3: 8.02, 4: 7.5})
    assert learn_routine(beyond, DAYS, weekday, UTC).workday is None


def test_only_the_first_absence_of_a_day_counts() -> None:
    away = [(at(d, 7.5), at(d, 12)) for d in (0, 1, 2, 3, 4)] + [
        (at(d, 13), at(d, 18)) for d in (0, 1, 2, 3, 4)
    ]
    routine = learn_routine(away, DAYS, weekday, UTC)
    assert routine.workday == Usual(time(7, 30), time(12, 0), 5, 8)


def test_weekend_and_custom_workdays() -> None:
    away = [(at(d, 10), at(d, 15)) for d in (5, 6)] + [(at(d, 7.5), None) for d in (0, 1, 2, 3, 4)]
    # a 10 day window has only two weekend days
    routine = learn_routine(away, DAYS, weekday, UTC)
    assert routine.other is None
    assert routine.workday == Usual(time(7, 30), None, 5, 8)
    # every day a workday
    everyday = learn_routine(away, DAYS, lambda _: True, UTC)
    assert everyday.workday is None  # 5 of 10 days at 7:30 is not most of them
    assert everyday.other is None


def test_days_outside_the_window_and_overnight_return() -> None:
    away = [(at(d, 20), at(d + 1, 2)) for d in (0, 1, 2, 3, 4)] + [(at(-3, 7), at(-3, 9))]
    routine = learn_routine(away, DAYS, weekday, UTC)
    assert routine.workday == Usual(time(20, 0), time(2, 0), 5, 8)


def test_local_time_zone() -> None:
    from zoneinfo import ZoneInfo

    prague = ZoneInfo("Europe/Prague")
    away = _workweek({0: 6.5, 1: 6.5, 2: 6.5, 3: 6.5, 4: 6.5})  # 6:30 UTC = 7:30 in Prague
    routine = learn_routine(away, DAYS, weekday, prague)
    assert routine.workday.departure == time(7, 30)
    assert routine.workday.arrival == time(17, 30)


def test_next_trip() -> None:
    routine = Routine(workday=Usual(time(7, 30), time(16, 30), 5, 8), other=Usual(time(10, 0), None, 3, 4))
    lead = timedelta(minutes=60)
    now = datetime(2026, 12, 3, 6, 45, tzinfo=UTC)
    assert next_trip(routine, now, True, lead) == Trip(
        datetime(2026, 12, 3, 7, 30, tzinfo=UTC), datetime(2026, 12, 3, 16, 30, tzinfo=UTC)
    )
    assert next_trip(routine, now.replace(hour=6, minute=29), True, lead) is None  # more than an hour ahead
    assert next_trip(routine, now.replace(hour=6, minute=30), True, lead) is not None
    assert next_trip(routine, now.replace(hour=7, minute=30), True, lead) is None  # already now
    assert next_trip(routine, now.replace(hour=9, minute=30), False, lead) == Trip(
        datetime(2026, 12, 3, 10, 0, tzinfo=UTC), None
    )
    assert next_trip(Routine(), now, True, lead) is None
    night = Routine(workday=Usual(time(22, 0), time(6, 0), 5, 8))
    trip = next_trip(night, now.replace(hour=21, minute=30), True, lead)
    assert trip.arrival == datetime(2026, 12, 4, 6, 0, tzinfo=UTC)


def test_more_periods_of_one_person() -> None:
    changes = {
        "person.a": [
            (at(0, 6), True),
            (at(0, 8), False),
            (at(0, 12), True),
            (at(0, 13), False),
            (at(0, 18), True),
        ]
    }
    assert home_periods(changes, START, at(1, 0)) == [
        (at(0, 6), at(0, 8)),
        (at(0, 12), at(0, 13)),
        (at(0, 18), at(1, 0)),
    ]


def test_exactly_the_minimum_of_days() -> None:
    three_days = [START.date() + timedelta(days=i) for i in range(5)]
    away = [(at(d, 7.5), at(d, 16)) for d in (0, 1, 2)]
    assert learn_routine(away, three_days, lambda _: True, UTC).workday == Usual(
        time(7, 30), time(16, 0), 3, 5
    )
    # three of six days is not most of them, three of five is
    six_days = [START.date() + timedelta(days=i) for i in range(6)]
    assert learn_routine(away, six_days, lambda _: True, UTC).workday is None


def test_other_days_and_seconds() -> None:
    def short_week(day: date) -> bool:
        return day.weekday() < 3  # Mon-Wed

    away = [(at(d, 9.0) + timedelta(seconds=40), at(d, 13)) for d in (3, 4, 5, 6, 9)]
    routine = learn_routine(away, DAYS, short_week, UTC)
    assert routine.other == Usual(time(9, 1), time(13, 0), 4, 4)  # Thu-Sun; Wed the 2nd is a workday
    assert routine.workday is None


def test_return_around_midnight() -> None:
    away = [(at(0, 20), at(0, 23.84)), (at(1, 20), at(2, 0.17)), (at(2, 20), at(3, 0.34))]
    routine = learn_routine(away, DAYS[:4], lambda _: True, UTC)
    assert routine.workday.arrival == time(0, 10)
