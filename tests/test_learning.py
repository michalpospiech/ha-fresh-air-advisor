"""Learning tests."""

import math
from datetime import datetime, timedelta

import pytest

from custom_components.fresh_air_advisor.learning import RoomRuntime
from custom_components.fresh_air_advisor.physics import absolute_humidity

T0 = datetime(2026, 12, 3, 12, 0)


def _simulate(rt: RoomRuntime, tau_h: float, tau_t: float, minutes: int, start: datetime) -> None:
    t_in, rh_in, t_out, rh_out = 22.0, 60.0, -2.0, 90.0
    ah_in, ah_out = absolute_humidity(t_in, rh_in), absolute_humidity(t_out, rh_out)
    rt.window_opened(start, t_in, ah_in, t_out, ah_out)
    for m in range(1, minutes + 1):
        now = start + timedelta(minutes=m)
        ah = ah_out + (ah_in - ah_out) * math.exp(-m / tau_h)
        t = t_out + (t_in - t_out) * math.exp(-m / tau_t)
        assert rt.observe_session(now, t, ah) is None
    closed = start + timedelta(minutes=minutes)
    rt.window_closed(closed, 5)
    # after closing the room recovers; minimum stays recorded
    event = None
    for m in range(1, 7):
        event = rt.observe_session(closed + timedelta(minutes=m), t_in - 0.5, ah_in * 0.8) or event
    assert event is not None


def test_learns_time_constants() -> None:
    rt = RoomRuntime()
    for i in range(8):
        _simulate(rt, tau_h=4.0, tau_t=80.0, minutes=5, start=T0 + timedelta(hours=i))
    assert rt.learned.tau_humidity == pytest.approx(4.0, rel=0.1)
    assert rt.learned.tau_temperature == pytest.approx(80.0, rel=0.1)
    assert rt.learned.samples_humidity == 8
    assert rt.last_vented is not None


def test_short_opening_is_partial() -> None:
    rt = RoomRuntime(occupied_minutes=200)
    rt.window_opened(T0, 22, 10, 0, 4)
    rt.window_closed(T0 + timedelta(minutes=2.5), recommended_minutes=10)
    assert 100 < rt.occupied_minutes < 200
    assert rt.last_vented is None


def test_occupied_counter_and_persistence() -> None:
    rt = RoomRuntime()
    rt.tick(T0, 30, occupied=True, window_open=False, t_in=22, ah_in=9)
    rt.tick(T0, 30, occupied=False, window_open=False, t_in=22, ah_in=9)
    assert rt.occupied_minutes == 30
    restored = RoomRuntime.from_dict(rt.as_dict())
    assert restored.occupied_minutes == 30


def test_auto_detect_airing() -> None:
    rt = RoomRuntime(occupied_minutes=300)
    for m, (t, ah) in enumerate([(22.0, 9.0), (21.8, 8.9), (21.0, 8.2), (20.6, 8.0)]):
        rt.tick(T0 + timedelta(minutes=m * 3), 3, True, False, t, ah)
    assert rt.detect_airing(T0 + timedelta(minutes=9), t_out=0.0)
    assert rt.occupied_minutes == 0
    assert not rt.detect_airing(T0 + timedelta(minutes=10), t_out=0.0)


def test_auto_detect_airing_by_humidity_alone() -> None:
    """#28: 60 % -> 52 % at 22 °C in minutes, the thermometer far from the window cools by 0.4 °C."""
    rt = RoomRuntime(occupied_minutes=9088)
    for m, (t, ah) in enumerate([(22.6, 12.03), (22.5, 11.4), (22.3, 10.6), (22.2, 10.13)]):
        rt.tick(T0 + timedelta(minutes=m * 2), 2, True, False, t, ah)
    assert rt.detect_airing(T0 + timedelta(minutes=6), t_out=4.2)
    assert rt.occupied_minutes == 0 and rt.airings_today == 1


def test_moisture_rate() -> None:
    rt = RoomRuntime()
    for m in range(0, 121, 5):
        rt.tick(T0 + timedelta(minutes=m), 5, True, False, 22.0, 8.0 + m / 60 * 0.4)
    assert rt.learned.moisture_rate == pytest.approx(0.4, rel=0.05)


