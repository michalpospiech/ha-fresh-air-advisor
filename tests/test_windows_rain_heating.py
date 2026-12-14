"""Motorized windows, "it's raining, close the window" and several heating sources in a room."""

from __future__ import annotations

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import Event, HomeAssistant, State
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.fresh_air_advisor.const import (
    CONF_CLIMATE,
    CONF_HUMIDITY,
    CONF_TEMPERATURE,
    CONF_WINDOWS,
    DOMAIN,
    EVENT_RAIN,
    SUBENTRY_ROOM,
)
from custom_components.fresh_air_advisor.rooms import as_list, window_open

from .test_integration import OPTIONS, _setup, _tick

RAIN_TITLES = ("Prší, zavři okno", "It's raining, close the window")


def _room_entry(hass: HomeAssistant, room: dict, **options) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS | options,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h", **room},
            )
        ],
    )
    entry.add_to_hass(hass)
    return entry


# ---------------------------------------------------------------- motorized windows --
@pytest.mark.parametrize(
    ("entity_id", "state", "is_open"),
    [
        ("binary_sensor.window", "on", True),
        ("binary_sensor.window", "off", False),
        ("cover.window", "open", True),
        ("cover.window", "opening", True),
        ("cover.window", "closing", True),  # still lets the rain in
        ("cover.window", "closed", False),
        ("cover.window", "unavailable", False),
        ("cover.window", "unknown", False),
        ("binary_sensor.window", "unavailable", False),
    ],
)
def test_window_open(entity_id: str, state: str, is_open: bool) -> None:
    assert window_open(State(entity_id, state)) is is_open


def test_window_open_without_state() -> None:
    assert window_open(None) is False


def test_as_list() -> None:
    assert as_list(None) == []
    assert as_list("") == []
    assert as_list("climate.a") == ["climate.a"]
    assert as_list(["climate.a", "climate.b"]) == ["climate.a", "climate.b"]


