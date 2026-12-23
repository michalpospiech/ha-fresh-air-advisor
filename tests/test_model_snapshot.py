"""Snapshot of the model's exact numbers over a grid of situations.

The other model tests check behaviour ("humid winter air -> high need"). These pin the
exact output, so an unintended change in a formula, a threshold or a constant shows up
as a diff. They are what makes the mutation tests (mutmut) meaningful.

After an intended change of the model, review the diff and update the snapshot:

    pytest tests/test_model_snapshot.py --snapshot-update
"""

from __future__ import annotations

import json
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta

import pytest
from syrupy.assertion import SnapshotAssertion
from syrupy.extensions.amber import AmberSnapshotExtension

from custom_components.fresh_air_advisor.learning import Learned, RoomRuntime
from custom_components.fresh_air_advisor.physics import (
    RoomInput,
    Settings,
    _scale,
    absolute_humidity,
    base_duration_minutes,
    dew_point,
    evaluate,
    fit_time_constant,
    relative_humidity,
    surface_relative_humidity,
    surface_temperature,
    time_to_reach_fraction,
)

T0 = datetime(2026, 1, 15, 8, 0, tzinfo=UTC)


@pytest.fixture
def snapshot(snapshot: SnapshotAssertion) -> SnapshotAssertion:
    """Plain syrupy snapshots in tests/__snapshots__ (whatever pytest-homeassistant-custom-component sets)."""
    return snapshot.use_extension(AmberSnapshotExtension)


# (name, t_in, rh_in, t_out, rh_out, heating)
CLIMATES = [
    ("winter humid", 21.0, 68.0, -2.0, 85.0, True),
    ("winter very humid", 20.0, 75.0, 0.0, 90.0, True),
    ("winter at high limit", 21.0, 60.0, 2.0, 80.0, True),
    ("winter at target", 21.0, 50.0, 2.0, 80.0, True),
    ("winter mild mould", 19.0, 58.0, -10.0, 80.0, True),
    ("winter dry", 22.0, 30.0, -5.0, 70.0, True),
    ("winter cold room", 16.0, 65.0, 5.0, 95.0, True),
    ("autumn humid outside", 20.0, 65.0, 15.0, 95.0, False),
    ("spring", 21.0, 55.0, 12.0, 60.0, False),
    ("summer hot", 28.0, 45.0, 18.0, 60.0, False),
    ("summer hot humid outside", 27.0, 55.0, 22.0, 92.0, False),
    ("summer at comfort", 25.9, 50.0, 20.0, 50.0, False),
    ("summer warmer outside", 26.0, 50.0, 30.0, 40.0, False),
    ("tropical", 30.0, 70.0, 26.0, 75.0, False),
]

# (name, occupied minutes since airing, co2)
AIR = [
    ("fresh", 0.0, None),
    ("half interval", 120.0, None),
    ("stale threshold", 210.0, None),
    ("at interval", 240.0, None),
    ("long", 360.0, None),
    ("twice interval", 480.0, None),
    ("co2 good", 600.0, 800.0),
    ("co2 half", 0.0, 1100.0),
    ("co2 bad", 0.0, 1400.0),
    ("co2 very bad", 0.0, 2000.0),
]

SETTINGS = [
    ("default", Settings()),
    (
        "tight",
        Settings(rh_target=45.0, rh_high=55.0, rh_low=40.0, vent_interval_min=120.0, max_temp_drop=1.0),
    ),
    ("no cooling, long", Settings(cooling_enabled=False, max_duration=30.0, max_duration_heating=15.0)),
    ("learned", Settings(tau_humidity=12.0, tau_temperature=25.0, mould_f_rsi=0.6, comfort_max=24.0)),
]


def _cases():
    for climate in CLIMATES:
        name, t_in, rh_in, t_out, rh_out, heating = climate
        for air_name, occupied, co2 in AIR:
            room = RoomInput(t_in, rh_in, t_out, rh_out, heating, occupied, co2)
            yield f"{name} / {air_name}", room, SETTINGS[0][1]
        for settings_name, settings in SETTINGS[1:]:
            room = RoomInput(t_in, rh_in, t_out, rh_out, heating, 180.0)
            yield f"{name} / {settings_name}", room, settings
            # the same climate when heating is on/off swaps the duration limits
            yield (
                f"{name} / {settings_name} / heating {not heating}",
                replace(room, heating=not heating),
                settings,
            )


