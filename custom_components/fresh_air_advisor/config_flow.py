"""Config flow, options flow and room subentries."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME, Platform, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector

from .const import (
    CONF_ACTIONABLE,
    CONF_AI_INSTRUCTIONS,
    CONF_AI_TASK_ENTITY,
    CONF_AIRED_VIA,
    CONF_AREA,
    CONF_AUTO_DETECT,
    CONF_CLIMATE,
    CONF_CO2,
    CONF_COMFORT_MAX,
    CONF_COOLING,
    CONF_DEHUMIDIFIER,
    CONF_DEVICES_AWAY,
    CONF_DEVICES_QUIET,
    CONF_F_RSI,
    CONF_FAN,
    CONF_FORECAST_WAIT,
    CONF_HEATING_ENTITY,
    CONF_HEATING_OUTDOOR_THRESHOLD,
    CONF_HUMIDITY,
    CONF_LANGUAGE,
    CONF_LEAVE_LEAD,
    CONF_MAX_DURATION,
    CONF_MAX_DURATION_HEATING,
    CONF_MAX_TEMP_DROP,
    CONF_MAX_WIND,
    CONF_MIN_AH_DIFF,
    CONF_MIN_DURATION,
    CONF_MIN_OPEN,
    CONF_NEED_THRESHOLD,
    CONF_NOTIFY_BATCH,
    CONF_NOTIFY_COOLDOWN,
    CONF_NOTIFY_HOURLY_LIMIT,
    CONF_NOTIFY_ONLY_PERSONS,
    CONF_NOTIFY_PERSISTENT,
    CONF_NOTIFY_PERSONS_AT_HOME,
    CONF_NOTIFY_SERVICES,
    CONF_NOTIFY_TYPES,
    CONF_NOTIFY_URL,
    CONF_OPEN_WINDOWS,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_OWN_QUIET,
    CONF_PERSONS,
    CONF_QUIET_DEFER,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_RAIN_MODE,
    CONF_RAIN_SENSOR,
    CONF_RH_HIGH,
    CONF_RH_LOW,
    CONF_RH_TARGET,
    CONF_TEMPERATURE,
    CONF_VENT_INTERVAL,
    CONF_WEATHER,
    CONF_WINDOWS,
    CONF_WORKDAY,
    DEFAULTS,
    DOMAIN,
    NOTIFY_TYPES,
    RAIN_MODES,
    SUBENTRY_ROOM,
)
from .messages import LANGUAGES
from .rooms import as_list, covers, room_labels

SECTION_SOURCES = "sources"
SECTION_PRESENCE = "presence"
SECTION_NOTIFY = "notifications"
SECTION_AI = "ai"
SECTION_TUNING = "tuning"
SECTION_ROOM_QUIET = "quiet_hours"
SECTION_ROOM_DEVICES = "devices"
DEVICE_FLAGS = (CONF_OPEN_WINDOWS, CONF_DEVICES_AWAY, CONF_DEVICES_QUIET)


def _sensor(device_class: str) -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain=Platform.SENSOR, device_class=device_class)
    )


def _number(minimum: float, maximum: float, step: float, unit: str | None = None) -> selector.NumberSelector:
    config = selector.NumberSelectorConfig(
        min=minimum, max=maximum, step=step, mode=selector.NumberSelectorMode.BOX
    )
    if unit:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


# options holding a temperature (stored in °C), True for a difference of temperatures
_TEMPERATURE_OPTIONS = {
    CONF_HEATING_OUTDOOR_THRESHOLD: False,
    CONF_COMFORT_MAX: False,
    CONF_MAX_TEMP_DROP: True,
}


def _fahrenheit(hass: HomeAssistant) -> bool:
    return hass.config.units.temperature_unit == UnitOfTemperature.FAHRENHEIT


def _to_display(values: dict[str, Any], fahrenheit: bool) -> dict[str, Any]:
    """Temperatures in the form follow the unit system of Home Assistant (°F); they are stored in °C."""
    if not fahrenheit:
        return values
    shown = dict(values)
    for key, difference in _TEMPERATURE_OPTIONS.items():
        if isinstance(value := shown.get(key), int | float):
            shown[key] = round(value * 1.8 if difference else value * 1.8 + 32, 1)
    return shown


def _from_display(data: dict[str, Any], fahrenheit: bool) -> dict[str, Any]:
    if not fahrenheit:
        return data
    stored = dict(data)
    for key, difference in _TEMPERATURE_OPTIONS.items():
        if isinstance(value := stored.get(key), int | float):
            stored[key] = round(value / 1.8 if difference else (value - 32) / 1.8, 2)
    return stored


def _sources_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(CONF_OUTDOOR_TEMPERATURE): _sensor("temperature"),
            vol.Optional(CONF_OUTDOOR_HUMIDITY): _sensor("humidity"),
            vol.Optional(CONF_WEATHER): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="weather")
            ),
            vol.Optional(CONF_RAIN_SENSOR): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
            vol.Required(CONF_RAIN_MODE): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(RAIN_MODES),
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key=CONF_RAIN_MODE,
                )
            ),
        }
    )


def _presence_schema(fahrenheit: bool = False) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(CONF_PERSONS): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="person", multiple=True)
            ),
            vol.Optional(CONF_HEATING_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["input_boolean", "binary_sensor", "switch", "climate"])
            ),
            vol.Required(CONF_HEATING_OUTDOOR_THRESHOLD): _number(14, 77, 0.1, "°F")
            if fahrenheit
            else _number(-10, 25, 0.5, "°C"),
            vol.Required(CONF_LEAVE_LEAD): _number(0, 180, 5, "min"),
            vol.Optional(CONF_WORKDAY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
        }
    )


def _notify_schema(hass: HomeAssistant) -> vol.Schema:
    services = sorted(
        f"notify.{name}"
        for name in hass.services.async_services_for_domain("notify")
        if name not in ("send_message", "persistent_notification")
    )
    return vol.Schema(
        {
            vol.Required(CONF_NOTIFY_PERSONS_AT_HOME): selector.BooleanSelector(),
            vol.Optional(CONF_NOTIFY_ONLY_PERSONS): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="person", multiple=True)
            ),
            vol.Optional(CONF_NOTIFY_SERVICES): selector.SelectSelector(
                selector.SelectSelectorConfig(options=services, multiple=True, custom_value=True)
            ),
            vol.Required(CONF_NOTIFY_COOLDOWN): _number(10, 1440, 5, "min"),
            vol.Required(CONF_QUIET_START): selector.TimeSelector(),
            vol.Required(CONF_QUIET_END): selector.TimeSelector(),
            vol.Required(CONF_QUIET_DEFER): selector.BooleanSelector(),
            vol.Optional(CONF_NOTIFY_TYPES): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(NOTIFY_TYPES),
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                    translation_key=CONF_NOTIFY_TYPES,
                )
            ),
            vol.Required(CONF_NOTIFY_BATCH): _number(0, 30, 1, "min"),
            vol.Required(CONF_NOTIFY_HOURLY_LIMIT): _number(0, 20, 1, None),
            vol.Required(CONF_NOTIFY_PERSISTENT): selector.BooleanSelector(),
            vol.Required(CONF_ACTIONABLE): selector.BooleanSelector(),
            vol.Optional(CONF_NOTIFY_URL): selector.TextSelector(),
            vol.Optional(CONF_LANGUAGE): selector.LanguageSelector(
                selector.LanguageSelectorConfig(languages=list(LANGUAGES))
            ),
        }
    )


def _ai_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(CONF_AI_TASK_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="ai_task")
            ),
            vol.Optional(CONF_AI_INSTRUCTIONS): selector.TextSelector(
                selector.TextSelectorConfig(multiline=True)
            ),
        }
    )


def _tuning_schema(fahrenheit: bool = False) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_RH_TARGET): _number(30, 70, 1, "%"),
            vol.Required(CONF_RH_HIGH): _number(40, 90, 1, "%"),
            vol.Required(CONF_RH_LOW): _number(15, 50, 1, "%"),
            vol.Required(CONF_VENT_INTERVAL): _number(30, 1440, 10, "min"),
            vol.Required(CONF_NEED_THRESHOLD): _number(10, 100, 5, "%"),
            vol.Required(CONF_MAX_TEMP_DROP): _number(0.4, 10.8, 0.1, "°F")
            if fahrenheit
            else _number(0.2, 6, 0.1, "°C"),
            vol.Required(CONF_MIN_DURATION): _number(1, 30, 1, "min"),
            vol.Required(CONF_MAX_DURATION): _number(3, 120, 1, "min"),
            vol.Required(CONF_MAX_DURATION_HEATING): _number(2, 60, 1, "min"),
            vol.Required(CONF_F_RSI): _number(0.4, 0.95, 0.01),
            vol.Required(CONF_COMFORT_MAX): _number(64, 90, 0.1, "°F")
            if fahrenheit
            else _number(18, 32, 0.5, "°C"),
            vol.Required(CONF_COOLING): selector.BooleanSelector(),
            vol.Required(CONF_MIN_OPEN): _number(0, 15, 0.5, "min"),
            vol.Required(CONF_AUTO_DETECT): selector.BooleanSelector(),
            vol.Required(CONF_FORECAST_WAIT): _number(0, 6, 0.5, "h"),
            vol.Required(CONF_MIN_AH_DIFF): _number(0.1, 3, 0.1, "g/m³"),
            vol.Required(CONF_MAX_WIND): _number(0, 150, 1, "km/h"),
        }
    )


SECTIONS = {
    SECTION_SOURCES: (_sources_schema, False),
    SECTION_PRESENCE: (_presence_schema, False),
    SECTION_NOTIFY: (None, True),
    SECTION_AI: (_ai_schema, True),
    SECTION_TUNING: (_tuning_schema, True),
}


def _flatten(user_input: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in user_input.items():
        if key in SECTIONS and isinstance(value, dict):
            flat.update(value)
        else:
            flat[key] = value
    return flat


def _validate_sources(data: dict[str, Any]) -> dict[str, str]:
    has_weather = bool(data.get(CONF_WEATHER))
    if not has_weather and not (data.get(CONF_OUTDOOR_TEMPERATURE) and data.get(CONF_OUTDOOR_HUMIDITY)):
        return {"base": "outdoor_source_required"}
    return {}


def _with_values(schema: vol.Schema, values: dict[str, Any]) -> vol.Schema:
    """Fill defaults (required keys) and suggested values (optional keys)."""
    fields: dict[Any, Any] = {}
    for marker, validator in schema.schema.items():
        key = marker.schema
        value = values.get(key, DEFAULTS.get(key))
        if isinstance(marker, vol.Required) and value is not None:
            fields[vol.Required(key, default=value)] = validator
        elif value not in (None, "", []):
            fields[vol.Optional(key, description={"suggested_value": value})] = validator
        else:
            fields[type(marker)(key)] = validator
    return vol.Schema(fields)


def _options_schema(hass: HomeAssistant, values: dict[str, Any]) -> vol.Schema:
    """The options form; `values` are stored values (°C), shown in the unit system of Home Assistant."""
    fahrenheit = _fahrenheit(hass)
    shown = _to_display(values, fahrenheit)
    fields: dict[Any, Any] = {}
    for name, (factory, collapsed) in SECTIONS.items():
        if name == SECTION_NOTIFY:
            schema = _notify_schema(hass)
        elif name in (SECTION_PRESENCE, SECTION_TUNING):
            schema = factory(fahrenheit)  # type: ignore[misc]
        else:
            schema = factory()  # type: ignore[misc]
        fields[vol.Required(name)] = section(_with_values(schema, shown), {"collapsed": collapsed})
    return vol.Schema(fields)


class VentilationAdvisorConfigFlow(ConfigFlow, domain=DOMAIN):
    """Main config flow."""

    VERSION = 1
    MINOR_VERSION = 3

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input.pop(CONF_NAME)
            data = _from_display(_flatten(user_input), _fahrenheit(self.hass))
            errors = _validate_sources(data)
            if not errors:
                return self.async_create_entry(title=name, data={}, options={**DEFAULTS, **data})

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_NAME, default="Větrání" if self.hass.config.language == "cs" else "Ventilation"
                ): str,
                **_with_values(_sources_schema(), {}).schema,
                **_with_values(
                    _presence_schema(_fahrenheit(self.hass)), _to_display(DEFAULTS, _fahrenheit(self.hass))
                ).schema,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return VentilationOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_ROOM: RoomSubentryFlow}


class VentilationOptionsFlow(OptionsFlow):
    """Edit every global setting."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        values = {**DEFAULTS, **self.config_entry.options}
        if user_input is not None:
            data = _from_display(_flatten(user_input), _fahrenheit(self.hass))
            # an empty multi-select is omitted by the frontend: nothing selected = no notifications
            data.setdefault(CONF_NOTIFY_TYPES, [])
            errors = _validate_sources(data)
            if not errors:
                return self.async_create_entry(data={**DEFAULTS, **data})
            values.update(data)
        return self.async_show_form(
            step_id="init", data_schema=_options_schema(self.hass, values), errors=errors
        )