def test_daily_statistics() -> None:
    rt = RoomRuntime()
    rt.roll_day("2026-12-03")
    rt.window_opened(T0, 22, 10, 0, 4)
    for m in range(1, 7):
        rt.tick(T0 + timedelta(minutes=m), 1, True, True, 21.5, 9)
    rt.window_closed(T0 + timedelta(minutes=6), recommended_minutes=5)
    assert rt.airings_today == 1
    assert rt.airing_minutes_today == pytest.approx(6)
    assert rt.last_airing_minutes == pytest.approx(6)
    restored = RoomRuntime.from_dict(rt.as_dict())
    assert restored.airings_today == 1 and restored.day == "2026-12-03"
    restored.roll_day("2026-12-04")
    assert restored.airings_today == 0 and restored.airing_minutes_today == 0


def test_min_open_threshold() -> None:
    rt = RoomRuntime(occupied_minutes=100)
    rt.window_opened(T0, 22, 10, 0, 4)
    assert rt.window_closed(T0 + timedelta(seconds=90), recommended_minutes=5, min_open=2) == 0
    assert rt.airings_today == 0 and rt.occupied_minutes == 100
    rt.window_opened(T0, 22, 10, 0, 4)
    assert rt.window_closed(T0 + timedelta(seconds=90), recommended_minutes=5, min_open=1) > 0
    assert rt.airings_today == 1 and rt.occupied_minutes < 100


def _finish(rt: RoomRuntime, closed: datetime) -> None:
    for m in range(1, 7):
        rt.observe_session(closed + timedelta(minutes=m), 21.0, 7.0)


def test_learning_outcome_is_recorded() -> None:
    rt = RoomRuntime()
    _simulate(rt, tau_h=4.0, tau_t=80.0, minutes=5, start=T0)
    assert rt.learned.last_airing["humidity"] == "learned"
    assert rt.learned.last_airing["temperature"] == "learned"

    rt.window_opened(T0 + timedelta(hours=1), 22, 10, 0, 4)
    rt.window_closed(T0 + timedelta(hours=1, minutes=2), 5)
    _finish(rt, T0 + timedelta(hours=1, minutes=2))
    assert rt.learned.last_airing["humidity"] == "too_short"

    rt.window_opened(T0 + timedelta(hours=2), 22, 10, 0, 4, learnable=False)
    rt.window_closed(T0 + timedelta(hours=2, minutes=6), 5)
    _finish(rt, T0 + timedelta(hours=2, minutes=6))
    assert rt.learned.last_airing["temperature"] == "restarted"

    # summer: outside as warm and humid as inside
    rt.window_opened(T0 + timedelta(hours=3), 22, 10, 21, 9.6)
    rt.window_closed(T0 + timedelta(hours=3, minutes=6), 5)
    _finish(rt, T0 + timedelta(hours=3, minutes=6))
    assert rt.learned.last_airing == rt.learned.last_airing | {
        "humidity": "small_difference",
        "temperature": "small_difference",
    }
    assert RoomRuntime.from_dict(rt.as_dict()).learned.last_airing == rt.learned.last_airing
    assert rt.learned.samples_humidity == 1


def test_shared_airings_overlapping_count_once() -> None:
    from datetime import UTC

    t0 = datetime(2026, 12, 4, 8, 0, tzinfo=UTC)
    rt = RoomRuntime()
    rt.count_shared_airing(t0, t0 + timedelta(minutes=10))
    # a second room was open 2-12 min: the same airing, two more minutes
    rt.count_shared_airing(t0 + timedelta(minutes=2), t0 + timedelta(minutes=12))
    # a third one inside it: nothing new
    rt.count_shared_airing(t0 + timedelta(minutes=3), t0 + timedelta(minutes=5))
    # touching the end still counts as the same airing
    rt.count_shared_airing(t0 + timedelta(minutes=12), t0 + timedelta(minutes=13))
    assert (rt.airings_today, rt.airing_minutes_today, rt.last_airing_minutes) == (1, 13.0, 13.0)
    # later, separately
    rt.count_shared_airing(t0 + timedelta(minutes=14), t0 + timedelta(minutes=20))
    assert (rt.airings_today, rt.airing_minutes_today, rt.last_airing_minutes) == (2, 19.0, 6.0)
