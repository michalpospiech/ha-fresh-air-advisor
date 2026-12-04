"""Air out before the usual departure (presence history patched, no recorder)."""

from __future__ import annotations

from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.fresh_air_advisor.const import (
    CONF_HUMIDITY,
    CONF_PERSONS,
    CONF_TEMPERATURE,
    DOMAIN,
    SUBENTRY_ROOM,
)
from custom_components.fresh_air_advisor.coordinator import VentilationCoordinator

from .test_integration import OPTIONS, _set_climate

TODAY = datetime(2026, 12, 3)  # Thursday, local time


def _local(day: datetime, hour: int, minute: int = 0) -> datetime:
    return day.replace(hour=hour, minute=minute, tzinfo=dt_util.get_default_time_zone())


def _workdays(
    leave: tuple[int, int] = (7, 30), back: tuple[int, int] = (16, 30)
) -> list[tuple[datetime, str]]:
    """Ten days before TODAY: away on workdays, home on weekends."""
    changes = [(_local(TODAY - timedelta(days=11), 20), "home")]
    for offset in range(10, 0, -1):
        day = TODAY - timedelta(days=offset)
        if day.weekday() < 5:
            changes += [(_local(day, *leave), "not_home"), (_local(day, *back), "home")]
    return [(dt_util.as_utc(when), state) for when, state in changes]


def _history(history: dict[str, list[tuple[datetime, str]]] | Exception):
    async def fake(self, start, end, entity_ids):
        if isinstance(history, Exception):
            raise history
        return {entity_id: history[entity_id] for entity_id in entity_ids if entity_id in history}

    return patch.object(VentilationCoordinator, "_presence_history", fake)


async def _setup(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    history: dict | Exception,
    room: dict | None = None,
    **options,
) -> MockConfigEntry:
    freezer.move_to(_local(TODAY, 6, 40))
    await async_setup_component(hass, "persistent_notification", {})
    hass.states.async_set("person.michal", "home")
    hass.states.async_set("person.jana", "home")
    _set_climate(hass, rh_in=50, t_out=5)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        version=1,
        minor_version=2,
        options=OPTIONS | options,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h"} | (room or {}),
            )
        ],
    )
    entry.add_to_hass(hass)
    with _history(history):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def _stale(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, entry: MockConfigEntry, minutes: float
) -> None:
    coordinator = entry.runtime_data
    coordinator.runtime[next(iter(coordinator.rooms))].occupied_minutes = minutes
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def _recommended(hass: HomeAssistant) -> bool:
    return hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"


async def test_before_leaving(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    notify = async_mock_service(hass, "notify", "family")
    entry = await _setup(hass, freezer, {"person.michal": _workdays()})
    departure = hass.states.get("sensor.vetrani_usual_departure")
    assert departure.state == dt_util.as_utc(_local(TODAY, 7, 30)).isoformat()
    assert departure.attributes == departure.attributes | {
        "status": "ok",
        "workday_departure": "07:30",
        "workday_return": "16:30",
        "workday_days": "8/8",
        "other_departure": None,
        "other_return": None,
        "other_days": None,
    }

    # stale air due at about 9:00, after leaving: an empty room does not get stale
    await _stale(hass, freezer, entry, 70.0)
    assert not _recommended(hass)
    # due at about 7:10, before leaving at 7:30
    await _stale(hass, freezer, entry, 180.0)
    assert _recommended(hass)
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["before_leaving"] is True
    assert need.attributes["back_at"] == dt_util.as_utc(_local(TODAY, 16, 30))
    assert need.attributes["reasons_text"] == ["before you leave"]
    assert notify[-1].data["title"] == "Air out before you leave 🚪"
    assert notify[-1].data["message"].startswith("Ložnice: ")


async def test_before_leaving_notification_can_be_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    notify = async_mock_service(hass, "notify", "family")
    entry = await _setup(hass, freezer, {"person.michal": _workdays()}, notify_types=["recommendation"])
    await _stale(hass, freezer, entry, 180.0)
    assert _recommended(hass)
    assert not notify


async def test_lead_time(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, freezer, {"person.michal": _workdays(leave=(8, 0))}, leave_lead_minutes=30)
    await _stale(hass, freezer, entry, 200.0)
    assert not _recommended(hass)  # 6:42, leaving at 8:00 is more than 30 minutes ahead
    freezer.move_to(_local(TODAY, 7, 30))
    await _stale(hass, freezer, entry, 200.0)
    assert _recommended(hass)


async def test_room_people_and_workday_sensor(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    history = {"person.michal": _workdays(), "person.jana": [(dt_util.utcnow() - timedelta(days=20), "home")]}
    hass.states.async_set("binary_sensor.workday", "on")
    entry = await _setup(
        hass, freezer, history, room={CONF_PERSONS: ["person.jana"]}, workday_entity="binary_sensor.workday"
    )
    # Jana is always home: her room is not recommended before Michal leaves
    await _stale(hass, freezer, entry, 180.0)
    assert not _recommended(hass)
    assert hass.states.get("sensor.vetrani_usual_departure").attributes["workday_departure"] == "07:30"

    # a holiday: no usual departure today
    hass.states.async_set("binary_sensor.workday", "off")
    await _stale(hass, freezer, entry, 180.0)
    departure = hass.states.get("sensor.vetrani_usual_departure").state
    assert departure == dt_util.as_utc(_local(TODAY + timedelta(days=1), 7, 30)).isoformat()


async def test_holidays_in_the_history(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    # the workday sensor was off on four of the past workdays (Christmas...) and on on the weekend
    workday = [(dt_util.as_utc(_local(TODAY - timedelta(days=11), 0)), "off")]
    workday += [(dt_util.as_utc(_local(TODAY - timedelta(days=3), 0)), "on")]
    entry = await _setup(
        hass,
        freezer,
        {"person.michal": _workdays(), "binary_sensor.workday": workday},
        workday_entity="binary_sensor.workday",
    )
    usual = hass.states.get("sensor.vetrani_usual_departure").attributes
    # 7 "other" days with 5 departures at 7:30, 3 workdays all at 7:30
    assert (usual["workday_days"], usual["other_days"]) == ("3/3", "5/7")
    assert entry.runtime_data.routine_status == "ok"


@pytest.mark.parametrize(
    ("history", "options", "status"),
    [
        (HomeAssistantError("no recorder"), {}, "no_history"),
        ({"person.michal": [(datetime(2026, 11, 1, tzinfo=dt_util.UTC), "home")]}, {}, "irregular"),
        ({}, {"persons": []}, "no_people"),
        ({}, {"leave_lead_minutes": 0}, "off"),
    ],
)
async def test_routine_status(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, history, options: dict, status: str
) -> None:
    entry = await _setup(hass, freezer, history, **options)
    assert hass.states.get("sensor.vetrani_usual_departure").attributes["status"] == status
    assert hass.states.get("sensor.vetrani_usual_departure").state == "unknown"
    await _stale(hass, freezer, entry, 180.0)
    assert not _recommended(hass)


async def test_history_is_read_every_night(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, freezer, {})
    assert entry.runtime_data.routine_status == "irregular"
    with _history({"person.michal": _workdays()}):
        freezer.move_to(_local(TODAY + timedelta(days=1), 3, 17))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert entry.runtime_data.routine_status == "ok"