def _room_schema(values: dict[str, Any], other_rooms: dict[str, str]) -> vol.Schema:
    via = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[selector.SelectOptionDict(value=k, label=v) for k, v in other_rooms.items()],
            multiple=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )
    base = vol.Schema(
        {
            vol.Required(CONF_NAME): str,
            vol.Required(CONF_TEMPERATURE): _sensor("temperature"),
            vol.Required(CONF_HUMIDITY): _sensor("humidity"),
            vol.Optional(CONF_CO2): _sensor("carbon_dioxide"),
            vol.Optional(CONF_WINDOWS): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["binary_sensor", "cover"], multiple=True)
            ),
            vol.Optional(CONF_CLIMATE): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="climate", multiple=True)
            ),
            vol.Optional(CONF_PERSONS): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="person", multiple=True)
            ),
            vol.Optional(CONF_AREA): selector.AreaSelector(),
            vol.Optional(CONF_AIRED_VIA): via,
        }
    )
    quiet = vol.Schema(
        {
            vol.Required(CONF_OWN_QUIET): selector.BooleanSelector(),
            vol.Required(CONF_QUIET_START): selector.TimeSelector(),
            vol.Required(CONF_QUIET_END): selector.TimeSelector(),
        }
    )
    fields = dict(_with_values(base, values).schema)
    fields[vol.Optional(SECTION_ROOM_QUIET)] = section(
        _with_values(quiet, values), {"collapsed": not values.get(CONF_OWN_QUIET)}
    )
    devices = vol.Schema(
        {
            vol.Optional(CONF_FAN): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["fan", "switch", "input_boolean"])
            ),
            vol.Required(CONF_OPEN_WINDOWS): selector.BooleanSelector(),
            vol.Optional(CONF_DEHUMIDIFIER): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["humidifier", "switch", "input_boolean"])
            ),
            vol.Required(CONF_DEVICES_AWAY): selector.BooleanSelector(),
            vol.Required(CONF_DEVICES_QUIET): selector.BooleanSelector(),
        }
    )
    used = any(values.get(k) for k in (CONF_FAN, CONF_DEHUMIDIFIER, CONF_OPEN_WINDOWS))
    fields[vol.Optional(SECTION_ROOM_DEVICES)] = section(
        _with_values(devices, values), {"collapsed": not used}
    )
    return vol.Schema(fields)


