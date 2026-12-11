"""Fresh Air Advisor - tells you when, where and how long to air out."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.typing import ConfigType

from .const import (
    ATTR_MINUTES,
    ATTR_NOTIFY,
    CONF_CLIMATE,
    CONF_NOTIFY_TYPES,
    DOMAIN,
    NOTIFY_BEFORE_LEAVING,
    NOTIFY_CLOSE_WINDOW,
    NOTIFY_RAIN,
    NOTIFY_RECOMMENDATION,
    SERVICE_EVALUATE,
    SERVICE_MARK_VENTILATED,
    SERVICE_RESET_LEARNING,
    SERVICE_SNOOZE,
)
from .coordinator import VentilationConfigEntry, VentilationCoordinator
from .entity import hub_device_info

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_TARGET = {vol.Optional(ATTR_ENTITY_ID): cv.entity_ids}


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register services."""

    @callback
    def _resolve(call: ServiceCall) -> dict[VentilationCoordinator, list[str]]:
        """Map targeted entities to {coordinator: [room subentry ids]}."""
        coordinators: dict[str, VentilationCoordinator] = {
            entry.entry_id: entry.runtime_data for entry in hass.config_entries.async_loaded_entries(DOMAIN)
        }
        result: dict[VentilationCoordinator, list[str]] = {}
        entity_ids = call.data.get(ATTR_ENTITY_ID)
        if not entity_ids:
            for coordinator in coordinators.values():
                result[coordinator] = list(coordinator.rooms)
            return result
        registry = er.async_get(hass)
        for entity_id in entity_ids:
            entry = registry.async_get(entity_id)
            if entry is None or entry.config_entry_id not in coordinators:
                continue
            coordinator = coordinators[entry.config_entry_id]
            rooms = result.setdefault(coordinator, [])
            if entry.config_subentry_id:
                rooms.append(entry.config_subentry_id)
            else:  # a whole-house entity targets every room
                rooms.extend(coordinator.rooms)
        return result

    async def _snooze(call: ServiceCall) -> None:
        for coordinator, rooms in _resolve(call).items():
            coordinator.snooze(rooms, call.data[ATTR_MINUTES])
            await coordinator.async_request_refresh()

    async def _mark(call: ServiceCall) -> None:
        for coordinator, rooms in _resolve(call).items():
            coordinator.mark_vented(rooms)
            await coordinator.async_request_refresh()

    async def _reset(call: ServiceCall) -> None:
        for coordinator, rooms in _resolve(call).items():
            coordinator.reset_learning(rooms)
            await coordinator.async_request_refresh()

    async def _evaluate(call: ServiceCall) -> None:
        for coordinator in _resolve(call):
            if call.data[ATTR_NOTIFY]:
                coordinator.reset_cooldown()
            await coordinator.async_refresh()

    hass.services.async_register(
        DOMAIN,
        SERVICE_SNOOZE,
        _snooze,
        vol.Schema(
            {
                **_TARGET,
                vol.Optional(ATTR_MINUTES, default=60): vol.All(
                    vol.Coerce(float), vol.Range(min=0, max=1440)
                ),
            }
        ),
    )
    hass.services.async_register(DOMAIN, SERVICE_MARK_VENTILATED, _mark, vol.Schema(_TARGET))
    hass.services.async_register(DOMAIN, SERVICE_RESET_LEARNING, _reset, vol.Schema(_TARGET))
    hass.services.async_register(
        DOMAIN,
        SERVICE_EVALUATE,
        _evaluate,
        vol.Schema({**_TARGET, vol.Optional(ATTR_NOTIFY, default=False): cv.boolean}),
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: VentilationConfigEntry) -> bool:
    """Set up from a config entry."""
    coordinator = VentilationCoordinator(hass, entry)
    await coordinator.async_setup()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    # the whole-house device must exist before the rooms point to it by its id
    coordinator.hub_device_id = (
        dr.async_get(hass)
        .async_get_or_create(config_entry_id=entry.entry_id, **hub_device_info(entry.entry_id, entry.title))
        .id
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: VentilationConfigEntry) -> bool:
    """1.1 -> 1.2: the new notification kind "Air out before you leave" is on wherever "Time to air out" is.
    1.2 -> 1.3: "It's raining, close the window" is on wherever "Close the window" is, and the
    thermostat of a room is a list (a room can have several)."""
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        options = dict(entry.options)
        types = options.get(CONF_NOTIFY_TYPES)
        if isinstance(types, list) and NOTIFY_RECOMMENDATION in types and NOTIFY_BEFORE_LEAVING not in types:
            options[CONF_NOTIFY_TYPES] = [*types, NOTIFY_BEFORE_LEAVING]
        hass.config_entries.async_update_entry(entry, options=options, minor_version=2)
    if entry.minor_version < 3:
        options = dict(entry.options)
        types = options.get(CONF_NOTIFY_TYPES)
        if isinstance(types, list) and NOTIFY_CLOSE_WINDOW in types and NOTIFY_RAIN not in types:
            options[CONF_NOTIFY_TYPES] = [*types, NOTIFY_RAIN]
        for subentry in list(entry.subentries.values()):
            if isinstance(climate := subentry.data.get(CONF_CLIMATE), str):
                hass.config_entries.async_update_subentry(
                    entry, subentry, data={**subentry.data, CONF_CLIMATE: [climate]}
                )
        hass.config_entries.async_update_entry(entry, options=options, minor_version=3)
    return True


async def _async_reload(hass: HomeAssistant, entry: VentilationConfigEntry) -> None:
    """Options or rooms changed."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: VentilationConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded
