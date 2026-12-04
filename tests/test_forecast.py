"""Waiting for better weather (forecast.plan)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.fresh_air_advisor.forecast import (
    WAIT_COOLER,
    WAIT_DRIER,
    WAIT_RAIN,
    WAIT_WARMER,
    ForecastHour,
    Wait,
    is_rainy,
    plan,
)
from custom_components.fresh_air_advisor.physics import absolute_humidity

NOW = datetime(2026, 1, 15, 10, 20, tzinfo=UTC)
HOUR0 = datetime(2026, 1, 15, 10, 0, tzinfo=UTC)


def _hours(*values: tuple[float | None, float | None, bool]) -> list[ForecastHour]:
    """Hourly forecast from 10:00: (temperature, humidity, rain)."""
    return [ForecastHour(HOUR0 + timedelta(hours=i), t, rh, rain) for i, (t, rh, rain) in enumerate(values)]


def _plan(hours: list[ForecastHour], **kwargs) -> Wait | None:
    args = {
        "deadline": NOW + timedelta(hours=3),
        "raining_now": False,
        "drying": True,
        "heating": False,
        "cooling": False,
    } | kwargs
    return plan(hours, NOW, **args)


def _rh_for(t: float, ah: float) -> float:
    """Relative humidity that gives absolute humidity `ah` at temperature `t`."""
    return ah / absolute_humidity(t, 100.0) * 100.0


@pytest.mark.parametrize(
    ("condition", "probability", "amount", "rainy"),
    [
        ("rainy", None, None, True),
        ("pouring", 0, 0, True),
        ("lightning-rainy", None, None, True),
        ("snowy-rainy", None, None, True),
        ("hail", None, None, True),
        ("snowy", None, None, False),
        ("cloudy", 49.9, 0.49, False),
        ("cloudy", 50, None, True),
        ("cloudy", None, 0.5, True),
        (None, None, None, False),
    ],
)
def test_is_rainy(condition, probability, amount, rainy) -> None:
    assert is_rainy(condition, probability, amount) is rainy


def test_waits_for_drier_air() -> None:
    hours = _hours((5, _rh_for(5, 6.0), False), (5, _rh_for(5, 5.5), False), (5, _rh_for(5, 4.5), False))
    wait = _plan(hours)
    assert wait == Wait(HOUR0 + timedelta(hours=2), WAIT_DRIER, -1.5, 0.0)


def test_small_or_late_improvement_does_not_wait() -> None:
    # 0.9 g/m³ is not enough
    assert _plan(_hours((5, _rh_for(5, 6.0), False), (5, _rh_for(5, 5.1), False))) is None
    # 1.15 g/m³ in 1:40 h: the waiting costs 0.17, benefit 0.98
    assert (
        _plan(_hours((5, _rh_for(5, 6.0), False), (5, _rh_for(5, 6.0), False), (5, _rh_for(5, 4.85), False)))
        is None
    )
    # 1.2 g/m³ in 1:40 h is
    assert _plan(
        _hours((5, _rh_for(5, 6.0), False), (5, _rh_for(5, 6.0), False), (5, _rh_for(5, 4.8), False))
    )


def test_picks_the_best_hour_and_respects_the_deadline() -> None:
    hours = _hours(
        (5, _rh_for(5, 6.0), False),
        (5, _rh_for(5, 4.5), False),  # 1.5 g/m³ after 40 min
        (5, _rh_for(5, 4.3), False),  # 1.7 g/m³ after 1:40 h: 1.53 > 1.43
        (5, _rh_for(5, 2.0), False),  # 4 g/m³ but after the deadline
    )
    assert _plan(hours, deadline=HOUR0 + timedelta(hours=3)).until == HOUR0 + timedelta(hours=2)
    assert _plan(hours, deadline=HOUR0 + timedelta(hours=3, minutes=1)).until == HOUR0 + timedelta(hours=3)
    assert _plan(hours, deadline=HOUR0 + timedelta(hours=2)).until == HOUR0 + timedelta(hours=1)


def test_drier_air_only_when_drying_is_needed() -> None:
    hours = _hours((5, _rh_for(5, 6.0), False), (5, _rh_for(5, 4.0), False))
    assert _plan(hours, drying=False) is None


def test_waits_for_warmer_air_while_heating() -> None:
    hours = _hours((0, 80, False), (2, 75, False), (4, 70, False))
    wait = _plan(hours, drying=False, heating=True)
    assert wait is not None
    assert (wait.until, wait.reason, wait.t_change) == (HOUR0 + timedelta(hours=2), WAIT_WARMER, 4.0)
    assert _plan(_hours((0, 80, False), (2.9, 80, False)), drying=False, heating=True) is None
    assert _plan(hours, drying=False, heating=False) is None


def test_warmer_air_must_not_be_much_more_humid_when_drying() -> None:
    base = absolute_humidity(0, 80)
    humid = _hours((0, 80, False), (4, _rh_for(4, base + 0.4), False))
    assert _plan(humid, heating=True) is None
    assert _plan(humid, heating=True, drying=False).reason == WAIT_WARMER
    similar = _hours((0, 80, False), (4, _rh_for(4, base + 0.25), False))
    assert _plan(similar, heating=True).reason == WAIT_WARMER
    # without humidity in the forecast only the temperature counts
    assert _plan(_hours((0, None, False), (4, None, False)), heating=True).reason == WAIT_WARMER


def test_waits_for_cooler_air_on_a_hot_day() -> None:
    hours = _hours((30, 40, False), (28, 45, False), (26, 50, False))
    wait = _plan(hours, drying=False, cooling=True)
    assert (wait.until, wait.reason, wait.t_change) == (HOUR0 + timedelta(hours=2), WAIT_COOLER, -4.0)
    # cooling is not wanted while heating
    assert _plan(hours, drying=False, cooling=True, heating=True) is None


def test_rain() -> None:
    hours = _hours((5, 90, True), (5, 90, True), (5, 85, False), (5, 85, False))
    wait = _plan(hours, raining_now=True, drying=False)
    assert (wait.until, wait.reason) == (HOUR0 + timedelta(hours=2), WAIT_RAIN)
    # a rainy hour is never the better time
    rainy_drier = _hours((5, _rh_for(5, 6.0), False), (5, _rh_for(5, 4.0), True))
    assert _plan(rainy_drier) is None
    # rain until the deadline: air anyway
    assert _plan(_hours((5, 90, True), (5, 90, True), (5, 90, True), (5, 90, True)), raining_now=True) is None
    # raining now and a much drier hour later: wait for the drier one
    later = _hours((5, _rh_for(5, 6.0), True), (5, _rh_for(5, 5.8), False), (5, _rh_for(5, 3.5), False))
    assert _plan(later, raining_now=True).reason == WAIT_DRIER


def test_not_allowed_hours_are_skipped() -> None:
    hours = _hours((5, _rh_for(5, 6.0), False), (5, _rh_for(5, 4.0), False), (5, _rh_for(5, 4.0), False))
    night = HOUR0 + timedelta(hours=1)
    wait = _plan(hours, allowed=lambda when: when != night)
    assert wait.until == HOUR0 + timedelta(hours=2)


def test_no_current_hour_in_the_forecast() -> None:
    later = [ForecastHour(HOUR0 + timedelta(hours=2), 5, 90), ForecastHour(HOUR0 + timedelta(hours=3), 5, 30)]
    assert _plan(later) is None
    # a forecast starting within the next hour uses its first hour as "now"
    soon = [
        ForecastHour(NOW + timedelta(minutes=30), 5, 90),
        ForecastHour(NOW + timedelta(minutes=90), 5, 40),
    ]
    assert _plan(soon).reason == WAIT_DRIER
    assert _plan([]) is None
    assert _plan(_hours((None, 90, False), (5, 40, False))) is None
    assert _plan(_hours((5, 90, False), (None, 40, False))) is None


def test_wait_texts() -> None:
    from custom_components.fresh_air_advisor.messages import build_wait_text

    assert (
        build_wait_text("warmer", "14:00", "cs", None, 3.0) == "Počká do 14:00: venku bude tepleji (+3.0 °C)"
    )
    assert (
        build_wait_text("cooler", "18:00", "en", None, -3.46)
        == "Waits until 18:00: cooler outside then (−3.5 °C)"
    )
    assert (
        build_wait_text("drier", "9:00", "de", -1.24)
        == "Wartet bis 9:00: draußen wird es trockener (−1.2 g/m³)"
    )
    assert build_wait_text("rain", "11:00", "xx") == "Waits until 11:00: raining now"
    assert build_wait_text("quiet_hours", "07:00", "cs") == "Počká do 07:00: noční klid"
    assert build_wait_text("warmer", "14:00", "en") == "Waits until 14:00: warmer outside then (? °C)"
    assert build_wait_text("something_else", "14:00", "en") is None
    assert build_wait_text(None, "14:00", "en") is None


def test_exact_values_of_a_wait() -> None:
    hours = _hours((5.0, 90.0, True), (5.5, 90.0, True), (6.37, 83.0, False))
    wait = _plan(hours, raining_now=True, drying=False)
    ah = round(absolute_humidity(6.37, 83.0) - absolute_humidity(5.0, 90.0), 2)
    assert wait == Wait(HOUR0 + timedelta(hours=2), WAIT_RAIN, ah, 1.4)
    assert wait.ah_change != round(ah, 1)

    no_humidity = _hours((5.0, None, True), (6.37, None, False))
    assert _plan(no_humidity, raining_now=True) == Wait(HOUR0 + timedelta(hours=1), WAIT_RAIN, None, 1.4)
    some_humidity = _hours((5.0, 90.0, True), (6.37, None, False))
    assert _plan(some_humidity, raining_now=True) == Wait(HOUR0 + timedelta(hours=1), WAIT_RAIN, None, 1.4)

    warmer = _plan(_hours((0.0, 80.0, False), (4.26, 70.0, False)), heating=True, drying=False)
    assert (warmer.t_change, warmer.ah_change) == (
        4.3,
        round(absolute_humidity(4.26, 70) - absolute_humidity(0, 80), 2),
    )
    drier = _plan(_hours((5.0, 90.0, False), (5.0, 50.0, False)))
    assert drier.ah_change == round(absolute_humidity(5, 50) - absolute_humidity(5, 90), 2)


def test_temperature_gain_is_relative_to_the_minimum() -> None:
    # 3.1 °C warmer after 1:40 h: 1.03 - 0.17 is not worth it
    hours = _hours((0.0, None, False), (0.0, None, False), (3.1, None, False))
    assert _plan(hours, heating=True) is None
    hot = _hours((30.0, None, False), (30.0, None, False), (26.9, None, False))
    assert _plan(hot, drying=False, cooling=True) is None


def test_hours_without_temperature_are_skipped() -> None:
    hours = _hours((5.0, 90.0, False), (None, 50.0, False), (5.0, 50.0, False))
    assert _plan(hours).until == HOUR0 + timedelta(hours=2)
    # an hour without humidity cannot be drier
    assert _plan(_hours((5.0, 90.0, False), (5.0, None, False))) is None


@pytest.mark.parametrize(
    ("now", "until"),
    [
        (HOUR0, HOUR0 + timedelta(hours=1)),  # at the start of an hour
        (HOUR0 + timedelta(hours=1), None),  # 11:00 belongs to the 11:00 hour, which is already dry
        (HOUR0 + timedelta(minutes=59), HOUR0 + timedelta(hours=1)),
    ],
)
def test_current_hour(now: datetime, until: datetime | None) -> None:
    hours = _hours((5.0, 90.0, False), (5.0, 50.0, False), (5.0, 50.0, False))
    wait = plan(
        hours,
        now,
        deadline=now + timedelta(hours=3),
        raining_now=False,
        drying=True,
        heating=False,
        cooling=False,
    )
    assert (wait.until if wait else None) == until


def test_forecast_starting_later() -> None:
    def run(first: datetime) -> Wait | None:
        hours = [ForecastHour(first, 5.0, 90.0), ForecastHour(first + timedelta(hours=1), 5.0, 40.0)]
        return plan(
            hours,
            NOW,
            deadline=NOW + timedelta(hours=4),
            raining_now=False,
            drying=True,
            heating=False,
            cooling=False,
        )

    assert run(NOW + timedelta(hours=1)).until == NOW + timedelta(hours=2)
    assert run(NOW + timedelta(hours=1, seconds=1)) is None
    # a gap in the forecast: 10:00 is over and 11:00 is missing
    gap = [
        ForecastHour(HOUR0 - timedelta(hours=1), 5.0, 90.0),
        ForecastHour(HOUR0 + timedelta(hours=2), 5.0, 40.0),
    ]
    assert (
        plan(
            gap,
            NOW,
            deadline=NOW + timedelta(hours=4),
            raining_now=False,
            drying=True,
            heating=False,
            cooling=False,
        )
        is None
    )