def _room_values(entry: ConfigEntry, data: dict[str, Any]) -> dict[str, Any]:
    """Values shown in the room form; without own quiet hours the home's are offered."""
    home = {**DEFAULTS, **entry.data, **entry.options}
    return {
        CONF_OWN_QUIET: False,
        CONF_QUIET_START: home[CONF_QUIET_START],
        CONF_QUIET_END: home[CONF_QUIET_END],
        **dict.fromkeys(DEVICE_FLAGS, False),
        **data,
    }


def _room_data(user_input: dict[str, Any]) -> dict[str, Any]:
    """Flatten the room form; the quiet hours are kept only when the room has its own, and of the
    device control only what is set."""
    data = {k: v for k, v in user_input.items() if k not in (SECTION_ROOM_QUIET, SECTION_ROOM_DEVICES)}
    quiet = user_input.get(SECTION_ROOM_QUIET) or {}
    if quiet.get(CONF_OWN_QUIET):
        data.update(quiet)
    data.update({k: v for k, v in (user_input.get(SECTION_ROOM_DEVICES) or {}).items() if v})
    return data


def _room_errors(data: dict[str, Any]) -> dict[str, str]:
    if data.get(CONF_OPEN_WINDOWS) and not covers(data):
        return {"base": "no_motorized_windows"}
    return {}


