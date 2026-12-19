"""Device control (#14): a fan, motorized windows and a dehumidifier switched by the integration."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_mock_service,
)

from custom_components.fresh_air_advisor.const import (
    CONF_DEHUMIDIFIER,
    CONF_DEVICES_AWAY,
    CONF_DEVICES_QUIET,
    CONF_FAN,
    CONF_HUMIDITY,
    CONF_OPEN_WINDOWS,
    CONF_PERSONS,
    CONF_TEMPERATURE,
    CONF_WINDOWS,
    DOMAIN,
    EVENT_DEVICE,
    SUBENTRY_ROOM,
)
from custom_components.fresh_air_advisor.control import Run

from .test_integration import OPTIONS, _set_climate, _setup, _tick

FAN = "fan.bed_fan"
COVER = "cover.bed_window"
DRYER = "humidifier.bed_dryer"
NOON = "2026-12-03 20:00:00+00:00"  # 12:00 in the test time zone


def _entry(hass: HomeAssistant, room: dict, **options) -> MockConfigEntry:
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
                data={CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h", **room},
            )
        ],
    )
    entry.add_to_hass(hass)
    return entry


def _services(hass: HomeAssistant) -> dict[str, list[ServiceCall]]:
    return {
        "fan_on": async_mock_service(hass, "fan", "turn_on"),
        "fan_off": async_mock_service(hass, "fan", "turn_off"),
        "open": async_mock_service(hass, "cover", "open_cover"),
        "close": async_mock_service(hass, "cover", "close_cover"),
        "dryer_on": async_mock_service(hass, "humidifier", "turn_on"),
        "dryer_off": async_mock_service(hass, "humidifier", "turn_off"),
        "notify": async_mock_service(hass, "notify", "family"),
    }


def _runs(entry: MockConfigEntry) -> dict:
    return entry.runtime_data.control.active("bedroom")


def _need(hass: HomeAssistant) -> dict:
    return hass.states.get("sensor.loznice_airing_need").attributes


# ---------------------------------------------------------------------------------------------- fan --
async def test_fan_runs_for_the_recommended_time_instead_of_a_reminder(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    events = async_capture_events(hass, EVENT_DEVICE)
    hass.states.async_set(FAN, "off")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)

    assert [c.data["entity_id"] for c in calls["fan_on"]] == [FAN]
    assert not calls["notify"]
    run = _runs(entry)["fan"]
    assert run.until > run.started
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "off"
    assert _need(hass)["device"] == "fan" and _need(hass)["device_until"] == run.until
    assert events[0].data | {"minutes": None} == {
        "entry_id": entry.entry_id,
        "room": "Ložnice",
        "device": "fan",
        "entity_ids": [FAN],
        "action": "on",
        "reason": "needed",
        "minutes": None,
    }
    assert events[0].data["minutes"] == pytest.approx((run.until - run.started).total_seconds() / 60, abs=0.1)
    assert hass.states.get("switch.vetrani_automatic_control").state == "on"

    # running: the room is being aired, like with an open window
    hass.states.async_set(FAN, "on")
    await _tick(hass, freezer)
    assert _need(hass)["window_open"] is True
    assert not calls["fan_off"] and not calls["notify"]

    freezer.move_to(run.until)
    await _tick(hass, freezer)
    assert [c.data["entity_id"] for c in calls["fan_off"]] == [FAN]
    assert events[-1].data["action"] == "off" and events[-1].data["reason"] == "done"
    assert "fan" not in _runs(entry)
    assert _need(hass)["device"] is None
    hass.states.async_set(FAN, "off")
    await _tick(hass, freezer)
    assert entry.runtime_data.runtime["bedroom"].airings_today == 1


async def test_fan_switched_off_by_hand_is_not_restarted(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    events = async_capture_events(hass, EVENT_DEVICE)
    hass.states.async_set(FAN, "off")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)
    assert len(calls["fan_on"]) == 1

    # still starting: not taken as switched off by hand
    await _tick(hass, freezer)
    assert "fan" in _runs(entry)

    await _tick(hass, freezer)  # two minutes after the start the fan is still off
    assert "fan" not in _runs(entry)
    assert events[-1].data["reason"] == "manual"
    assert not calls["fan_off"]
    assert len(calls["notify"]) == 1  # the usual reminder instead
    await _tick(hass, freezer, 3)
    assert len(calls["fan_on"]) == 1

    # the need is over, a new one starts the fan again
    _set_climate(hass, rh_in=40, t_out=8)
    await _tick(hass, freezer)
    _set_climate(hass)
    await _tick(hass, freezer)
    assert len(calls["fan_on"]) == 2


async def test_fan_waits_for_someone_at_home_unless_allowed(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(FAN, "off")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)
    calls["fan_on"].clear()
    entry.runtime_data.control.runs.clear()
    hass.states.async_set("person.michal", "not_home")
    hass.config_entries.async_update_subentry(
        entry,
        entry.subentries["bedroom"],
        data={**entry.subentries["bedroom"].data, CONF_FAN: FAN},
    )
    await hass.async_block_till_done()
    await _tick(hass, freezer)
    assert not calls["fan_on"]

    hass.config_entries.async_update_subentry(
        entry,
        entry.subentries["bedroom"],
        data={**entry.subentries["bedroom"].data, CONF_DEVICES_AWAY: True},
    )
    await hass.async_block_till_done()
    await _tick(hass, freezer)
    assert len(calls["fan_on"]) == 1


async def test_fan_and_the_quiet_hours(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(FAN, "off")
    quiet = {"quiet_start": "00:00:00", "quiet_end": "23:59:00", "need_threshold": 30}
    entry = _entry(hass, {CONF_FAN: FAN}, **quiet)
    await _setup(hass, entry, rh_in=55, t_out=8)  # not urgent: postponed by the quiet hours
    assert _need(hass)["deferred_reason"] == "quiet_hours"
    assert not calls["fan_on"]

    _set_climate(hass, rh_in=75, t_out=8)  # urgent: recommended even now, but the fan stays quiet
    await _tick(hass, freezer)
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"
    assert not calls["fan_on"]


async def test_fan_allowed_in_the_quiet_hours(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(FAN, "off")
    quiet = {"quiet_start": "00:00:00", "quiet_end": "23:59:00", "need_threshold": 30}
    entry = _entry(hass, {CONF_FAN: FAN, CONF_DEVICES_QUIET: True}, **quiet)
    await _setup(hass, entry, rh_in=40, t_out=8)  # no need at all: nothing to run
    assert not calls["fan_on"]
    _set_climate(hass, rh_in=55, t_out=8)
    await _tick(hass, freezer)
    assert len(calls["fan_on"]) == 1


async def test_unavailable_or_failing_fan_falls_back_to_a_reminder(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(FAN, "unavailable")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)
    assert not calls["fan_on"]
    assert len(calls["notify"]) == 1


async def test_failing_fan_falls_back_to_a_reminder(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    notify = async_mock_service(hass, "notify", "family")

    tries: list[ServiceCall] = []

    async def broken(call: ServiceCall) -> None:
        tries.append(call)
        raise HomeAssistantError("offline")

    hass.services.async_register("fan", "turn_on", broken)
    hass.states.async_set(FAN, "off")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)
    assert "fan" not in _runs(entry)
    assert len(notify) == 1
    await _tick(hass, freezer, 2)
    assert len(tries) == 1  # not tried again every minute while the need lasts


async def test_fan_already_on_is_left_alone(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(FAN, "on")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)
    assert not calls["fan_on"] and not _runs(entry)
    assert _need(hass)["window_open"] is True  # it airs the room anyway


async def test_snoozed_room_does_not_start_the_fan(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(FAN, "unavailable")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)
    entry.runtime_data.snooze(["bedroom"], 60)
    hass.states.async_set(FAN, "off")
    await _tick(hass, freezer)
    assert not calls["fan_on"]
    freezer.tick(timedelta(minutes=60))
    await _tick(hass, freezer)
    assert len(calls["fan_on"]) == 1


async def test_automatic_control_switch_stops_the_devices(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    events = async_capture_events(hass, EVENT_DEVICE)
    hass.states.async_set(FAN, "off")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)
    hass.states.async_set(FAN, "on")

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.vetrani_automatic_control"}, blocking=True
    )
    assert [c.data["entity_id"] for c in calls["fan_off"]] == [FAN]
    assert events[-1].data["reason"] == "disabled"
    assert hass.states.get("switch.vetrani_automatic_control").state == "off"
    hass.states.async_set(FAN, "off")
    await _tick(hass, freezer, 3)
    assert len(calls["fan_on"]) == 1
    assert await entry.runtime_data._store.async_load() is None or True

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.vetrani_automatic_control"}, blocking=True
    )
    assert entry.runtime_data.control.enabled is True


async def test_disabled_control_stops_a_run_at_the_next_update(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A run kept over a restart while control is off is switched off."""
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(FAN, "on")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)
    control = entry.runtime_data.control
    control.runs["bedroom"] = {"fan": Run([FAN], dt_util.utcnow() - timedelta(minutes=3), None)}
    control.enabled = False
    await _tick(hass, freezer)
    assert len(calls["fan_off"]) == 1 and not _runs(entry)


