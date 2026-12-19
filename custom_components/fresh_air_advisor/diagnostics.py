"""Diagnostics (learned values help when tuning or reporting issues)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_AI_INSTRUCTIONS, CONF_NOTIFY_ONLY_PERSONS, CONF_NOTIFY_SERVICES, CONF_PERSONS
from .coordinator import VentilationConfigEntry

# People's names: person entity ids, notify services named after phones and the free text for the AI.
# The file is meant to be attached to public GitHub issues.
TO_REDACT = {CONF_PERSONS, CONF_NOTIFY_ONLY_PERSONS, CONF_NOTIFY_SERVICES, CONF_AI_INSTRUCTIONS}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: VentilationConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    data = coordinator.data
    diagnostics = {
        "options": dict(entry.options),
        "rooms": {
            sid: {
                "config": room,
                "runtime": coordinator.runtime[sid].as_dict() if sid in coordinator.runtime else None,
                "advice": data.rooms[sid].advice.__dict__
                if data and sid in data.rooms and data.rooms[sid].advice
                else None,
            }
            for sid, room in coordinator.rooms.items()
        },
        "outdoor": {
            "temperature": data.outdoor_temperature if data else None,
            "humidity": data.outdoor_humidity if data else None,
            "forecast": data.forecast if data else None,
            "raining": data.raining if data else None,
            "rain_alerted_at": coordinator._rain_alerted_at,
        },
        "forecast_hours": [hour.__dict__ for hour in coordinator._forecast_hours[:12]],
        "weather_waits": {sid: wait.__dict__ for sid, wait in coordinator._waits.items()},
        "device_control": coordinator.control.as_dict(),
    }
    return async_redact_data(diagnostics, TO_REDACT)
