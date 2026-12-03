"""Base entities."""

from __future__ import annotations

from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_AREA, DOMAIN
from .coordinator import RoomResult, VentilationCoordinator


class AdvisorEntity(CoordinatorEntity[VentilationCoordinator]):
    """Entity of the whole-house device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: VentilationCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Ventilation Advisor",
            entry_type=DeviceEntryType.SERVICE,
        )


class RoomEntity(CoordinatorEntity[VentilationCoordinator]):
    """Entity bound to one room (config subentry)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: VentilationCoordinator, subentry_id: str, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        room = coordinator.rooms[subentry_id]
        self.subentry_id = subentry_id
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{subentry_id}_{key}"
        area_name = None
        if area_id := room.get(CONF_AREA):
            if area := ar.async_get(coordinator.hass).async_get_area(area_id):
                area_name = area.name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_{subentry_id}")},
            name=room["name"],
            manufacturer="Ventilation Advisor",
            model="Room",
            suggested_area=area_name,
            via_device=(DOMAIN, entry.entry_id),
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def room(self) -> RoomResult | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.rooms.get(self.subentry_id)

    @property
    def available(self) -> bool:
        return super().available and self.room is not None
