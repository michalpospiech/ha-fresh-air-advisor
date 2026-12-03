"""Buttons."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VentilationConfigEntry, VentilationCoordinator
from .entity import RoomEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VentilationConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    for sid in coordinator.rooms:
        async_add_entities([MarkVentilatedButton(coordinator, sid)], config_subentry_id=sid)


class MarkVentilatedButton(RoomEntity, ButtonEntity):
    """Tell the advisor the room was just aired (rooms without window sensors)."""

    def __init__(self, coordinator: VentilationCoordinator, sid: str) -> None:
        super().__init__(coordinator, sid, "mark_ventilated")

    async def async_press(self) -> None:
        self.coordinator.mark_vented([self.subentry_id])
        await self.coordinator.async_request_refresh()
