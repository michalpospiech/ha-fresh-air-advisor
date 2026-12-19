"""Room helpers shared by the coordinator, the entities and the config flow."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import area_registry as ar

from .const import CONF_AREA, CONF_WINDOWS, SUBENTRY_ROOM


def room_labels(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, str]:
    """Readable name of every room (subentry id -> label).

    A room whose name says nothing about the room (the same name as another room,
    or the integration's own name, e.g. every room called "Ventilation" inside its
    own area) is shown by its area instead.
    """
    rooms = {sid: sub for sid, sub in entry.subentries.items() if sub.subentry_type == SUBENTRY_ROOM}
    names = [sub.title.casefold() for sub in rooms.values()]
    areas = ar.async_get(hass)
    labels: dict[str, str] = {}
    for sid, sub in rooms.items():
        name = sub.title
        generic = names.count(name.casefold()) > 1 or name.casefold() == entry.title.casefold()
        if generic and (area_id := sub.data.get(CONF_AREA)) and (area := areas.async_get_area(area_id)):
            name = area.name
        labels[sid] = name
    return labels


# states of a motorized window (cover) that count as closed; open, opening and closing count as open
_COVER_CLOSED = ("closed",)


def window_open(state: State | None) -> bool:
    """Whether a window entity reports an open window.

    A binary sensor (window contact) is open when "on". A cover (motorized window, roof window)
    is open in every state but "closed" - a window that is closing still lets rain in.
    Unknown and unavailable count as closed.
    """
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN, ""):
        return False
    if state.domain == "cover":
        return state.state not in _COVER_CLOSED
    return state.state == STATE_ON


def as_list(value: Any) -> list[str]:
    """A single entity id (older options) or a list of them, as a list."""
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    return list(value)


def covers(room: dict[str, Any]) -> list[str]:
    """Motorized windows of a room: the covers among its windows and doors."""
    return [w for w in as_list(room.get(CONF_WINDOWS)) if w.startswith("cover.")]
