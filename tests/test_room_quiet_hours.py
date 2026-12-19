"""Quiet hours of a room (#15): e.g. a kids' room that goes to bed earlier than the rest of the home."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.components import persistent_notification as pn
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.fresh_air_advisor.const import (
    CONF_AIRED_VIA,
    CONF_HUMIDITY,
    CONF_OWN_QUIET,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_TEMPERATURE,
    CONF_WINDOWS,
    DOMAIN,
    SUBENTRY_ROOM,
)

from .test_integration import OPTIONS, _kitchen, _setup, _tick, _weather

NOON = "2026-12-03 20:00:00+00:00"  # 12:00 in the test time zone
KIDS_QUIET = {CONF_OWN_QUIET: True, CONF_QUIET_START: "11:00:00", CONF_QUIET_END: "13:00:00"}


def _home(hass: HomeAssistant, bedroom: dict, *, hallway: bool = False, **options) -> MockConfigEntry:
    """Bedroom (the kids' room) and kitchen; optionally a hallway aired through the bedroom."""
    subentries = [
        ConfigSubentryData(
            subentry_type=SUBENTRY_ROOM,
            title="Ložnice",
            subentry_id="bedroom",
            unique_id=None,
            data={
                CONF_TEMPERATURE: "sensor.bed_t",
                CONF_HUMIDITY: "sensor.bed_h",
                CONF_WINDOWS: ["binary_sensor.bed_window"],
                **bedroom,
            },
        ),
        ConfigSubentryData(
            subentry_type=SUBENTRY_ROOM,
            title="Kuchyň",
            unique_id=None,
            data={
                CONF_TEMPERATURE: "sensor.kit_t",
                CONF_HUMIDITY: "sensor.kit_h",
                CONF_WINDOWS: ["binary_sensor.kit_window"],
            },
        ),
    ]
    if hallway:
        subentries.append(
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Chodba",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.hall_t",
                    CONF_HUMIDITY: "sensor.hall_h",
                    CONF_AIRED_VIA: ["bedroom"],
                },
            )
        )
    entry = MockConfigEntry(
        domain=DOMAIN, title="Větrání", options={**OPTIONS, **options}, subentries_data=subentries
    )
    entry.add_to_hass(hass)
    hass.states.async_set("binary_sensor.kit_window", "off")
    return entry


def _state(hass: HomeAssistant, entity_id: str) -> str:
    return hass.states.get(entity_id).state


def _local(hour: int) -> object:
    return dt_util.as_utc(dt_util.now().replace(hour=hour, minute=0, second=0, microsecond=0))