async def test_motorized_window_counts_as_window(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    hass.states.async_set("cover.bed_window", "closed")
    entry = _room_entry(hass, {CONF_WINDOWS: ["cover.bed_window"]})
    await _setup(hass, entry)
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"

    hass.states.async_set("cover.bed_window", "opening")
    await hass.async_block_till_done()
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["window_open"] is True
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "off"

    hass.states.async_set("cover.bed_window", "open")
    await _tick(hass, freezer, 6)
    hass.states.async_set("cover.bed_window", "closed")
    await hass.async_block_till_done()
    await _tick(hass, freezer)
    assert hass.states.get("sensor.loznice_airings_today").state == "1"
    assert float(hass.states.get("sensor.loznice_airing_time_today").state) == pytest.approx(6, abs=1)


# ----------------------------------------------------------------------- rain alert --
def _rain_entry(hass: HomeAssistant, **options) -> MockConfigEntry:
    hass.states.async_set("binary_sensor.rain", "off")
    return _room_entry(
        hass, {CONF_WINDOWS: ["binary_sensor.bed_window"]}, rain_sensor="binary_sensor.rain", **options
    )


def _rain_messages(calls) -> list:
    return [c for c in calls if c.data["title"].startswith(RAIN_TITLES)]


async def test_rain_alert_for_open_windows(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    calls = async_mock_service(hass, "notify", "family")
    events: list[Event] = []
    hass.bus.async_listen(EVENT_RAIN, events.append)
    entry = _rain_entry(hass)
    await _setup(hass, entry)
    hass.states.async_set("binary_sensor.bed_window", "on")
    await _tick(hass, freezer, 3)
    assert not _rain_messages(calls)

    hass.states.async_set("binary_sensor.rain", "on")
    await _tick(hass, freezer)
    messages = _rain_messages(calls)
    assert len(messages) == 1
    assert "Ložnice" in messages[0].data["message"]
    assert len(events) == 1
    assert events[0].data["entry_id"] == entry.entry_id
    assert events[0].data["rooms"] == [{"room": "Ložnice", "open_minutes": 4}]

    # still raining: nothing more
    await _tick(hass, freezer, 5)
    assert len(_rain_messages(calls)) == 1

    # a short break in the rain does not send it again within the hour
    hass.states.async_set("binary_sensor.rain", "off")
    await _tick(hass, freezer, 5)
    hass.states.async_set("binary_sensor.rain", "on")
    await _tick(hass, freezer)
    assert len(_rain_messages(calls)) == 1 and len(events) == 1

    # after the hour a new rain counts again
    hass.states.async_set("binary_sensor.rain", "off")
    await _tick(hass, freezer, 60)
    hass.states.async_set("binary_sensor.rain", "on")
    await _tick(hass, freezer)
    assert len(_rain_messages(calls)) == 2 and len(events) == 2


async def test_no_rain_alert_without_open_window(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    calls = async_mock_service(hass, "notify", "family")
    events: list[Event] = []
    hass.bus.async_listen(EVENT_RAIN, events.append)
    await _setup(hass, _rain_entry(hass))
    hass.states.async_set("binary_sensor.rain", "on")
    await _tick(hass, freezer)
    # a window opened in the rain was opened on purpose
    hass.states.async_set("binary_sensor.bed_window", "on")
    await _tick(hass, freezer, 3)
    assert not _rain_messages(calls) and not events


async def test_no_rain_alert_after_a_restart_in_the_rain(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    calls = async_mock_service(hass, "notify", "family")
    entry = _rain_entry(hass)
    hass.states.async_set("binary_sensor.rain", "on")
    await _setup(hass, entry)
    hass.states.async_set("binary_sensor.rain", "on")
    hass.states.async_set("binary_sensor.bed_window", "on")
    await _tick(hass, freezer, 3)
    assert not _rain_messages(calls)


async def test_rain_alert_turned_off_still_fires_the_event(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    calls = async_mock_service(hass, "notify", "family")
    events: list[Event] = []
    hass.bus.async_listen(EVENT_RAIN, events.append)
    await _setup(hass, _rain_entry(hass, notify_types=["recommendation", "aired_enough"]))
    hass.states.async_set("binary_sensor.bed_window", "on")
    await _tick(hass, freezer)
    hass.states.async_set("binary_sensor.rain", "on")
    await _tick(hass, freezer)
    assert not _rain_messages(calls)
    assert len(events) == 1


async def test_rain_alert_reaches_everyone_of_the_room_when_nobody_is_home(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    from .test_integration import _add_phone

    phone = async_mock_service(hass, "notify", "mobile_app_michal_iphone")
    _add_phone(hass, "person.michal", "Michal iPhone")
    await _setup(hass, _rain_entry(hass, notify_services=[]))
    hass.states.async_set("binary_sensor.bed_window", "on")
    await _tick(hass, freezer)
    hass.states.async_set("person.michal", "not_home", {"device_trackers": ["device_tracker.michal_iphone"]})
    hass.states.async_set("binary_sensor.rain", "on")
    await _tick(hass, freezer)
    assert len(_rain_messages(phone)) == 1
    assert phone[-1].data["data"]["tag"].endswith("_window")


# --------------------------------------------------------------- heating sources --
@pytest.mark.parametrize(
    ("radiator", "air_conditioner", "heating"),
    [
        ("heat", "off", True),
        ("off", "heat", True),
        ("off", "cool", False),
        ("off", "off", False),
        ("unavailable", "off", False),  # an unavailable thermostat is left out
        ("unavailable", "unavailable", True),  # none available: the heating season decides
    ],
)
async def test_several_heating_sources(
    hass: HomeAssistant, radiator: str, air_conditioner: str, heating: bool
) -> None:
    hass.states.async_set("climate.radiator", radiator)
    hass.states.async_set("climate.ac", air_conditioner)
    entry = _room_entry(hass, {CONF_CLIMATE: ["climate.radiator", "climate.ac"]})
    await _setup(hass, entry)  # -2 °C outside: heating season
    assert hass.states.get("sensor.loznice_airing_need").attributes["heating"] is heating


async def test_single_thermostat_from_older_versions(hass: HomeAssistant) -> None:
    hass.states.async_set("climate.radiator", "off")
    entry = _room_entry(hass, {CONF_CLIMATE: "climate.radiator"})
    await _setup(hass, entry)
    assert hass.states.get("sensor.loznice_airing_need").attributes["heating"] is False


async def test_room_form_shows_an_older_thermostat_as_a_list(hass: HomeAssistant) -> None:
    from homeassistant import config_entries

    entry = _room_entry(hass, {CONF_CLIMATE: "climate.radiator"}, notify_types=[])
    await _setup(hass, entry)
    subentry_id = next(iter(entry.subentries))
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_ROOM),
        context={"source": config_entries.SOURCE_RECONFIGURE, "subentry_id": subentry_id},
    )
    schema = result["data_schema"].schema
    climate = next(k for k in schema if k.schema == CONF_CLIMATE)
    assert climate.description == {"suggested_value": ["climate.radiator"]}


# ---------------------------------------------------------------------- migration --
async def test_migration_to_1_3(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        version=1,
        minor_version=2,
        options=OPTIONS | {"notify_types": ["recommendation", "close_window"]},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_CLIMATE: "climate.radiator",
                },
            )
        ],
    )
    entry.add_to_hass(hass)
    await _setup(hass, entry)
    assert entry.minor_version == 3
    assert entry.options["notify_types"] == ["recommendation", "close_window", "rain"]
    assert next(iter(entry.subentries.values())).data[CONF_CLIMATE] == ["climate.radiator"]

    # without "close the window" the rain alert stays off
    other = MockConfigEntry(
        domain=DOMAIN,
        title="Jiný",
        version=1,
        minor_version=2,
        options=OPTIONS | {"notify_types": ["recommendation"]},
    )
    other.add_to_hass(hass)
    assert await hass.config_entries.async_setup(other.entry_id)
    assert other.options["notify_types"] == ["recommendation"]


async def test_rain_alert_and_minimum_difference_in_options(hass: HomeAssistant) -> None:
    entry = _rain_entry(hass)
    await _setup(hass, entry)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    tuning = next(k for k in result["data_schema"].schema if k.schema == "tuning")
    fields = {k.schema: k for k in result["data_schema"].schema[tuning].schema.schema}
    assert fields["min_abs_humidity_diff"].default() == 0.5
    notifications = next(k for k in result["data_schema"].schema if k.schema == "notifications")
    types = result["data_schema"].schema[notifications].schema.schema
    selector = next(v for k, v in types.items() if k.schema == "notify_types")
    assert "rain" in selector.config["options"]


async def test_minimum_difference_changes_the_advice(hass: HomeAssistant) -> None:
    # 22 °C / 68 % inside, 14 °C / 90 % outside: outside holds about 2.4 g/m³ less water
    entry = _room_entry(hass, {}, need_threshold=30, notify_types=[])
    await _setup(hass, entry, rh_in=68, t_out=14)
    assert "humidity_high" in hass.states.get("sensor.loznice_airing_need").attributes["reasons"]

    hass.config_entries.async_update_entry(entry, options=entry.options | {"min_abs_humidity_diff": 3.0})
    await hass.async_block_till_done()
    reasons = hass.states.get("sensor.loznice_airing_need").attributes["reasons"]
    assert "humidity_high" not in reasons
    assert "outside_too_humid" in reasons


# -------------------------------------------------------------------- diagnostics --
async def test_diagnostics_hide_peoples_names(hass: HomeAssistant) -> None:
    from custom_components.fresh_air_advisor.diagnostics import async_get_config_entry_diagnostics

    entry = _room_entry(
        hass,
        {"persons": ["person.anna"]},
        notify_services=["notify.mobile_app_annas_phone"],
        ai_instructions="Address Anna and Michal by name.",
        notify_only_persons=["person.anna"],
    )
    await _setup(hass, entry)
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    text = str(diagnostics)
    for name in ("anna", "Anna", "michal", "Michal"):
        assert name not in text
    assert diagnostics["options"]["persons"] == "**REDACTED**"
    assert diagnostics["options"]["notify_services"] == "**REDACTED**"
    assert diagnostics["options"]["ai_instructions"] == "**REDACTED**"
    assert diagnostics["options"]["notify_only_persons"] == "**REDACTED**"
    room = next(iter(diagnostics["rooms"].values()))
    assert room["config"]["persons"] == "**REDACTED**"
    # the rest stays for troubleshooting
    assert room["config"]["temperature"] == "sensor.bed_t"
    assert diagnostics["options"]["need_threshold"] == 70
