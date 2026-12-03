"""Binary sensors."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VentilationConfigEntry, VentilationCoordinator
from .entity import AdvisorEntity, RoomEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VentilationConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([AnyRecommendedBinarySensor(coordinator)])
    for sid in coordinator.rooms:
        async_add_entities([RecommendedBinarySensor(coordinator, sid)], config_subentry_id=sid)


class RecommendedBinarySensor(RoomEntity, BinarySensorEntity):
    """On when the room should be aired now."""

    def __init__(self, coordinator: VentilationCoordinator, sid: str) -> None:
        super().__init__(coordinator, sid, "recommended")

    @property
    def is_on(self) -> bool | None:
        room = self.room
        return room.recommended if room else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        room = self.room
        if room is None or room.advice is None:
            return None
        return {
            "duration_min": room.advice.duration,
            "need": room.advice.need,
            "reasons": room.advice.reasons,
            "reasons_text": room.reasons_text,
        }


class AnyRecommendedBinarySensor(AdvisorEntity, BinarySensorEntity):
    """On when at least one room should be aired."""

    def __init__(self, coordinator: VentilationCoordinator) -> None:
        super().__init__(coordinator, "any_recommended")

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        if data is None:
            return None
        return any(r.recommended for r in data.rooms.values())

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        data = self.coordinator.data
        if data is None:
            return None
        return {
            "rooms": {r.name: r.advice.duration for r in data.rooms.values() if r.recommended and r.advice}
        }