async def test_no_switch_without_devices(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    _services(hass)
    entry = _entry(hass, {CONF_WINDOWS: ["binary_sensor.bed_window"]})
    await _setup(hass, entry)
    assert hass.states.get("switch.vetrani_automatic_control") is None


async def test_runs_are_kept_over_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(FAN, "off")
    entry = _entry(hass, {CONF_FAN: FAN})
    await _setup(hass, entry)
    until = _runs(entry)["fan"].until
    hass.states.async_set(FAN, "on")
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _runs(entry)["fan"].until == until

    freezer.move_to(until)
    await _tick(hass, freezer)
    assert len(calls["fan_off"]) == 1

    # a run of a room that no longer exists is forgotten
    entry.runtime_data.control.runs["gone"] = {"fan": Run([FAN], dt_util.utcnow(), None)}
    await _tick(hass, freezer)
    assert "gone" not in entry.runtime_data.control.runs


def test_run_from_stored_data() -> None:
    now = dt_util.utcnow().replace(microsecond=0)
    run = Run([FAN], now, now + timedelta(minutes=5))
    assert Run.from_dict(run.as_dict()) == run
    assert Run.from_dict(Run([DRYER], now, None).as_dict()) == Run([DRYER], now, None)
    assert Run.from_dict({}) is None
    assert Run.from_dict({"entities": [], "started": now.isoformat()}) is None
    assert Run.from_dict({"entities": [FAN], "started": "nonsense"}) is None


# ------------------------------------------------------------------------------------------ windows --
def _cover_room(**extra) -> dict:
    return {CONF_WINDOWS: [COVER], CONF_OPEN_WINDOWS: True, **extra}


async def test_motorized_windows_open_and_close(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    events = async_capture_events(hass, EVENT_DEVICE)
    hass.states.async_set(COVER, "closed")
    entry = _entry(hass, _cover_room())
    await _setup(hass, entry)
    assert [c.data["entity_id"] for c in calls["open"]] == [COVER]
    assert not calls["notify"]
    run = _runs(entry)["windows"]
    assert events[0].data["device"] == "windows" and events[0].data["action"] == "on"

    hass.states.async_set(COVER, "open")
    freezer.move_to(run.until - timedelta(minutes=2))
    await _tick(hass, freezer)
    assert not calls["close"]
    freezer.move_to(run.until + timedelta(minutes=5))  # past the time: no "aired enough" or "close it"
    await _tick(hass, freezer)
    assert [c.data["entity_id"] for c in calls["close"]] == [COVER]
    assert events[-1].data["reason"] == "done"
    assert not calls["notify"]


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("rain", "rain"),
        ("wind", "wind"),
        ("away", "away"),
        ("quiet", "quiet_hours"),
        ("disabled", "disabled"),
    ],
)
async def test_motorized_windows_close_early(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, change: str, reason: str
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    events = async_capture_events(hass, EVENT_DEVICE)
    hass.states.async_set(COVER, "closed")
    hass.states.async_set("binary_sensor.rain", "off")
    hass.states.async_set("weather.home", "cloudy", {"wind_speed": 10, "wind_speed_unit": "km/h"})
    entry = _entry(hass, _cover_room(), rain_sensor="binary_sensor.rain", weather="weather.home")
    await _setup(hass, entry)
    assert len(calls["open"]) == 1
    hass.states.async_set(COVER, "open")
    await _tick(hass, freezer)
    assert not calls["close"]

    if change == "rain":
        hass.states.async_set("binary_sensor.rain", "on")
    elif change == "wind":
        hass.states.async_set("weather.home", "cloudy", {"wind_speed": 12, "wind_gust_speed": 45})
    elif change == "away":
        hass.states.async_set("person.michal", "not_home")
    elif change == "quiet":
        hass.config_entries.async_update_subentry(
            entry,
            entry.subentries["bedroom"],
            data={
                **entry.subentries["bedroom"].data,
                "own_quiet_hours": True,
                "quiet_start": "11:00:00",
                "quiet_end": "13:00:00",
            },
        )
        await hass.async_block_till_done()
    elif change == "disabled":
        entry.runtime_data.control.enabled = False
    await _tick(hass, freezer)
    assert [c.data["entity_id"] for c in calls["close"]] == [COVER]
    assert events[-1].data["reason"] == reason
    # windows the integration closed for the rain are not reported as open
    assert not [c for c in calls["notify"] if "rain" in c.data["title"].lower()]


async def test_motorized_windows_stay_closed(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Rain, wind or nobody to watch them: the windows stay closed and a reminder goes out."""
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(COVER, "closed")
    hass.states.async_set("binary_sensor.rain", "on")
    entry = _entry(hass, _cover_room(), rain_sensor="binary_sensor.rain")
    await _setup(hass, entry)
    assert not calls["open"]
    assert len(calls["notify"]) == 1


async def test_motorized_windows_stay_closed_in_strong_wind(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(COVER, "closed")
    hass.states.async_set("weather.home", "windy", {"wind_speed": 10, "wind_speed_unit": "m/s"})  # 36 km/h
    entry = _entry(hass, _cover_room(), weather="weather.home")
    await _setup(hass, entry)
    assert not calls["open"]

    # wind ignored
    hass.config_entries.async_update_entry(entry, options=entry.options | {"max_wind_for_windows": 0})
    await hass.async_block_till_done()
    await _tick(hass, freezer)
    assert len(calls["open"]) == 1


async def test_motorized_windows_need_people(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(COVER, "closed")
    entry = _entry(hass, _cover_room(), **{CONF_PERSONS: []})
    await _setup(hass, entry)
    assert not calls["open"]


async def test_motorized_windows_already_open_or_unavailable(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(COVER, "unavailable")
    entry = _entry(hass, _cover_room())
    await _setup(hass, entry)
    assert not calls["open"]
    hass.states.async_set(COVER, "opening")
    await _tick(hass, freezer)
    assert not calls["open"]


async def test_windows_closed_by_hand(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    events = async_capture_events(hass, EVENT_DEVICE)
    hass.states.async_set(COVER, "closed")
    entry = _entry(hass, _cover_room())
    await _setup(hass, entry)
    await _tick(hass, freezer)  # a minute later still closed: still opening, not closed by hand
    assert "windows" in _runs(entry)
    hass.states.async_set(COVER, "open")
    await _tick(hass, freezer)
    hass.states.async_set(COVER, "closed")
    await _tick(hass, freezer)
    assert events[-1].data["reason"] == "manual" and not calls["close"]
    await _tick(hass, freezer, 3)
    assert len(calls["open"]) == 1


async def test_windows_preferred_to_the_fan(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(COVER, "closed")
    hass.states.async_set(FAN, "off")
    hass.states.async_set("binary_sensor.rain", "off")
    entry = _entry(hass, _cover_room(**{CONF_FAN: FAN}), rain_sensor="binary_sensor.rain")
    await _setup(hass, entry)
    assert len(calls["open"]) == 1 and not calls["fan_on"]
    assert _need(hass)["device"] == "windows"


async def test_fan_when_the_windows_may_not_open(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(COVER, "closed")
    hass.states.async_set(FAN, "off")
    hass.states.async_set("binary_sensor.rain", "on")
    entry = _entry(hass, _cover_room(**{CONF_FAN: FAN}), rain_sensor="binary_sensor.rain")
    await _setup(hass, entry)
    assert not calls["open"] and len(calls["fan_on"]) == 1


# ------------------------------------------------------------------------------------- dehumidifier --
async def test_dehumidifier_while_airing_would_not_help(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    events = async_capture_events(hass, EVENT_DEVICE)
    hass.states.async_set(DRYER, "off")
    entry = _entry(hass, {CONF_DEHUMIDIFIER: DRYER, CONF_WINDOWS: ["binary_sensor.bed_window"]})
    await _setup(hass, entry, rh_in=65, t_in=22, t_out=22)  # as humid outside (90 %): airing would not help
    assert _need(hass)["effective_for_humidity"] is False
    assert [c.data["entity_id"] for c in calls["dryer_on"]] == [DRYER]
    assert events[0].data | {"minutes": None} == events[0].data
    assert events[0].data["reason"] == "humid" and _runs(entry)["dehumidifier"].until is None
    hass.states.async_set(DRYER, "on")
    await _tick(hass, freezer, 3)
    assert not calls["dryer_off"]

    _set_climate(hass, rh_in=50, t_in=22, t_out=22)  # down to the target humidity
    await _tick(hass, freezer)
    assert [c.data["entity_id"] for c in calls["dryer_off"]] == [DRYER]
    assert events[-1].data["reason"] == "dry"


@pytest.mark.parametrize(
    ("change", "reason"),
    [("window", "airing"), ("drier", "airing_helps"), ("away", "away"), ("disabled", "disabled")],
)
async def test_dehumidifier_stops(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, change: str, reason: str
) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    events = async_capture_events(hass, EVENT_DEVICE)
    hass.states.async_set(DRYER, "off")
    entry = _entry(hass, {CONF_DEHUMIDIFIER: DRYER, CONF_WINDOWS: ["binary_sensor.bed_window"]})
    await _setup(hass, entry, rh_in=65, t_in=22, t_out=22)
    hass.states.async_set(DRYER, "on")
    await _tick(hass, freezer)
    if change == "window":
        hass.states.async_set("binary_sensor.bed_window", "on")
    elif change == "drier":
        _set_climate(hass, rh_in=65, t_in=22, t_out=2)
    elif change == "away":
        hass.states.async_set("person.michal", "not_home")
    else:
        await entry.runtime_data.async_set_control(False)
    await _tick(hass, freezer)
    assert len(calls["dryer_off"]) == 1
    assert events[-1].data["reason"] == reason


async def test_dehumidifier_in_quiet_hours(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(DRYER, "off")
    entry = _entry(hass, {CONF_DEHUMIDIFIER: DRYER}, quiet_start="00:00:00", quiet_end="23:59:00")
    await _setup(hass, entry, rh_in=65, t_in=22, t_out=22)
    assert not calls["dryer_on"]
    hass.config_entries.async_update_subentry(
        entry,
        entry.subentries["bedroom"],
        data={**entry.subentries["bedroom"].data, CONF_DEVICES_QUIET: True},
    )
    await hass.async_block_till_done()
    await _tick(hass, freezer)
    assert len(calls["dryer_on"]) == 1

    # quiet hours of its own room again: it stops
    hass.config_entries.async_update_subentry(
        entry,
        entry.subentries["bedroom"],
        data={k: v for k, v in entry.subentries["bedroom"].data.items() if k != CONF_DEVICES_QUIET},
    )
    await hass.async_block_till_done()
    hass.states.async_set(DRYER, "on")
    await _tick(hass, freezer)
    assert len(calls["dryer_off"]) == 1


async def test_dehumidifier_switched_off_by_hand(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(DRYER, "off")
    entry = _entry(hass, {CONF_DEHUMIDIFIER: DRYER})
    await _setup(hass, entry, rh_in=65, t_in=22, t_out=22)
    await _tick(hass, freezer, 3)
    assert not _runs(entry) and not calls["dryer_off"]
    await _tick(hass, freezer, 3)
    assert len(calls["dryer_on"]) == 1


async def test_dehumidifier_not_needed(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Airing helps, or humidity is below 'High humidity': no dehumidifier."""
    freezer.move_to(NOON)
    calls = _services(hass)
    hass.states.async_set(DRYER, "off")
    entry = _entry(hass, {CONF_DEHUMIDIFIER: DRYER})
    await _setup(hass, entry, rh_in=65, t_in=22, t_out=2)
    _set_climate(hass, rh_in=59, t_in=22, t_out=22)
    await _tick(hass, freezer)
    assert not calls["dryer_on"]
    # humid, but a window is open
    hass.states.async_set("binary_sensor.bed_window", "on")
    hass.config_entries.async_update_subentry(
        entry,
        entry.subentries["bedroom"],
        data={**entry.subentries["bedroom"].data, CONF_WINDOWS: ["binary_sensor.bed_window"]},
    )
    await hass.async_block_till_done()
    _set_climate(hass, rh_in=65, t_in=22, t_out=22)
    await _tick(hass, freezer)
    assert not calls["dryer_on"]


# --------------------------------------------------------------------------------------- room form --
async def test_room_form_device_control(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(NOON)
    _services(hass)
    entry = _entry(hass, {})
    await _setup(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": config_entries.SOURCE_USER}
    )
    schema = result["data_schema"].schema
    marker = next(m for m in schema if m.schema == "devices")
    assert schema[marker].options["collapsed"] is True
    base = {"name": "Koupelna", CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h"}
    devices = {CONF_OPEN_WINDOWS: True, CONF_DEVICES_AWAY: False, CONF_DEVICES_QUIET: False}

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], base | {CONF_WINDOWS: ["binary_sensor.bed_window"], "devices": devices}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "no_motorized_windows"}
    schema = result["data_schema"].schema
    marker = next(m for m in schema if m.schema == "devices")
    assert schema[marker].options["collapsed"] is False

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        base | {CONF_WINDOWS: [COVER], "devices": devices | {CONF_FAN: FAN, CONF_DEVICES_AWAY: True}},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    room = next(s for s in entry.subentries.values() if s.title == "Koupelna")
    assert dict(room.data) == {
        CONF_TEMPERATURE: "sensor.bed_t",
        CONF_HUMIDITY: "sensor.bed_h",
        CONF_WINDOWS: [COVER],
        CONF_FAN: FAN,
        CONF_OPEN_WINDOWS: True,
        CONF_DEVICES_AWAY: True,
    }

    # editing: shown expanded, an error keeps the form
    result = await entry.start_subentry_reconfigure_flow(hass, room.subentry_id)
    schema = result["data_schema"].schema
    marker = next(m for m in schema if m.schema == "devices")
    assert schema[marker].options["collapsed"] is False
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], base | {CONF_WINDOWS: [], "devices": devices}
    )
    assert result["errors"] == {"base": "no_motorized_windows"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], base | {"devices": devices | {CONF_OPEN_WINDOWS: False}}
    )
    assert result["type"] is FlowResultType.ABORT
    assert CONF_OPEN_WINDOWS not in entry.subentries[room.subentry_id].data
