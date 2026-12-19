"""Reason of the *Next airing* forecast in the attributes (#21)."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.fresh_air_advisor.const import (
    CONF_CO2,
    CONF_HUMIDITY,
    CONF_TEMPERATURE,
    CONF_WINDOWS,
    DOMAIN,
    SUBENTRY_ROOM,
)
from custom_components.fresh_air_advisor.coordinator import RoomResult
from custom_components.fresh_air_advisor.messages import build_next_text
from custom_components.fresh_air_advisor.physics import Advice

from .test_integration import OPTIONS, _set_climate, _setup, _tick

NOON = "2026-12-03 20:00:00+00:00"  # 12:00 in the test time zone


def _entry(hass: HomeAssistant, room: dict | None = None, **options) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options={**OPTIONS, **options},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                subentry_id="bedroom",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_WINDOWS: ["binary_sensor.bed_window"],
                    **(room or {}),
                },
            )
        ],
    )
    entry.add_to_hass(hass)
    return entry


def _next(hass: HomeAssistant) -> dict:
    return dict(hass.states.get("sensor.loznice_next_airing").attributes)


async def _aired(hass: HomeAssistant, freezer: FrozenDateTimeFactory, **climate: float) -> None:
    await hass.services.async_call(
        DOMAIN, "mark_ventilated", {"entity_id": "button.loznice_mark_as_aired"}, blocking=True
    )
    _set_climate(hass, **climate)
    await _tick(hass, freezer)


async def test_due_now(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    await _setup(hass, _entry(hass))
    attrs = _next(hass)
    assert attrs["reason"] == "due"
    assert attrs["reason_text"] == "Needs airing now"


async def test_right_after_airing_without_a_moisture_rate(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    await _setup(hass, _entry(hass))
    await _aired(hass, freezer, rh_in=45, t_out=-2)
    attrs = _next(hass)
    assert attrs["reason"] == "stale_air"
    assert attrs["reason_text"] == (
        "Stale air builds up while someone is home (the moisture rate is still being learned)"
    )
    assert attrs["humidity_forecast"] == "not_learned"
    assert attrs["humidity_at"] is None
    # 210 occupied minutes with the defaults (threshold 70 / 80 · 240 min), one of them already passed
    assert attrs["stale_air_at"] == dt_util.utcnow() + timedelta(minutes=209)


async def test_humidity_comes_first(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    entry = _entry(hass)
    await _setup(hass, entry)
    entry.runtime_data.runtime["bedroom"].learned.moisture_rate = 1.0
    await _aired(hass, freezer, rh_in=50, t_out=-2)
    attrs = _next(hass)
    assert attrs["reason"] == "humidity"
    assert attrs["reason_text"] == "Humidity builds up (1.00 g/m³ per hour)"
    assert attrs["humidity_forecast"] == "ok"
    assert attrs["humidity_at"] < attrs["stale_air_at"]
    assert hass.states.get("sensor.loznice_next_airing").state == attrs["humidity_at"].isoformat()


async def test_stale_air_comes_first_with_a_slow_rate(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    entry = _entry(hass)
    await _setup(hass, entry)
    entry.runtime_data.runtime["bedroom"].learned.moisture_rate = 0.05
    await _aired(hass, freezer, rh_in=45, t_out=-2)
    attrs = _next(hass)
    assert attrs["humidity_forecast"] == "slow"
    assert attrs["reason_text"].endswith("(humidity builds up only slowly)")

    # learned, but humidity rises later than the air gets stale
    entry.runtime_data.runtime["bedroom"].learned.moisture_rate = 0.06
    await _tick(hass, freezer)
    attrs = _next(hass)
    assert attrs["reason"] == "stale_air" and attrs["humidity_forecast"] == "ok"
    assert attrs["reason_text"] == "Stale air builds up while someone is home"
    assert attrs["humidity_at"] > attrs["stale_air_at"]


async def test_airing_would_not_dry(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    entry = _entry(hass)
    await _setup(hass, entry)
    entry.runtime_data.runtime["bedroom"].learned.moisture_rate = 1.0
    await _aired(hass, freezer, rh_in=45, t_in=22, t_out=22)  # 90 % outside: more humid than inside
    attrs = _next(hass)
    assert attrs["humidity_forecast"] == "not_effective"
    assert attrs["reason_text"].endswith("(airing would not dry the room now)")


async def test_co2_room_without_a_forecast(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    hass.states.async_set("sensor.bed_co2", "500", {"unit_of_measurement": "ppm"})
    await _setup(hass, _entry(hass, {CONF_CO2: "sensor.bed_co2"}), rh_in=45, t_out=-2)
    attrs = _next(hass)
    assert attrs["reason"] == "none"
    assert attrs["reason_text"] == (
        "No forecast (stale air is measured by the CO₂ sensor; the moisture rate is still being learned)"
    )
    assert hass.states.get("sensor.loznice_next_airing").state == "unknown"


async def test_postponed_airing_takes_the_wait_reason(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    entry = _entry(hass, quiet_start="00:00:00", quiet_end="23:59:00", need_threshold=30)
    await _setup(hass, entry, rh_in=55, t_out=8)
    attrs = _next(hass)
    assert attrs["reason"] == "quiet_hours"
    assert attrs["reason_text"] == "Waits until 23:59: quiet hours"


async def test_in_the_language_of_the_notifications(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    await _setup(hass, _entry(hass, language="cs"))
    await _aired(hass, freezer, rh_in=45, t_out=-2)
    assert _next(hass)["reason_text"] == (
        "Vzduch se vydýchá, dokud je někdo doma (tempo přibývání vlhkosti se teprve učí)"
    )


async def test_explain_other_cases(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    entry = _entry(hass)
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    advice = coordinator.data.rooms["bedroom"].advice
    assert isinstance(advice, Advice)

    leaving = RoomResult(name="Ložnice", available=True, advice=advice, recommended=True, before_leaving=True)
    coordinator._explain_next(leaving)
    assert (leaving.next_reason, leaving.next_reason_text) == ("before_leaving", "Before you usually leave")

    unavailable = RoomResult(name="Ložnice", available=False, next_reason="due", next_reason_text="x")
    coordinator._explain_next(unavailable)
    assert unavailable.next_reason is None and unavailable.next_reason_text is None

    # humidity already at the level the forecast waits for, and no stale-air forecast: no hint
    reached = RoomResult(name="Ložnice", available=True, advice=advice, humidity_forecast="reached")
    coordinator._explain_next(reached)
    assert (reached.next_reason, reached.next_reason_text) == ("none", "No forecast")


def test_next_texts_in_every_language() -> None:
    assert build_next_text("humidity", "de", rate=0.456) == "Die Feuchte steigt (0.46 g/m³ pro Stunde)"
    assert build_next_text("none", "xx", ["co2", "slow"]) == (
        "No forecast (stale air is measured by the CO₂ sensor; humidity builds up only slowly)"
    )
