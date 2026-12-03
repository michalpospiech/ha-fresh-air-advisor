"""Room helpers shared by the coordinator and the config flow."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from .const import CONF_AREA, SUBENTRY_ROOM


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