def test_evaluate(snapshot: SnapshotAssertion) -> None:
    results = {name: asdict(evaluate(room, settings)) for name, room, settings in _cases()}
    assert results == snapshot


# Situations close to a threshold of the model: (t_in, rh_in, t_out, rh_out, heating, occupied, settings)
EDGES = {
    "outside almost as humid": (20.0, 70.0, 18.0, 75.0, True, 0.0, Settings()),
    "outside a bit drier": (20.0, 70.0, 16.0, 80.0, True, 0.0, Settings()),
    "humidity with decimals": (21.0, 61.7, 0.0, 80.0, True, 100.0, Settings()),
    "humidity score with decimals": (21.0, 57.3, 0.0, 80.0, True, 0.0, Settings()),
    "good insulation": (21.0, 68.0, -2.0, 85.0, True, 0.0, Settings(mould_f_rsi=0.95)),
    "humidity score just above 40": (21.0, 55.8, 12.0, 60.0, True, 0.0, Settings(mould_f_rsi=0.95)),
    "cooling score just above 30": (25.92, 50.0, 20.0, 50.0, False, 0.0, Settings()),
    "good insulation, mild": (21.0, 64.0, 5.0, 80.0, True, 0.0, Settings(mould_f_rsi=0.95)),
    "only mould": (19.0, 55.0, -10.0, 80.0, True, 0.0, Settings(mould_f_rsi=0.5, rh_target=56.0)),
    "mould with little humidity": (
        21.0,
        55.0,
        10.0,
        90.0,
        False,
        0.0,
        Settings(mould_f_rsi=0.3, tau_humidity=30.0),
    ),
    "at low limit": (21.0, 35.0, 0.0, 80.0, True, 0.0, Settings()),
    "dry, same temperature": (22.0, 30.0, 22.0, 30.0, True, 0.0, Settings()),
    "dry, warmer outside": (22.0, 30.0, 24.0, 30.0, False, 0.0, Settings()),
    "half a degree warmer inside": (21.0, 50.0, 20.5, 60.0, True, 0.0, Settings()),
    "two degrees cooler outside": (28.0, 45.0, 26.0, 50.0, False, 0.0, Settings()),
    "one degree cooler outside": (28.0, 45.0, 27.0, 50.0, False, 0.0, Settings()),
    "two and a half degrees cooler outside": (28.0, 45.0, 25.5, 50.0, False, 0.0, Settings()),
    "hot, outside more humid but dry": (28.0, 40.0, 22.0, 70.0, False, 0.0, Settings()),
    "hot, outside at 80 %": (28.0, 40.0, 24.0, 80.0, False, 0.0, Settings()),
    "hot, outside at 80.5 %": (28.0, 40.0, 24.0, 80.5, False, 0.0, Settings()),
    "co2 limits equal": (21.0, 50.0, 10.0, 70.0, False, 0.0, Settings(co2_good=1000.0, co2_bad=1000.0)),
    "interval zero": (21.0, 50.0, 10.0, 70.0, False, 10.0, Settings(vent_interval_min=0.0)),
}


def test_evaluate_edges(snapshot: SnapshotAssertion) -> None:
    results = {}
    for name, (t_in, rh_in, t_out, rh_out, heating, occupied, settings) in EDGES.items():
        co2 = 1000.0 if "co2" in name else None
        results[name] = asdict(
            evaluate(RoomInput(t_in, rh_in, t_out, rh_out, heating, occupied, co2), settings)
        )
    assert results == snapshot


def test_scale() -> None:
    assert _scale(5.0, 0.0, 10.0) == 50.0
    assert (_scale(-1.0, 0.0, 10.0), _scale(11.0, 0.0, 10.0)) == (0.0, 100.0)
    assert (_scale(5.0, 5.0, 5.0), _scale(4.9, 5.0, 5.0)) == (100.0, 0.0)
    assert (_scale(4.0, 5.0, 4.0), _scale(3.9, 5.0, 4.0)) == (100.0, 0.0)


