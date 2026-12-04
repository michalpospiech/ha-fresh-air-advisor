"""Air out before the usual departure, with the presence history from a real recorder.

The recorder fixture of pytest-homeassistant-custom-component fails on Python 3.14
(NameError while auto-speccing a recorder function), so these run with the oldest
supported Home Assistant only; test_departure.py covers the rest without the recorder.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.recorder import Recorder
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.fresh_air_advisor.const import (
    CONF_HUMIDITY,
    CONF_TEMPERATURE,
    CONF_WINDOWS,
    DOMAIN,
    SUBENTRY_ROOM,
)

from .test_integration import OPTIONS, _set_climate

pytestmark = pytest.mark.skipif(sys.version_info >= (3, 14), reason="recorder fixture breaks on Python 3.14")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(recorder_mock: Recorder, enable_custom_integrations: None) -> None:
    """The recorder has to start before Home Assistant (overrides the fixture in conftest.py)."""


def _local(day: datetime, hour: int, minute: int = 0) -> datetime:
    return day.replace(hour=hour, minute=minute, second=0, microsecond=0)


async def _history(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, today: datetime, days: int = 10
) -> None:
    """Workdays: away 7:30-16:30 (local), weekends at home."""
    for offset in range(days, 0, -1):
        day = today - timedelta(days=offset)
        if day.weekday() >= 5:
            continue
        freezer.move_to(_local(day, 7, 30))
        hass.states.async_set("person.michal", "not_home")
        await hass.async_block_till_done()
        freezer.move_to(_local(day, 16, 30))
        hass.states.async_set("person.michal", "home")
        await hass.async_block_till_done()
    await async_wait_recording_done(hass)


async def test_air_out_before_the_usual_departure(
    recorder_mock: Recorder, hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    tz = dt_util.get_default_time_zone()
    today = datetime(2026, 12, 3, tzinfo=tz)  # Thursday
    freezer.move_to(_local(today - timedelta(days=11), 20))
    hass.states.async_set("person.michal", "home")
    await _history(hass, freezer, today)

    freezer.move_to(_local(today, 6, 40))
    notify = async_mock_service(hass, "notify", "family")
    await async_setup_component(hass, "persistent_notification", {})
    hass.states.async_set("person.michal", "home")
    hass.states.async_set("binary_sensor.bed_window", "off")
    _set_climate(hass, rh_in=50, t_out=5)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        version=1,
        minor_version=2,
        options=OPTIONS,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_WINDOWS: ["binary_sensor.bed_window"],
                },
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    departure = hass.states.get("sensor.vetrani_usual_departure")
    assert departure.state == dt_util.as_utc(_local(today, 7, 30)).isoformat()
    assert departure.attributes["status"] == "ok"
    assert departure.attributes["workday_departure"] == "07:30"
    assert departure.attributes["workday_return"] == "16:30"
    assert departure.attributes["workday_days"] == "8/8"
    assert departure.attributes["other_departure"] is None

    # stale air would be due at about 7:10 (210 minutes at home), before leaving at 7:30
    coordinator = entry.runtime_data
    sid = next(iter(coordinator.rooms))
    coordinator.runtime[sid].occupied_minutes = 180.0
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["before_leaving"] is True
    assert need.attributes["leaving_at"] == dt_util.as_utc(_local(today, 7, 30))
    assert need.attributes["back_at"] == dt_util.as_utc(_local(today, 16, 30))
    assert need.attributes["reasons_text"][0] == "before you leave"
    assert len(notify) == 1
    assert notify[0].data["title"] == "Air out before you leave 🚪"

    # gone: nobody to air, nothing recommended
    freezer.move_to(_local(today, 7, 35))
    hass.states.async_set("person.michal", "not_home")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "off"
    # the next usual departure is tomorrow, Friday
    tomorrow = _local(today + timedelta(days=1), 7, 30)
    assert hass.states.get("sensor.vetrani_usual_departure").state == dt_util.as_utc(tomorrow).isoformat()