async def test_room_waits_for_its_quiet_hours_while_others_are_reminded(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = async_mock_service(hass, "notify", "family")
    entry = _home(hass, KIDS_QUIET, need_threshold=30)
    _kitchen(hass, 68)
    await _setup(hass, entry, rh_in=55, t_out=8)  # both need air, the bedroom is not urgent

    assert _state(hass, "binary_sensor.loznice_airing_recommended") == "off"
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["deferred_reason"] == "quiet_hours"
    assert need.attributes["deferred_until"] == _local(13)  # the room's own end, not the home's
    assert _state(hass, "binary_sensor.kuchyn_airing_recommended") == "on"
    assert len(calls) == 1
    assert "Kuchyň" in calls[0].data["message"] and "Ložnice" not in calls[0].data["message"]

    # the room's quiet hours are over: its reminder goes out
    freezer.move_to("2026-12-03 21:00:00+00:00")
    await _tick(hass, freezer)
    assert _state(hass, "binary_sensor.loznice_airing_recommended") == "on"
    assert "Ložnice" in calls[-1].data["message"]


async def test_urgent_room_is_recommended_but_not_reminded_in_its_quiet_hours(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = async_mock_service(hass, "notify", "family")
    entry = _home(hass, KIDS_QUIET, notify_persistent=True)
    _kitchen(hass, 45)
    await _setup(hass, entry, rh_in=75, t_out=8)  # close to the mould limit
    assert _state(hass, "binary_sensor.loznice_airing_recommended") == "on"
    assert not calls

    # another room's reminder does not list the sleeping room, nor does its copy in Home Assistant
    _kitchen(hass, 68)
    await _tick(hass, freezer)
    assert len(calls) == 1
    assert "Ložnice" not in calls[0].data["message"]
    shown = pn._async_get_or_create_notifications(hass)[f"{DOMAIN}_{entry.entry_id}"]
    assert "Kuchyň" in shown["message"] and "Ložnice" not in shown["message"]


async def test_without_postponing_the_room_is_only_held_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = async_mock_service(hass, "notify", "family")
    entry = _home(hass, KIDS_QUIET, quiet_defer=False)
    _kitchen(hass, 68)
    await _setup(hass, entry, rh_in=62, t_out=8)
    assert _state(hass, "binary_sensor.loznice_airing_recommended") == "on"
    assert hass.states.get("sensor.loznice_airing_need").attributes["deferred_until"] is None
    assert len(calls) == 1
    assert "Ložnice" not in calls[0].data["message"]


async def test_sleeping_room_does_not_join_as_near(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = async_mock_service(hass, "notify", "family")
    entry = _home(hass, KIDS_QUIET, quiet_defer=False)
    _kitchen(hass, 68)
    await _setup(hass, entry, rh_in=59, t_out=8)  # the bedroom is a little below the threshold
    need = float(_state(hass, "sensor.loznice_airing_need"))
    assert 55 <= need < 70
    assert len(calls) == 1
    assert "Ložnice" not in calls[0].data["message"]


async def test_home_quiet_hours_apply_to_the_other_rooms(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The home is quiet all day, the bedroom has its own (none: the same start and end)."""
    freezer.move_to(NOON)
    calls = async_mock_service(hass, "notify", "family")
    entry = _home(
        hass,
        {CONF_OWN_QUIET: True, CONF_QUIET_START: "00:00:00", CONF_QUIET_END: "00:00:00"},
        quiet_start="00:00:00",
        quiet_end="23:59:00",
        need_threshold=30,
    )
    _kitchen(hass, 55)
    await _setup(hass, entry, rh_in=55, t_out=8)
    assert _state(hass, "binary_sensor.loznice_airing_recommended") == "on"
    assert _state(hass, "binary_sensor.kuchyn_airing_recommended") == "off"
    kitchen = hass.states.get("sensor.kuchyn_airing_need")
    assert kitchen.attributes["deferred_until"] == dt_util.as_utc(
        dt_util.now().replace(hour=23, minute=59, second=0, microsecond=0)
    )
    assert len(calls) == 1
    assert "Ložnice" in calls[0].data["message"] and "Kuchyň" not in calls[0].data["message"]


async def test_switched_off_own_quiet_hours_are_ignored(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = async_mock_service(hass, "notify", "family")
    entry = _home(hass, KIDS_QUIET | {CONF_OWN_QUIET: False})
    _kitchen(hass, 45)
    await _setup(hass, entry, rh_in=68)
    assert _state(hass, "binary_sensor.loznice_airing_recommended") == "on"
    assert len(calls) == 1 and "Ložnice" in calls[0].data["message"]


async def test_room_aired_through_a_sleeping_room_waits(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    entry = _home(hass, KIDS_QUIET, hallway=True, quiet_defer=False)
    hass.states.async_set("sensor.hall_t", "22", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.hall_h", "68", {"unit_of_measurement": "%"})
    _kitchen(hass, 45)
    await _setup(hass, entry, rh_in=45, t_out=8)  # only the hallway needs air
    assert _state(hass, "binary_sensor.chodba_airing_recommended") == "on"
    assert _state(hass, "binary_sensor.loznice_airing_recommended") == "off"
    assert hass.states.get("sensor.loznice_airing_need").attributes.get("via_rooms") in (None, [])

    freezer.move_to("2026-12-03 21:00:00+00:00")
    await _tick(hass, freezer)
    assert _state(hass, "binary_sensor.loznice_airing_recommended") == "on"


async def _room_form(hass: HomeAssistant, entry: MockConfigEntry) -> dict:
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    return result


def _quiet_fields(result: dict) -> dict:
    schema = result["data_schema"].schema
    marker = next(m for m in schema if m.schema == "quiet_hours")
    return {m.schema: m for m in schema[marker].schema.schema}, schema[marker].options


async def test_room_form_offers_the_home_quiet_hours(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    entry = _home(hass, {}, quiet_start="21:30:00", quiet_end="06:30:00")
    await _setup(hass, entry)
    result = await _room_form(hass, entry)
    fields, options = _quiet_fields(result)
    assert options["collapsed"] is True
    assert fields[CONF_OWN_QUIET].default() is False
    assert fields[CONF_QUIET_START].default() == "21:30:00"
    assert fields[CONF_QUIET_END].default() == "06:30:00"

    # own quiet hours switched off: the times are not stored (the home's apply)
    base = {"name": "Pracovna", CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        base
        | {"quiet_hours": {CONF_OWN_QUIET: False, CONF_QUIET_START: "19:00:00", CONF_QUIET_END: "07:00:00"}},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    room = next(s for s in entry.subentries.values() if s.title == "Pracovna")
    assert dict(room.data) == {CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h"}

    result = await _room_form(hass, entry)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        base
        | {"name": "Dětský pokoj"}
        | {"quiet_hours": {CONF_OWN_QUIET: True, CONF_QUIET_START: "19:00:00", CONF_QUIET_END: "07:00:00"}},
    )
    room = next(s for s in entry.subentries.values() if s.title == "Dětský pokoj")
    assert room.data[CONF_OWN_QUIET] is True
    assert (room.data[CONF_QUIET_START], room.data[CONF_QUIET_END]) == ("19:00:00", "07:00:00")


async def test_room_form_shows_own_quiet_hours(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    entry = _home(hass, KIDS_QUIET)
    await _setup(hass, entry)
    result = await entry.start_subentry_reconfigure_flow(hass, "bedroom")
    fields, options = _quiet_fields(result)
    assert options["collapsed"] is False
    assert fields[CONF_OWN_QUIET].default() is True
    assert fields[CONF_QUIET_START].default() == "11:00:00"
    assert fields[CONF_QUIET_END].default() == "13:00:00"

    # switched off again: back to the home's quiet hours
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "name": "Ložnice",
            CONF_TEMPERATURE: "sensor.bed_t",
            CONF_HUMIDITY: "sensor.bed_h",
            "quiet_hours": {CONF_OWN_QUIET: False, CONF_QUIET_START: "11:00:00", CONF_QUIET_END: "13:00:00"},
        },
    )
    assert result["type"] is FlowResultType.ABORT
    assert CONF_OWN_QUIET not in entry.subentries["bedroom"].data
    assert CONF_QUIET_START not in entry.subentries["bedroom"].data


async def test_quiet_hours_end_tomorrow_when_already_past(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Own quiet hours over midnight (11:00 - 10:00): the end is tomorrow morning."""
    freezer.move_to(NOON)
    entry = _home(
        hass,
        {CONF_OWN_QUIET: True, CONF_QUIET_START: "11:00:00", CONF_QUIET_END: "10:00:00"},
        need_threshold=30,
    )
    _kitchen(hass, 45)
    await _setup(hass, entry, rh_in=55, t_out=8)
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["deferred_until"] == _local(10) + timedelta(days=1)


async def test_weather_plan_skips_the_room_quiet_hours(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Drier air from 14:00, but the room is quiet 13:30 - 15:00: it waits until 15:00."""
    freezer.move_to("2026-12-03 20:20:00+00:00")  # 12:20 in the test time zone
    start, _ = _weather(hass, [(8, 90, "cloudy"), (8, 90, "cloudy"), (8, 60, "sunny"), (8, 60, "sunny")])
    entry = _home(
        hass,
        {CONF_OWN_QUIET: True, CONF_QUIET_START: "13:30:00", CONF_QUIET_END: "15:00:00"},
        weather="weather.home",
        need_threshold=30,
    )
    _kitchen(hass, 45)
    await _setup(hass, entry, rh_in=58, t_out=8)  # needs drying, not urgent
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["deferred_reason"] == "drier"
    assert need.attributes["deferred_until"] == start + timedelta(hours=3)
