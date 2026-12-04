"""Waiting for better weather: pick the best time to air within the next hours.

Pure logic (no Home Assistant imports). The coordinator turns the hourly forecast of a
weather entity into ForecastHour items and asks `plan()` whether airing should wait.

The forecast is used only as a change against the current hour, added to the measured
outdoor values: a weather service is often a few degrees or percent off for one house,
but the change over the next hours is usually right.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from .physics import absolute_humidity

# A wait is worth it only for a clear improvement:
WAIT_MIN_AH_GAIN = 1.0  # g/m³ drier outside, when the room needs drying
WAIT_MIN_T_GAIN = 3.0  # °C warmer outside while heating (less heat lost) or cooler when cooling
# while heating, waiting for warmer air must not make drying noticeably worse
WAIT_MAX_AH_LOSS = 0.3  # g/m³
# every hour of waiting costs this much of the benefit (1.0 = the minimum gain above)
WAIT_COST_PER_HOUR = 0.1
# an hour counts as rainy from this probability or amount
RAIN_PROBABILITY = 50.0  # %
RAIN_AMOUNT = 0.5  # mm
RAINY_CONDITIONS = frozenset({"rainy", "pouring", "lightning-rainy", "snowy-rainy", "hail"})

WAIT_RAIN = "rain"
WAIT_DRIER = "drier"
WAIT_WARMER = "warmer"
WAIT_COOLER = "cooler"
WAIT_REASONS = (WAIT_RAIN, WAIT_DRIER, WAIT_WARMER, WAIT_COOLER)


@dataclass
class ForecastHour:
    """One hour of the forecast (start of the hour, outdoor values)."""

    start: datetime
    temperature: float | None
    humidity: float | None = None
    rain: bool = False


@dataclass
class Wait:
    """Airing should wait until `until`."""

    until: datetime
    reason: str
    # expected change outside against now: g/m³ (negative = drier) and °C
    ah_change: float | None = None
    t_change: float | None = None


def is_rainy(condition: str | None, probability: float | None = None, amount: float | None = None) -> bool:
    """Rain according to a weather condition, a probability (%) or an amount (mm)."""
    if condition in RAINY_CONDITIONS:
        return True
    if probability is not None and probability >= RAIN_PROBABILITY:
        return True
    return amount is not None and amount >= RAIN_AMOUNT


def _current(hours: list[ForecastHour], now: datetime) -> ForecastHour | None:
    """The forecast hour that contains now (or the first one when it starts within the hour)."""
    for hour in hours:
        if hour.start <= now < hour.start + timedelta(hours=1):
            return hour
    if hours and now < hours[0].start <= now + timedelta(hours=1):
        return hours[0]
    return None


def _ah(hour: ForecastHour) -> float | None:
    if hour.temperature is None or hour.humidity is None:
        return None
    return absolute_humidity(hour.temperature, hour.humidity)


def plan(
    hours: list[ForecastHour],
    now: datetime,
    *,
    deadline: datetime,
    raining_now: bool,
    drying: bool,
    heating: bool,
    cooling: bool,
    allowed: Callable[[datetime], bool] = lambda _: True,
) -> Wait | None:
    """Whether to wait with an airing that is needed now, and until when.

    drying: the room needs drier air (humidity or mould risk), heating: the room is
    heated (warmer air outside costs less heat), cooling: the room should cool down.
    allowed: whether airing is possible at a time (e.g. not in the quiet hours).
    Only hours starting before `deadline` are considered. Returns None to air now.
    """
    base = _current(hours, now)
    if base is None or base.temperature is None:
        return None
    base_ah = _ah(base)

    best: tuple[float, ForecastHour, float | None, float, str] | None = None
    first_dry: ForecastHour | None = None
    for hour in hours:
        if hour.start <= now or hour.start >= deadline or hour.rain or not allowed(hour.start):
            continue
        if hour.temperature is None:
            continue
        first_dry = first_dry or hour
        t_change = hour.temperature - base.temperature
        hour_ah = _ah(hour)
        ah_change = hour_ah - base_ah if hour_ah is not None and base_ah is not None else None

        gains: list[tuple[float, str]] = []
        if drying and ah_change is not None and -ah_change >= WAIT_MIN_AH_GAIN:
            gains.append((-ah_change / WAIT_MIN_AH_GAIN, WAIT_DRIER))
        drying_kept = not drying or ah_change is None or ah_change <= WAIT_MAX_AH_LOSS
        if heating and t_change >= WAIT_MIN_T_GAIN and drying_kept:
            gains.append((t_change / WAIT_MIN_T_GAIN, WAIT_WARMER))
        if cooling and not heating and -t_change >= WAIT_MIN_T_GAIN:
            gains.append((-t_change / WAIT_MIN_T_GAIN, WAIT_COOLER))
        if not gains:
            continue
        gain, reason = max(gains)
        waited = (hour.start - now).total_seconds() / 3600.0
        benefit = gain - WAIT_COST_PER_HOUR * waited
        if benefit >= 1.0 and (best is None or benefit > best[0]):
            best = (benefit, hour, ah_change, t_change, reason)

    if best is not None:
        _, hour, ah_change, t_change, reason = best
        return Wait(hour.start, reason, _round(ah_change, 2), round(t_change, 1))
    if raining_now and first_dry is not None:
        t_change = first_dry.temperature - base.temperature  # type: ignore[operator]
        hour_ah = _ah(first_dry)
        ah_change = hour_ah - base_ah if hour_ah is not None and base_ah is not None else None
        return Wait(first_dry.start, WAIT_RAIN, _round(ah_change, 2), round(t_change, 1))
    return None


def _round(value: float | None, digits: int) -> float | None:
    return round(value, digits) if value is not None else None
