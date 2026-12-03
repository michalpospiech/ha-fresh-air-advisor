"""Notifications on/off switch."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VentilationConfigEntry, VentilationCoordinator
from .entity import AdvisorEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VentilationConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([NotificationsSwitch(entry.runtime_data)])


class NotificationsSwitch(AdvisorEntity, SwitchEntity):
    """Enable or pause notifications (entities keep updating)."""

    def __init__(self, coordinator: VentilationCoordinator) -> None:
        super().__init__(coordinator, "notifications")

    @property
    def is_on(self) -> bool:
        return self.coordinator.notifications_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.coordinator.set_notifications(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.coordinator.set_notifications(False)
        self.async_write_ha_state()
