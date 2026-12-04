"""Usual departures and returns, computed from the presence history (no Home Assistant imports).

The coordinator reads the history of the `person` entities from the recorder and asks
`learn_routine()` when the household usually leaves and comes back, separately for
workdays and other days. Before a usual departure, rooms that would need airing before
everyone is back are recommended right away.
"""

from __future__ import annotations

import statistics
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo

ROUTINE_DAYS = 10  # history read from the recorder (its default keep_days)
ROUTINE_MIN_ABSENCE = timedelta(hours=2)  # shorter trips (shopping) are not a departure
ROUTINE_MIN_DAYS = 3  # days with a departure needed to call it a routine
ROUTINE_MIN_SHARE = 0.6  # share of the days of the kind with a departure close to the usual time
ROUTINE_TOLERANCE = timedelta(minutes=30)  # "close to the usual time"

Change = tuple[datetime, bool]  # (when, at home)


@dataclass
class Usual:
    """Usual departure and return on one kind of day (local times)."""

    departure: time
    arrival: time | None
    days: int  # days that matched the usual departure
    of_days: int  # days of this kind in the history


@dataclass
class Routine:
    workday: Usual | None = None
    other: Usual | None = None


@dataclass
class Trip:
    """The next usual departure and the expected return (aware datetimes)."""

    departure: datetime
    arrival: datetime | None


def home_periods(
    changes: dict[str, list[Change]], start: datetime, end: datetime
) -> list[tuple[datetime, datetime]]:
    """Periods (start, end) when at least one of the people was home.

    `changes` holds, for every person, the state changes sorted by time; the first one may
    be before `start` (the state at the start)."""
    events: list[tuple[datetime, int]] = []
    for person_changes in changes.values():
        home_since: datetime | None = None
        for when, home in person_changes:
            when = max(when, start)
            if when >= end:
                break
            if home and home_since is None:
                home_since = when
            elif not home and home_since is not None:
                if when > home_since:
                    events += [(home_since, 1), (when, -1)]
                home_since = None
        if home_since is not None and end > home_since:
            events += [(home_since, 1), (end, -1)]
    # sweep; at the same moment arrivals go first, so one person arriving as another leaves is no gap
    events.sort(key=lambda event: (event[0], -event[1]))
    periods: list[tuple[datetime, datetime]] = []
    count = 0
    since: datetime | None = None
    for when, step in events:
        count += step
        if count == 1 and step == 1:
            since = when
        elif count == 0 and since is not None:
            periods.append((since, when))
            since = None
    return periods


def absences(
    periods: list[tuple[datetime, datetime]], end: datetime, min_absence: timedelta = ROUTINE_MIN_ABSENCE
) -> list[tuple[datetime, datetime | None]]:
    """Times everyone was away for at least `min_absence`: (left, came back or None if still away)."""
    result: list[tuple[datetime, datetime | None]] = []
    for (_, left), following in zip(periods, [*periods[1:], None], strict=False):
        back = following[0] if following else None
        if (back or end) - left >= min_absence:
            result.append((left, back))
    return result


def _usual(trips: list[tuple[datetime, datetime | None]], of_days: int) -> Usual | None:
    if len(trips) < ROUTINE_MIN_DAYS or not of_days:
        return None
    minutes = [_minutes(left.timetz()) for left, _ in trips]
    middle = statistics.median(minutes)
    close = [trip for trip, m in zip(trips, minutes, strict=True) if abs(m - middle) <= _tolerance()]
    if len(close) < ROUTINE_MIN_DAYS or len(close) < ROUTINE_MIN_SHARE * of_days:
        return None
    departure = statistics.median(_minutes(left.timetz()) for left, _ in close)
    backs = [
        _minutes(back.timetz()) + 1440 * (back.date() - left.date()).days for left, back in close if back
    ]
    arrival = statistics.median(backs) if backs else None
    return Usual(
        departure=_time(departure),
        arrival=_time(arrival) if arrival is not None else None,
        days=len(close),
        of_days=of_days,
    )


def learn_routine(
    away: list[tuple[datetime, datetime | None]],
    days: list[date],
    is_workday: Callable[[date], bool],
    tz: tzinfo,
) -> Routine:
    """The usual departure and return for workdays and other days.

    For every day in `days` the first absence that started that day (local time) counts.
    A routine needs at least ROUTINE_MIN_DAYS such days close to the usual time (within
    ROUTINE_TOLERANCE of the median), and they must be at least ROUTINE_MIN_SHARE of all the
    days of that kind."""
    first: dict[date, tuple[datetime, datetime | None]] = {}
    for left, back in away:
        local = left.astimezone(tz)
        day = local.date()
        if day in days and day not in first:
            first[day] = (local, back.astimezone(tz) if back else None)
    workdays = [day for day in days if is_workday(day)]
    others = [day for day in days if not is_workday(day)]
    return Routine(
        workday=_usual([first[day] for day in workdays if day in first], len(workdays)),
        other=_usual([first[day] for day in others if day in first], len(others)),
    )


def next_trip(routine: Routine, now: datetime, workday: bool, lead: timedelta) -> Trip | None:
    """Today's usual departure when it is at most `lead` ahead (local `now`), else None."""
    usual = routine.workday if workday else routine.other
    if usual is None:
        return None
    departure = datetime.combine(now.date(), usual.departure, now.tzinfo)
    if not now < departure <= now + lead:
        return None
    arrival = None
    if usual.arrival is not None:
        arrival = datetime.combine(now.date(), usual.arrival, now.tzinfo)
        if arrival <= departure:
            arrival += timedelta(days=1)
    return Trip(departure, arrival)


def _minutes(value: time) -> float:
    return value.hour * 60 + value.minute + value.second / 60


def _tolerance() -> float:
    return ROUTINE_TOLERANCE.total_seconds() / 60


def _time(minutes: float) -> time:
    minutes = round(minutes) % 1440
    return time(minutes // 60, minutes % 60)
