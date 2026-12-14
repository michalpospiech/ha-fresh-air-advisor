"""Texts and settings follow the unit system of Home Assistant (#9); values stay in °C inside."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.fresh_air_advisor.const import CONF_HUMIDITY, CONF_TEMPERATURE, DOMAIN, SUBENTRY_ROOM
from custom_components.fresh_air_advisor.messages import (
    build_close_message,
    build_recommendation_message,
    format_temperature,
    format_temperature_change,
)

from .test_integration import OPTIONS, _setup


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Ventilation",
        options=OPTIONS,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Bedroom",
                unique_id=None,
                data={CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h"},
            )
        ],
    )
    entry.add_to_hass(hass)
    return entry


ROOM = {
    "room": "Bedroom",
    "duration_min": 5,
    "reasons_text": ["high humidity"],
    "heating": True,
    "expected_temp_drop": 1.5,
}


def test_format_temperature() -> None:
    assert format_temperature(-2) == "−2.0 °C"
    assert format_temperature(-2, "°F") == "28.4 °F"
    assert format_temperature(None, "°F") == "?"
    # a difference: 2 °C is 3.6 °F, not 35.6 °F
    assert format_temperature_change(2, "°F") == "3.6 °F"
    assert format_temperature_change(2, "°C", signed=True) == "+2.0 °C"
    assert format_temperature_change(-1.5, "°F", signed=True) == "−2.7 °F"


def test_messages_in_fahrenheit() -> None:
    _, message = build_recommendation_message([ROOM], -2.0, "en", unit="°F")
    assert "outside 28.4 °F" in message
    assert "about 2.7 °F" in message
    assert "°C" not in message
    _, celsius = build_recommendation_message([ROOM], -2.0, "en")
    assert "−2.0 °C" in celsius and "1.5 °C" in celsius
    close = build_close_message(
        {"room": "Bedroom", "open_minutes": 14, "recommended_minutes": 8}, -2, "en", "°F"
    )[1]
    assert "28.4 °F" in close


async def test_notifications_follow_the_unit_system(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    calls = async_mock_service(hass, "notify", "family")
    await _setup(hass, entry)
    assert calls
    message = calls[0].data["message"]
    assert "28.4 °F" in message  # −2 °C outside
    assert "°C" not in message


async def test_options_in_fahrenheit(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    await _setup(hass, entry)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    schema = result["data_schema"].schema
    tuning = next(k for k in schema if k.schema == "tuning")
    fields = {k.schema: k for k in schema[tuning].schema.schema}
    assert fields["comfort_max"].default() == 77.0  # 25 °C
    assert fields["max_temp_drop"].default() == 3.6  # 2 °C, a difference
    assert schema[tuning].schema.schema[fields["comfort_max"]].config["unit_of_measurement"] == "°F"
    presence = next(k for k in schema if k.schema == "presence")
    threshold = next(k for k in schema[presence].schema.schema if k.schema == "heating_outdoor_threshold")
    assert threshold.default() == 57.2  # 14 °C

    user_input = {}
    for key in schema:
        sub = schema[key].schema.schema
        user_input[key.schema] = {
            k.schema: k.default() for k in sub if hasattr(k, "default") and callable(k.default)
        }
    user_input["sources"]["outdoor_temperature"] = "sensor.out_t"
    user_input["sources"]["outdoor_humidity"] = "sensor.out_h"
    user_input["tuning"]["comfort_max"] = 80.6  # 27 °C
    user_input["tuning"]["max_temp_drop"] = 2.7  # 1.5 °C
    user_input["presence"]["heating_outdoor_threshold"] = 50  # 10 °C
    result = await hass.config_entries.options.async_configure(result["flow_id"], user_input)
    assert result["type"] == "create_entry"
    assert entry.options["comfort_max"] == 27.0
    assert entry.options["max_temp_drop"] == 1.5
    assert entry.options["heating_outdoor_threshold"] == 10.0


async def test_options_stay_in_celsius_by_default(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await _setup(hass, entry)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    schema = result["data_schema"].schema
    tuning = next(k for k in schema if k.schema == "tuning")
    fields = {k.schema: k for k in schema[tuning].schema.schema}
    assert fields["comfort_max"].default() == 25.0
    assert schema[tuning].schema.schema[fields["comfort_max"]].config["unit_of_measurement"] == "°C"
