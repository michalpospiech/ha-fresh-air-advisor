"""Pure model tests."""

import math

import pytest

from custom_components.fresh_air_advisor.physics import (
    RoomInput,
    Settings,
    absolute_humidity,
    base_duration_minutes,
    dew_point,
    evaluate,
    fit_time_constant,
    relative_humidity,
)


def test_absolute_humidity_reference() -> None:
    assert absolute_humidity(20, 50) == pytest.approx(8.65, abs=0.05)
    assert absolute_humidity(0, 100) == pytest.approx(4.85, abs=0.05)
    assert relative_humidity(20, absolute_humidity(20, 63)) == pytest.approx(63, abs=0.01)


def test_dew_point_reference() -> None:
    assert dew_point(20, 50) == pytest.approx(9.3, abs=0.1)


def test_fit_time_constant_roundtrip() -> None:
    tau = 7.0
    start, asym, minutes = 9.0, 3.0, 5.0
    end = asym + (start - asym) * math.exp(-minutes / tau)
    assert fit_time_constant(start, end, asym, minutes) == pytest.approx(tau)
    assert fit_time_constant(start, start, asym, minutes) is None


def test_base_duration_monotonic() -> None:
    values = [base_duration_minutes(t) for t in range(-10, 31, 2)]
    assert values == sorted(values)


def test_winter_humid_room_short_but_effective() -> None:
    advice = evaluate(RoomInput(22, 65, -2, 90, True, 30), Settings())
    assert advice.need >= 70
    assert "humidity_high" in advice.reasons
    assert advice.duration <= Settings().max_duration_heating
    assert advice.expected_temp_drop <= Settings().max_temp_drop + 0.05
    assert advice.expected_rh_after < 65


def test_dry_air_only_short_exchange() -> None:
    advice = evaluate(RoomInput(23, 28, -2, 90, True, 400), Settings())
    assert "stale_air" in advice.reasons
    assert "air_dry_keep_short" in advice.reasons
    assert "humidity_high" not in advice.reasons
    assert advice.duration <= 4


def test_humid_outside_does_not_help() -> None:
    advice = evaluate(RoomInput(22, 65, 21, 90, False, 0), Settings())
    assert not advice.effective_for_humidity
    assert advice.humidity_score == 0
    assert "outside_too_humid" in advice.reasons


def test_temperature_limit_while_heating() -> None:
    s = Settings(max_temp_drop=1.0, tau_temperature=60, min_duration=1)
    advice = evaluate(RoomInput(22, 75, -5, 80, True, 0), s)
    assert advice.limited_by == "temperature"
    assert advice.expected_temp_drop <= 1.05


def test_free_cooling_in_summer() -> None:
    advice = evaluate(RoomInput(28, 50, 18, 60, False, 0), Settings())
    assert "cooling" in advice.reasons
    assert advice.need >= 70


def test_co2_drives_air_score() -> None:
    advice = evaluate(RoomInput(22, 45, 5, 80, True, 0, co2=1500), Settings())
    assert advice.air_score == 100
    assert "co2_high" in advice.reasons


def test_messages_all_languages() -> None:
    import json
    from pathlib import Path

    from custom_components.fresh_air_advisor.messages import (
        LANGUAGES,
        REASONS,
        build_aired_enough_message,
        build_close_message,
        build_recommendation_message,
        normalize_language,
    )

    room = {
        "room": "X",
        "duration_min": 5,
        "reasons_text": [],
        "heating": True,
        "expected_temp_drop": 1.2,
        "open_minutes": 7,
        "recommended_minutes": 5,
    }
    for lang in LANGUAGES:
        assert all(lang in r for r in REASONS.values())
        for title, body in (
            build_recommendation_message([room], -1.0, lang),
            build_close_message(room, -1.0, lang),
            build_aired_enough_message(room, -1.0, lang),
        ):
            assert title and "X" in body
    assert normalize_language("pl-PL") == "pl" and normalize_language("fr") == "en"

    # every translation file has exactly the same keys as en.json
    base = Path(__file__).parents[1] / "custom_components" / "fresh_air_advisor" / "translations"

    def keys(obj, prefix=""):
        if isinstance(obj, dict):
            return {k for key, val in obj.items() for k in keys(val, f"{prefix}/{key}")}
        return {prefix}

    en = keys(json.loads((base / "en.json").read_text(encoding="utf-8")))
    for lang in LANGUAGES:
        assert keys(json.loads((base / f"{lang}.json").read_text(encoding="utf-8"))) == en, lang


def test_minimum_absolute_humidity_difference() -> None:
    room = RoomInput(t_in=22, rh_in=68, t_out=14, rh_out=90, heating=False, occupied_minutes_since_vent=0)
    gap = absolute_humidity(22, 68) - absolute_humidity(14, 90)  # about 2.4 g/m³
    assert evaluate(room, Settings()).effective_for_humidity
    assert evaluate(room, Settings(min_ah_diff=gap - 0.01)).effective_for_humidity
    drier_not_enough = evaluate(room, Settings(min_ah_diff=gap + 0.01))
    assert not drier_not_enough.effective_for_humidity
    assert drier_not_enough.humidity_score == 0
    assert "outside_too_humid" in drier_not_enough.reasons