def test_helpers(snapshot: SnapshotAssertion) -> None:
    temps = [-25.0, -10.0, -5.0, -2.5, 0.0, 2.5, 5.0, 7.5, 10.0, 15.0, 17.5, 20.0, 22.5, 25.0, 30.0]
    results = {
        "base_duration": {t: round(base_duration_minutes(t), 4) for t in temps},
        "absolute_humidity": {
            f"{t}/{rh}": round(absolute_humidity(t, rh), 4) for t in temps for rh in (40, 80)
        },
        "relative_humidity": {
            f"{t}/{ah}": round(relative_humidity(t, ah), 4) for t in temps for ah in (2.0, 8.0)
        },
        "dew_point": {f"{t}/{rh}": round(dew_point(t, rh), 4) for t in temps for rh in (0, 0.5, 30, 90)},
        "surface_temperature": {t: round(surface_temperature(21.0, t, 0.7), 4) for t in temps},
        "surface_rh": {t: round(surface_relative_humidity(21.0, 55.0, t, 0.7), 4) for t in temps},
        "time_to_reach": {
            f: round(time_to_reach_fraction(10.0, f), 4) for f in (-0.5, 0.0, 0.1, 0.5, 0.9, 0.99, 1.0, 1.5)
        },
        "fit": {
            f"{start}/{end}/{asym}/{minutes}": fit_time_constant(start, end, asym, minutes)
            for start, end, asym, minutes in [
                (10.0, 6.0, 4.0, 5.0),
                (10.0, 9.9, 4.0, 5.0),
                (10.0, 4.1, 4.0, 5.0),
                (10.0, 6.0, 4.0, 0.0),
                (10.0, 6.0, 4.0, 0.5),
                (100.0, 3.0, 0.0, 5.0),
                (100.0, 97.0, 0.0, 5.0),
                (100.0, 3.5, 0.0, 5.0),
                (100.0, 96.5, 0.0, 5.0),
                (10.0, 6.0, 4.0, -1.0),
                (4.0, 4.0, 4.0, 5.0),
                (21.0, 19.0, 0.0, 10.0),
                (4.0, 6.0, 10.0, 5.0),
            ]
        },
    }
    assert json.loads(json.dumps(results)) == snapshot


# ---- learning ---------------------------------------------------------------


def _session(
    minutes: float,
    *,
    t_in: float = 21.0,
    ah_in: float = 10.0,
    t_out: float = 0.0,
    ah_out: float = 4.0,
    t_end: float = 19.0,
    ah_end: float = 6.0,
    learnable: bool = True,
    samples: int = 0,
    recommended: float = 8.0,
) -> dict:
    rt = RoomRuntime(occupied_minutes=200.0)
    rt.learned.samples_humidity = samples
    rt.learned.samples_temperature = samples
    rt.window_opened(T0, t_in, ah_in, t_out, ah_out, learnable=learnable)
    rt.observe_session(T0 + timedelta(minutes=minutes / 2), (t_in + t_end) / 2, (ah_in + ah_end) / 2)
    fraction = rt.window_closed(T0 + timedelta(minutes=minutes), recommended)
    still_waiting = rt.observe_session(T0 + timedelta(minutes=minutes + 4.9), t_end, ah_end)
    event = rt.observe_session(T0 + timedelta(minutes=minutes + 5), t_end + 0.5, ah_end + 0.3)
    return {
        "fraction": fraction,
        "waiting": still_waiting,
        "event": event,
        "runtime": rt.as_dict(),
        "session_left": rt.session is not None,
    }


