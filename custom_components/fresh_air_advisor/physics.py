"""Pure building-physics helpers (no Home Assistant imports, easy to unit test)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import pairwise

# Magnus formula constants over water (Sonntag 1990), valid -45..60 °C
_A = 6.112
_B = 17.62
_C = 243.12


def saturation_vapour_pressure(temp_c: float) -> float:
    """Saturation vapour pressure in hPa."""
    return _A * math.exp(_B * temp_c / (_C + temp_c))


def absolute_humidity(temp_c: float, rh: float) -> float:
    """Absolute humidity in g/m³ from temperature (°C) and relative humidity (%)."""
    vapour = rh / 100.0 * saturation_vapour_pressure(temp_c)
    return 216.7 * vapour / (273.15 + temp_c)


def relative_humidity(temp_c: float, abs_hum: float) -> float:
    """Relative humidity (%) of air with given absolute humidity at temp_c."""
    vapour = abs_hum * (273.15 + temp_c) / 216.7
    return 100.0 * vapour / saturation_vapour_pressure(temp_c)


def dew_point(temp_c: float, rh: float) -> float:
    """Dew point in °C."""
    rh = max(rh, 0.1)
    gamma = math.log(rh / 100.0) + _B * temp_c / (_C + temp_c)
    return _C * gamma / (_B - gamma)


def surface_temperature(t_in: float, t_out: float, f_rsi: float) -> float:
    """Inner surface temperature of the coldest spot (thermal bridge, window reveal).

    f_rsi is the temperature factor (EN ISO 13788): 1.0 = perfect insulation,
    ~0.7 typical older masonry corner, 0.5 bad thermal bridge.
    """
    return t_out + f_rsi * (t_in - t_out)


def surface_relative_humidity(t_in: float, rh_in: float, t_out: float, f_rsi: float) -> float:
    """Relative humidity right at the coldest surface - drives mould growth (>80 %)."""
    ah = absolute_humidity(t_in, rh_in)
    t_s = surface_temperature(t_in, t_out, f_rsi)
    return min(100.0, relative_humidity(t_s, ah))


def base_duration_minutes(t_out: float) -> float:
    """Rule-of-thumb shock-ventilation time (wide open window) by outdoor temperature.

    The widely published recommendation by month (e.g. leaflet ES.05 of the Verband Fenster +
    Fassade: 4-6 min in December-February ... 25-30 min in summer), mapped to typical outdoor
    temperatures: the colder it is outside, the faster the air exchanges (stack effect).
    See docs/en/sources.md.
    """
    table = (
        (-5.0, 4.0),
        (0.0, 5.0),
        (5.0, 8.0),
        (10.0, 12.0),
        (15.0, 16.0),
        (20.0, 22.0),
        (25.0, 30.0),
    )
    if t_out <= table[0][0]:
        return table[0][1]
    for (t0, d0), (t1, d1) in pairwise(table):
        if t_out <= t1:
            return d0 + (d1 - d0) * (t_out - t0) / (t1 - t0)
    return table[-1][1]


def time_to_reach_fraction(tau: float, fraction: float) -> float:
    """Minutes an exponential approach with time constant tau needs to cover `fraction`.

    Returns math.inf when the fraction is unreachable (>= 1).
    """
    if fraction <= 0:
        return 0.0
    if fraction >= 1:
        return math.inf
    return -tau * math.log(1.0 - fraction)


def fit_time_constant(start: float, end: float, asymptote: float, minutes: float) -> float | None:
    """Fit tau of x(t) = asym + (start-asym)*exp(-t/tau) from two points.

    Returns None when the observation carries too little information.
    """
    span = start - asymptote
    if minutes <= 0 or abs(span) < 1e-6:
        return None
    ratio = (end - asymptote) / span
    if not 0.03 < ratio < 0.97:
        return None
    return -minutes / math.log(ratio)


@dataclass
class RoomInput:
    """Everything the advisor needs to know about one room at one moment."""

    t_in: float
    rh_in: float
    t_out: float
    rh_out: float
    heating: bool
    occupied_minutes_since_vent: float
    co2: float | None = None
    window_open: bool = False


@dataclass
class Settings:
    """Tunable thresholds (from the config entry options)."""

    rh_target: float = 50.0
    rh_high: float = 60.0
    rh_low: float = 35.0
    mould_f_rsi: float = 0.7
    vent_interval_min: float = 240.0
    co2_good: float = 800.0
    co2_bad: float = 1400.0
    max_temp_drop: float = 2.0
    min_duration: float = 3.0
    max_duration: float = 20.0
    max_duration_heating: float = 10.0
    comfort_max: float = 25.0
    cooling_enabled: bool = True
    need_threshold: float = 70.0
    # outdoor air must hold at least this much less water (g/m³) for airing to dry the room
    min_ah_diff: float = 0.5
    # learned or default time constants (minutes)
    tau_humidity: float = 6.0
    tau_temperature: float = 60.0


@dataclass
class Advice:
    """Result of one evaluation."""

    need: float
    humidity_score: float
    mould_score: float
    air_score: float
    cooling_score: float
    abs_hum_in: float
    abs_hum_out: float
    dew_point: float
    surface_rh: float
    effective_for_humidity: bool
    duration: float
    expected_temp_drop: float
    expected_rh_after: float
    reasons: list[str] = field(default_factory=list)
    limited_by: str | None = None


def _scale(value: float, low: float, high: float) -> float:
    """Linear map low..high -> 0..100, clamped."""
    if high <= low:
        return 100.0 if value >= high else 0.0
    return max(0.0, min(100.0, (value - low) / (high - low) * 100.0))


def evaluate(room: RoomInput, s: Settings) -> Advice:
    """Compute ventilation need (0-100) and a recommended duration."""
    ah_in = absolute_humidity(room.t_in, room.rh_in)
    ah_out = absolute_humidity(room.t_out, room.rh_out)
    dp = dew_point(room.t_in, room.rh_in)
    srh = surface_relative_humidity(room.t_in, room.rh_in, room.t_out, s.mould_f_rsi)
    reasons: list[str] = []

    # Ventilation only dries the room when outdoor air holds clearly less water.
    effective = ah_out < ah_in - s.min_ah_diff

    # 1) humidity: 0 at target, 70 at "high", 100 well above
    humidity_score = 0.0
    if effective and room.rh_in > s.rh_target:
        humidity_score = _scale(room.rh_in, s.rh_target, s.rh_high) * 0.7
        if room.rh_in > s.rh_high:
            humidity_score = 70.0 + _scale(room.rh_in, s.rh_high, s.rh_high + 10.0) * 0.3
        if humidity_score >= 40:
            reasons.append("humidity_high")
    elif not effective and room.rh_in > s.rh_high:
        reasons.append("outside_too_humid")

    # 2) mould risk on the coldest surface (80 % surface RH is the mould limit)
    mould_score = _scale(srh, 70.0, 85.0) if effective else 0.0
    if mould_score >= 30:
        reasons.append("mould_risk")

    # 3) air quality - CO2 if available, otherwise occupied time since last airing
    if room.co2 is not None:
        air_score = _scale(room.co2, s.co2_good, s.co2_bad)
        if air_score >= 50:
            reasons.append("co2_high")
    else:
        air_score = _scale(room.occupied_minutes_since_vent, 0.0, s.vent_interval_min) * 0.8
        if room.occupied_minutes_since_vent >= s.vent_interval_min:
            air_score = (
                80.0
                + _scale(room.occupied_minutes_since_vent, s.vent_interval_min, s.vent_interval_min * 2) * 0.2
            )
        if air_score >= 70:
            reasons.append("stale_air")

    # 4) free cooling outside the heating season
    cooling_score = 0.0
    if s.cooling_enabled and not room.heating and room.t_in > s.comfort_max:
        if room.t_out < room.t_in - 2.0 and (effective or room.rh_out < 80):
            cooling_score = _scale(room.t_in, s.comfort_max, s.comfort_max + 3.0)
            if cooling_score >= 30:
                reasons.append("cooling")

    need = max(humidity_score, mould_score, air_score, cooling_score)

    # ---- duration -------------------------------------------------------------
    duration = base_duration_minutes(room.t_out)
    limited_by: str | None = None

    wants_drying = humidity_score >= 40 or mould_score >= 30
    if wants_drying:
        ah_target = absolute_humidity(room.t_in, s.rh_target)
        fraction = (ah_in - ah_target) / max(ah_in - ah_out, 1e-6)
        t_dry = time_to_reach_fraction(s.tau_humidity, min(fraction, 0.95))
        duration = max(duration, t_dry)

    if cooling_score >= 30:
        duration = max(duration, s.max_duration)

    too_dry = room.rh_in < s.rh_low and room.t_out < room.t_in
    if too_dry and not wants_drying:
        # Air is already dry: exchange the air but as briefly as possible.
        duration = min(duration, max(s.min_duration, base_duration_minutes(room.t_out) * 0.6))
        reasons.append("air_dry_keep_short")

    max_duration = s.max_duration_heating if room.heating else s.max_duration
    if duration > max_duration:
        duration = max_duration
        limited_by = "max_duration"

    delta_t = room.t_in - room.t_out
    if room.heating and delta_t > s.max_temp_drop:
        t_limit = time_to_reach_fraction(s.tau_temperature, s.max_temp_drop / delta_t)
        if t_limit < duration:
            duration = t_limit
            limited_by = "temperature"

    duration = max(s.min_duration, duration)

    # ---- expected effect ------------------------------------------------------
    expected_drop = 0.0
    if delta_t > 0:
        expected_drop = delta_t * (1.0 - math.exp(-duration / s.tau_temperature))
    ah_after = ah_out + (ah_in - ah_out) * math.exp(-duration / s.tau_humidity)
    # The air re-warms from walls and furniture, so judge RH at the room temperature.
    rh_after = relative_humidity(room.t_in, ah_after)

    return Advice(
        need=round(need, 1),
        humidity_score=round(humidity_score, 1),
        mould_score=round(mould_score, 1),
        air_score=round(air_score, 1),
        cooling_score=round(cooling_score, 1),
        abs_hum_in=round(ah_in, 2),
        abs_hum_out=round(ah_out, 2),
        dew_point=round(dp, 1),
        surface_rh=round(srh, 1),
        effective_for_humidity=effective,
        duration=round(duration),
        expected_temp_drop=round(expected_drop, 1),
        expected_rh_after=round(rh_after, 1),
        reasons=reasons,
        limited_by=limited_by,
    )
