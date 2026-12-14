"""Send only to these people (#10): the others count for presence but get no notifications."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.fresh_air_advisor.const import (
    CONF_HUMIDITY,
    CONF_PERSONS,
    CONF_TEMPERATURE,
    CONF_WINDOWS,
    DOMAIN,
    SUBENTRY_ROOM,
)

from .test_integration import _TRACKERS, OPTIONS, _add_phone, _set_climate, _tick

PARENT, CHILD = "person.michal", "person.matyas"


async def _family(hass: HomeAssistant, child_home: bool = True, parent_home: bool = True, **options):
    parent = async_mock_service(hass, "notify", "mobile_app_michal_iphone")
    child = async_mock_service(hass, "notify", "mobile_app_matyas_tablet")
    _add_phone(hass, PARENT, "Michal iPhone")
    _add_phone(hass, CHILD, "Matyas Tablet")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options={**OPTIONS, CONF_PERSONS: [PARENT, CHILD], "notify_services": [], **options},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Dětský pokoj",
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
    await async_setup_component(hass, "persistent_notification", {})
    hass.states.async_set(
        PARENT, "home" if parent_home else "not_home", {"device_trackers": [_TRACKERS[PARENT]]}
    )
    hass.states.async_set(
        CHILD, "home" if child_home else "not_home", {"device_trackers": [_TRACKERS[CHILD]]}
    )
    hass.states.async_set("binary_sensor.bed_window", "off")
    _set_climate(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return parent, child


async def test_everyone_gets_it_when_nobody_is_chosen(hass: HomeAssistant) -> None:
    parent, child = await _family(hass)
    assert len(parent) == 1 and len(child) == 1


async def test_only_chosen_people_get_notifications(hass: HomeAssistant) -> None:
    parent, child = await _family(hass, notify_only_persons=[PARENT])
    assert len(parent) == 1
    assert not child


async def test_others_still_count_for_presence(hass: HomeAssistant) -> None:
    """The child alone at home: the room is occupied, but the reminder goes to nobody's phone."""
    parent, child = await _family(hass, parent_home=False, notify_only_persons=[PARENT])
    assert hass.states.get("sensor.detsky_pokoj_airing_need").attributes["occupied"] is True
    assert not parent and not child
    # no recipient -> a notification in Home Assistant
    from homeassistant.components import persistent_notification as pn

    assert f"{DOMAIN}_{_entry_id(hass)}" in pn._async_get_or_create_notifications(hass)


async def test_rain_reaches_the_chosen_people_when_only_the_others_are_home(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("binary_sensor.rain", "off")
    parent, child = await _family(
        hass, parent_home=False, notify_only_persons=[PARENT], rain_sensor="binary_sensor.rain"
    )
    hass.states.async_set("binary_sensor.bed_window", "on")
    await _tick(hass, freezer)
    hass.states.async_set("binary_sensor.rain", "on")
    await _tick(hass, freezer)
    rain = [c for c in parent if c.data["title"].startswith(("Prší", "It's raining"))]
    assert len(rain) == 1
    assert not [c for c in child if c.data["title"].startswith(("Prší", "It's raining"))]


def _entry_id(hass: HomeAssistant) -> str:
    return hass.config_entries.async_entries(DOMAIN)[0].entry_id