def test_learning_sessions(snapshot: SnapshotAssertion) -> None:
    results = {
        "typical": _session(10.0),
        "second sample": _session(10.0, samples=1),
        "settled": _session(10.0, samples=10),
        "restarted": _session(10.0, learnable=False),
        "too short": _session(2.9),
        "just long enough": _session(3.0),
        "too long": _session(61.0),
        "just short enough": _session(60.0),
        "not counted": _session(0.9),
        "small humidity difference": _session(10.0, ah_out=9.5, ah_end=9.8),
        "small temperature difference": _session(10.0, t_out=17.0, t_end=20.0),
        "temperature threshold": _session(10.0, t_out=16.0, t_end=18.0),
        "humidity threshold": _session(10.0, ah_out=9.0, ah_end=9.4),
        "no change": _session(10.0, t_end=21.0, ah_end=10.0),
        "fast exchange clamped": _session(30.0, t_end=0.2, ah_end=4.01),
        "slow exchange": _session(30.0, t_end=20.5, ah_end=9.0),
        "long recommended": _session(10.0, recommended=40.0),
        "zero recommended": _session(10.0, recommended=0.0),
        "one minute, zero recommended": _session(1.0, recommended=0.0),
        "odd numbers": _session(10.37, t_in=21.234, ah_in=10.1234, t_out=-1.234, t_end=18.777, ah_end=6.4321),
        "warm outside": _session(10.0, t_out=25.0, t_end=22.0, ah_out=12.0, ah_end=11.0),
    }
    assert results == snapshot


def test_learning_keeps_the_last_events() -> None:
    rt = RoomRuntime()
    for i in range(25):
        start = T0 + timedelta(hours=i)
        rt.window_opened(start, 21.0, 10.0, 0.0, 4.0)
        rt.observe_session(start + timedelta(minutes=5), 19.0, 6.0)
        rt.window_closed(start + timedelta(minutes=10), 8.0)
        assert rt.observe_session(start + timedelta(minutes=15), 19.0, 6.0) is not None
    assert len(rt.learned.events) == 20
    assert rt.learned.events[0]["at"] == (T0 + timedelta(hours=5, minutes=10)).isoformat()
    assert rt.learned.samples_humidity == 25
    assert len(rt.learned.as_dict()["events"]) == 20


def test_closing_twice_or_without_session() -> None:
    rt = RoomRuntime()
    assert rt.window_closed(T0, 8.0) == 0.0
    assert rt.observe_session(T0, 20.0, 8.0) is None
    rt.window_opened(T0, 21.0, 10.0, 0.0, 4.0)
    assert rt.observe_session(T0 + timedelta(minutes=1), 20.0, 8.0) is None
    assert rt.window_closed(T0 + timedelta(minutes=10), 8.0) == 1.0
    assert rt.window_closed(T0 + timedelta(minutes=12), 8.0) == 0.0
    assert rt.airings_today == 1
    assert rt.session is not None
    assert rt.session.open_minutes == 10.0
    assert rt.observe_session(T0 + timedelta(minutes=14), None, None) is None
    assert rt.observe_session(T0 + timedelta(minutes=14), 15.0, None) is None
    assert rt.observe_session(T0 + timedelta(minutes=14), None, 2.0) is None
    assert (rt.session.t_min, rt.session.ah_min) == (20.0, 8.0)


def _ticks(steps: list[tuple[float, bool, bool, float | None]], t_in: float | None = 21.0) -> dict:
    rt = RoomRuntime()
    now = T0
    rates = []
    for minutes, occupied, window_open, ah in steps:
        now += timedelta(minutes=minutes)
        rt.tick(now, minutes, occupied, window_open, None if ah is None else t_in, ah)
        rates.append(rt.learned.moisture_rate)
    return {
        "occupied": rt.occupied_minutes,
        "airing_today": rt.airing_minutes_today,
        "history": len(rt.history),
        "rates": rates,
    }


def test_ticks_and_moisture_rate(snapshot: SnapshotAssertion) -> None:
    results = {
        "rising": _ticks([(10.0, True, False, 8.0 + i * 0.1) for i in range(10)]),
        "exactly half an hour": _ticks(
            [(30.0, True, False, 8.0), (30.0, True, False, 8.5), (30.0, True, False, 9.0)]
        ),
        "just under half an hour": _ticks([(1.0, True, False, 8.0), (29.0, True, False, 9.0)]),
        "falling": _ticks([(30.0, True, False, 9.0), (30.0, True, False, 8.0)]),
        "flat": _ticks([(30.0, True, False, 9.0), (30.0, True, False, 9.0)]),
        "spike": _ticks([(30.0, True, False, 8.0), (30.0, True, False, 10.0)]),
        "at limit": _ticks([(30.0, True, False, 8.0), (60.0, True, False, 11.0)]),
        "smoothed": _ticks([(30.0, True, False, 8.0), (60.0, True, False, 9.0), (60.0, True, False, 11.0)]),
        "empty room": _ticks([(30.0, False, False, 8.0), (30.0, False, False, 9.0)]),
        "window open": _ticks([(30.0, True, True, 8.0), (30.0, True, True, 9.0), (5.0, False, True, None)]),
        "interrupted": _ticks([(30.0, True, False, 8.0), (30.0, True, True, 9.0), (30.0, True, False, 9.5)]),
        "no sensor": _ticks([(30.0, True, False, None), (30.0, True, False, None)]),
        "no temperature": _ticks([(30.0, True, False, 8.0)], t_in=None),
    }
    assert results == snapshot