def _form_values(user_input: dict[str, Any]) -> dict[str, Any]:
    """The submitted form as flat values, to show it again with an error."""
    flat = {k: v for k, v in user_input.items() if k not in (SECTION_ROOM_QUIET, SECTION_ROOM_DEVICES)}
    for key in (SECTION_ROOM_QUIET, SECTION_ROOM_DEVICES):
        flat.update(user_input.get(key) or {})
    return flat


class RoomSubentryFlow(ConfigSubentryFlow):
    """Add or edit a room."""

    def _other_rooms(self, exclude: str | None = None) -> dict[str, str]:
        labels = room_labels(self.hass, self._get_entry())
        return {sid: label for sid, label in sorted(labels.items(), key=lambda x: x[1]) if sid != exclude}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        values: dict[str, Any] = {}
        if user_input is not None:
            data = _room_data({k: v for k, v in user_input.items() if k != CONF_NAME})
            if not (errors := _room_errors(data)):
                return self.async_create_entry(title=user_input[CONF_NAME], data=data)
            values = _form_values(user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=_room_schema(_room_values(self._get_entry(), values), self._other_rooms()),
            errors=errors,
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        subentry = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = _room_data({k: v for k, v in user_input.items() if k != CONF_NAME})
            if not (errors := _room_errors(data)):
                return self.async_update_and_abort(
                    self._get_entry(), subentry, title=user_input[CONF_NAME], data=data
                )
            shown = _form_values(user_input)
        else:
            # rooms from <= 0.6 have a single thermostat
            shown = {
                **subentry.data,
                CONF_NAME: subentry.title,
                CONF_CLIMATE: as_list(subentry.data.get(CONF_CLIMATE)),
            }
        values = _room_values(self._get_entry(), shown)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_room_schema(values, self._other_rooms(subentry.subentry_id)),
            errors=errors,
        )