def _detect(points: list[tuple[float, float, float]], t_out: float = 0.0, cooldown: bool = False) -> dict:
    rt = RoomRuntime(occupied_minutes=100.0)
    for minute, t_in, ah in points:
        rt.history.append((T0 + timedelta(minutes=minute), t_in, ah))
    now = T0 + timedelta(minutes=points[-1][0]) if points else T0
    if cooldown:
        rt._auto_detect_cooldown = now + timedelta(seconds=1)
    detected = rt.detect_airing(now, t_out, 6.0)
    again = rt.detect_airing(now + timedelta(minutes=44), t_out)
    later = rt.detect_airing(now + timedelta(minutes=45), t_out)
    return {
        "detected": detected,
        "again": again,
        "later": later,
        "runtime": rt.as_dict(),
    }


def test_detect_airing(snapshot: SnapshotAssertion) -> None:
    drop = [(0.0, 21.0, 9.0), (5.0, 20.5, 8.6), (10.0, 20.0, 8.3)]
    results = {
        "drop": _detect(drop),
        "no history": _detect([]),
        "one point": _detect([(0.0, 21.0, 9.0)]),
        "warm outside": _detect(drop, t_out=17.5),
        "three degrees colder outside": _detect(drop, t_out=17.0),
        "three and a half degrees colder outside": _detect(drop, t_out=16.5),
        "small temperature drop": _detect([(0.0, 21.0, 9.0), (10.0, 20.1, 8.0)]),
        "temperature drop at limit": _detect([(0.0, 21.0, 9.0), (10.0, 20.0, 8.0)]),
        "small humidity drop": _detect([(0.0, 21.0, 9.0), (10.0, 19.0, 8.5)]),
        "humidity drop at limit": _detect([(0.0, 21.0, 9.0), (10.0, 19.0, 8.4)]),
        "old drop": _detect([(0.0, 23.0, 11.0), (14.0, 21.0, 9.0), (30.0, 20.5, 8.8)]),
        "drop at horizon": _detect([(0.0, 23.0, 11.0), (15.0, 20.0, 8.0)]),
        "cooldown": _detect(drop, cooldown=True),
        # humidity alone (#28): a thermometer far from the window barely cools down
        "humidity only at limit": _detect([(0.0, 21.0, 9.0), (10.0, 20.9, 7.5)]),
        "humidity only below limit": _detect([(0.0, 21.0, 9.0), (10.0, 20.9, 7.51)]),
        "humidity only, warm outside": _detect([(0.0, 21.0, 9.0), (10.0, 20.9, 7.0)], t_out=18.0),
    }
    assert results == snapshot


# ---- persistence -------------------------------------------------------------


def _full_runtime() -> RoomRuntime:
    return RoomRuntime(
        last_vented=T0,
        occupied_minutes=123.5,
        snooze_until=T0 + timedelta(hours=1),
        last_notified=T0 + timedelta(hours=2),
        day="2026-01-15",
        airing_minutes_today=17.5,
        airings_today=3,
        last_airing_minutes=8.2,
        learned=Learned(
            tau_humidity=7.5,
            tau_temperature=45.0,
            samples_humidity=4,
            samples_temperature=3,
            moisture_rate=0.4,
            events=[{"at": "x", "minutes": 5.0}],
            last_airing={"at": "y", "minutes": 6.0, "humidity": "learned", "temperature": "unclear"},
        ),
    )


def test_persistence_round_trip(snapshot: SnapshotAssertion) -> None:
    stored = json.loads(json.dumps(_full_runtime().as_dict()))
    assert stored == snapshot
    restored = RoomRuntime.from_dict(stored)
    assert restored.as_dict() == stored
    assert restored.last_vented == T0
    assert isinstance(restored.occupied_minutes, float)
    assert isinstance(restored.airings_today, int)


def test_persistence_defaults() -> None:
    empty = RoomRuntime().as_dict()
    assert RoomRuntime.from_dict(None).as_dict() == empty
    assert RoomRuntime.from_dict({}).as_dict() == empty
    assert RoomRuntime.from_dict({"day": "2026-01-15"}).as_dict() == empty | {"day": "2026-01-15"}
    assert RoomRuntime.from_dict({"learned": {"samples_humidity": 2}}).learned == Learned(samples_humidity=2)
    assert Learned.from_dict({"moisture_rate": 0.3}) == Learned(moisture_rate=0.3)
    assert Learned.from_dict(None) == Learned()
    # older storage wrote numbers as strings or ints
    restored = RoomRuntime.from_dict(
        {"occupied_minutes": "12", "airings_today": "2", "airing_minutes_today": 3}
    )
    assert (restored.occupied_minutes, restored.airings_today, restored.airing_minutes_today) == (
        12.0,
        2,
        3.0,
    )
    assert type(restored.airing_minutes_today) is float


def test_learned_events_are_copied() -> None:
    events = [{"at": "x"}]
    learned = Learned.from_dict({"events": events})
    learned.events.append({"at": "y"})
    assert events == [{"at": "x"}]


def test_bookkeeping() -> None:
    rt = RoomRuntime(occupied_minutes=100.0)
    rt.mark_vented(T0, 0.49)
    assert (rt.occupied_minutes, rt.last_vented) == (51.0, None)
    rt.mark_vented(T0, 0.5)
    assert (rt.occupied_minutes, rt.last_vented) == (25.5, T0)
    rt.mark_vented(T0 + timedelta(hours=1), 2.0)
    assert (rt.occupied_minutes, rt.last_vented) == (0.0, T0 + timedelta(hours=1))
    rt.occupied_minutes = 10.0
    rt.mark_vented(T0, -1.0)
    assert (rt.occupied_minutes, rt.last_vented) == (10.0, T0 + timedelta(hours=1))

    rt.roll_day("2026-01-15")
    rt.count_airing(4.26, add_minutes=True)
    rt.count_airing(3.0, add_minutes=True)
    rt.count_airing(3.14159, add_minutes=False)
    assert (rt.airings_today, rt.airing_minutes_today, rt.last_airing_minutes) == (3, 7.26, 3.1)
    rt.roll_day("2026-01-15")
    assert rt.airings_today == 3
    rt.roll_day("2026-01-16")
    assert (rt.day, rt.airings_today, rt.airing_minutes_today) == ("2026-01-16", 0, 0.0)


def test_airing_restarts_the_moisture_rate() -> None:
    rt = RoomRuntime()
    rt.tick(T0, 1.0, True, False, 21.0, 8.0)
    rt.mark_vented(T0 + timedelta(minutes=1))
    rt.tick(T0 + timedelta(minutes=2), 1.0, True, False, 21.0, 9.0)
    rt.tick(T0 + timedelta(minutes=32), 30.0, True, False, 21.0, 9.5)
    assert rt.learned.moisture_rate == 1.0


def test_detect_airing_cooldown_and_estimate() -> None:
    rt = RoomRuntime(occupied_minutes=100.0)
    for minute, t_in, ah in [(0.0, 21.0, 9.0), (10.0, 20.0, 8.0)]:
        rt.history.append((T0 + timedelta(minutes=minute), t_in, ah))
    now = T0 + timedelta(minutes=10)
    assert rt.detect_airing(now, 0.0)
    assert (rt.airings_today, rt.airing_minutes_today, rt.last_vented) == (1, 5.0, now)
    for minute, t_in, ah in [(53.0, 21.0, 9.0), (55.0, 20.0, 8.0)]:
        rt.history.append((now + timedelta(minutes=minute - 10), t_in, ah))
    assert not rt.detect_airing(now + timedelta(minutes=44, seconds=59), 0.0)
    assert rt.detect_airing(now + timedelta(minutes=45), 0.0)
    assert rt.airings_today == 2
