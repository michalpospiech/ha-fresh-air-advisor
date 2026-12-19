"""Coordinator: reads sensors, evaluates every room, learns and notifies."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from functools import partial
from typing import Any

from homeassistant.components.weather import WeatherEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_HOME,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfTemperature,
)
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify
from homeassistant.util.unit_conversion import TemperatureConverter

from .const import (
    ACTION_DONE,
    ACTION_SNOOZE,
    CONF_ACTIONABLE,
    CONF_AI_INSTRUCTIONS,
    CONF_AI_TASK_ENTITY,
    CONF_AIRED_VIA,
    CONF_AUTO_DETECT,
    CONF_CLIMATE,
    CONF_CLOSE_REMINDER,
    CONF_CO2,
    CONF_COMFORT_MAX,
    CONF_COOLING,
    CONF_DEHUMIDIFIER,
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
    DEFERRED_QUIET_HOURS,
    DOMAIN,
    EVENT_AIRED_ENOUGH,
    EVENT_CLOSE_WINDOW,
    EVENT_RAIN,
    EVENT_RECOMMENDATION,
    FORECAST_NO_HUMIDITY,
    FORECAST_NOT_SUPPORTED,
    FORECAST_OFF,
    FORECAST_OK,
    FORECAST_REFRESH_MINUTES,
    FORECAST_UNAVAILABLE,
    HUMIDITY_NOT_EFFECTIVE,
    HUMIDITY_NOT_LEARNED,
    HUMIDITY_OK,
    HUMIDITY_REACHED,
    HUMIDITY_SLOW,
    NEXT_BEFORE_LEAVING,
    NEXT_DUE,
    NEXT_HUMIDITY,
    NEXT_NONE,
    NEXT_STALE_AIR,
    NOTIFY_AIRED_ENOUGH,
    NOTIFY_BEFORE_LEAVING,
    NOTIFY_CLOSE_WINDOW,
    NOTIFY_NEAR_POINTS,
    NOTIFY_RAIN,
    NOTIFY_RECOMMENDATION,
    NOTIFY_TYPES,
    QUIET_URGENT_HUMIDITY_SCORE,
    QUIET_URGENT_MOULD_SCORE,
    RAIN_ALERT_GAP_MINUTES,
    RAIN_CONFIRM,
    RAIN_SENSOR_ONLY,
    RAIN_SENSOR_TRUST_MINUTES,
    ROUTINE_IRREGULAR,
    ROUTINE_NO_HISTORY,
    ROUTINE_NO_PEOPLE,
    ROUTINE_OFF,
    ROUTINE_OK,
    ROUTINE_REFRESH_TIME,
    SNOOZE_FROM_NOTIFICATION_MIN,
    STORAGE_VERSION,
    SUBENTRY_ROOM,
    UPDATE_INTERVAL_SECONDS,
    WAIT_URGENT_AIR_SCORE,
)
from .control import DeviceControl
from .forecast import WAIT_RAIN, WAIT_REASONS, ForecastHour, Wait, is_rainy, plan
from .learning import RoomRuntime
from .messages import (
    CELSIUS,
    FAHRENHEIT,
    build_aired_enough_message,
    build_close_message,
    build_next_text,
    build_rain_message,
    build_recommendation_message,
    build_wait_text,
    format_temperature,
    normalize_language,
    reason_text,
    text,
)
from .physics import Advice, RoomInput, Settings, absolute_humidity, evaluate
from .rooms import as_list, room_labels
from .rooms import window_open as is_window_open
from .routine import ROUTINE_DAYS, Routine, Trip, absences, home_periods, learn_routine, next_trip

_LOGGER = logging.getLogger(__name__)

HEATING_HVAC_MODES = {"heat", "auto", "heat_cool"}


@dataclass
class RoomResult:
    """Evaluation result of one room, consumed by entities."""

    name: str
    available: bool
    advice: Advice | None = None
    recommended: bool = False
    window_open: bool = False
    window_open_minutes: float = 0.0
    heating: bool = False
    occupied: bool = True
    t_in: float | None = None
    rh_in: float | None = None
    next_ventilation: datetime | None = None
    snoozed_until: datetime | None = None
    reasons_text: list[str] = field(default_factory=list)
    # rooms without own windows that are aired through this room in this recommendation
    via_rooms: list[str] = field(default_factory=list)
    # this room has no own windows and is aired through these rooms
    aired_via: list[str] = field(default_factory=list)
    # airing is needed but postponed (e.g. quiet hours) until this time
    deferred_until: datetime | None = None
    deferred_reason: str | None = None
    # waiting for better weather: expected change outside (g/m³, °C) and a readable text
    deferred_ah_change: float | None = None
    deferred_t_change: float | None = None
    deferred_text: str | None = None
    # recommended now because everyone usually leaves soon and it would be needed before they are back
    before_leaving: bool = False
    leaving_at: datetime | None = None
    back_at: datetime | None = None
    # outer windows and doors open (window_open also counts a running fan of the room)
    windows_open: bool = False
    # device control: the device the integration runs in this room now, and until when
    device: str | None = None
    device_until: datetime | None = None
    # why *Next airing* says what it says (#21): the two parts of the forecast, whether humidity can
    # be forecast (ok, not_learned, slow, not_effective, reached), and the reason with its text
    stale_air_at: datetime | None = None
    humidity_at: datetime | None = None
    humidity_forecast: str | None = None
    stale_air_measured: bool = False  # by a CO₂ sensor, so stale air is not forecast
    moisture_rate: float | None = None
    next_reason: str | None = None
    next_reason_text: str | None = None


@dataclass
class _WeatherWait:
    """A room that needs airing and may wait for better weather (one need episode)."""

    started: datetime
    until: datetime | None = None
    # the planned time came: from now on wait only while it rains
    released: bool = False


@dataclass
class AdvisorData:
    """Whole snapshot published to entities."""

    rooms: dict[str, RoomResult]
    outdoor_temperature: float | None
    outdoor_humidity: float | None
    outdoor_abs_humidity: float | None
    occupied: bool
    heating_season: bool
    advice_text: str | None
    advice_title: str | None
    forecast: str = FORECAST_OFF
    raining: bool = False


type VentilationConfigEntry = ConfigEntry[VentilationCoordinator]


class VentilationCoordinator(DataUpdateCoordinator[AdvisorData]):
    """Brain of the integration."""

    config_entry: VentilationConfigEntry

    def __init__(self, hass: HomeAssistant, entry: VentilationConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
            always_update=True,
        )
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self.runtime: dict[str, RoomRuntime] = {}
        self.notifications_enabled = True
        self._last_tick: datetime | None = None
        self._notified_rooms: dict[str, list[str]] = {}
        self._advice_text: str | None = None
        self._advice_title: str | None = None
        self._last_duration: dict[str, float] = {}
        self._ai_busy = False
        # notification batching: when the first room became due, and what each recipient got
        self._batch_since: datetime | None = None
        self._sent_at: dict[str, list[datetime]] = {}
        self._persistent_shown = False
        self._airings: dict[str, tuple[float, float]] = {}
        self._next: dict[str, datetime] = {}
        # hourly forecast of the weather entity and the rooms waiting for better weather
        self._forecast_hours: list[ForecastHour] = []
        self._forecast_status = FORECAST_OFF
        self._forecast_fetched: datetime | None = None
        self._raining = False
        self.hub_device_id: str | None = None  # the whole-house device, set by async_setup_entry
        self._rain_known = False  # False until the first update: no "started to rain" after a restart
        self._rain_alerted_at: datetime | None = None
        self._waits: dict[str, _WeatherWait] = {}
        # usual departures and returns of each group of people (sorted person entity ids)
        self._routines: dict[tuple[str, ...], Routine] = {}
        self.routine_status = ROUTINE_NO_HISTORY
        self.control = DeviceControl(self)

    # ------------------------------------------------------------------ setup --
    @property
    def opts(self) -> dict[str, Any]:
        return {**DEFAULTS, **self.config_entry.data, **self.config_entry.options}

    @property
    def notify_types(self) -> set[str]:
        """Notification kinds the user wants (options from <= 0.3 had only a close-reminder switch)."""
        options = {**self.config_entry.data, **self.config_entry.options}
        if CONF_NOTIFY_TYPES in options:
            return set(options[CONF_NOTIFY_TYPES])
        types = set(NOTIFY_TYPES)
        if options.get(CONF_CLOSE_REMINDER) is False:
            types.discard(NOTIFY_CLOSE_WINDOW)
        return types

    @property
    def rooms(self) -> dict[str, dict[str, Any]]:
        return {
            sid: {**sub.data, "name": sub.title}
            for sid, sub in self.config_entry.subentries.items()
            if sub.subentry_type == SUBENTRY_ROOM
        }

    async def async_setup(self) -> None:
        stored = await self._store.async_load() or {}
        self.notifications_enabled = stored.get("notifications_enabled", True)
        self.control.load(stored)
        rooms_data = stored.get("rooms", {})
        for sid in self.rooms:
            self.runtime[sid] = RoomRuntime.from_dict(rooms_data.get(sid))

        windows = [w for room in self.rooms.values() for w in self._airing_entities(room)]
        windows += [room[CONF_DEHUMIDIFIER] for room in self.rooms.values() if room.get(CONF_DEHUMIDIFIER)]
        if windows:
            self.config_entry.async_on_unload(
                async_track_state_change_event(self.hass, windows, self._window_changed)
            )
        self.config_entry.async_on_unload(
            self.hass.bus.async_listen("mobile_app_notification_action", self._mobile_action)
        )
        # the usual departures come from the recorder: once Home Assistant runs, then every night
        self.config_entry.async_on_unload(async_at_started(self.hass, self._schedule_routine))
        hour, minute = ROUTINE_REFRESH_TIME
        self.config_entry.async_on_unload(
            async_track_time_change(self.hass, self._schedule_routine, hour=hour, minute=minute, second=0)
        )

    @callback
    def _schedule_routine(self, *_: Any) -> None:
        self.config_entry.async_create_task(self.hass, self.async_load_routine(), "fresh_air_advisor_routine")

    # --------------------------------------------------------------- routine --
    def _groups(self) -> set[tuple[str, ...]]:
        """Groups of people whose departures matter: the global people and each room's own."""
        groups = {tuple(sorted(self.opts.get(CONF_PERSONS) or []))}
        groups |= {
            tuple(sorted(room[CONF_PERSONS])) for room in self.rooms.values() if room.get(CONF_PERSONS)
        }
        return {group for group in groups if group}

    async def async_load_routine(self) -> None:
        """Learn the usual departures and returns from the last days of the recorder."""
        if float(self.opts[CONF_LEAVE_LEAD]) <= 0:
            self._set_routine({}, ROUTINE_OFF)
            return
        groups = self._groups()
        if not groups:
            self._set_routine({}, ROUTINE_NO_PEOPLE)
            return
        local_now = dt_util.now()
        end = dt_util.as_utc(local_now.replace(hour=0, minute=0, second=0, microsecond=0))
        start = end - timedelta(days=ROUTINE_DAYS)
        people = sorted({person for group in groups for person in group})
        workday_entity = self.opts.get(CONF_WORKDAY)
        try:
            states = await self._presence_history(
                start, end, people + ([workday_entity] if workday_entity else [])
            )
        except Exception as err:  # noqa: BLE001 - a broken recorder must not break the integration
            _LOGGER.debug("Presence history not available: %s", err)
            self._set_routine({}, ROUTINE_NO_HISTORY)
            return
        known = {
            entity_id: [
                (when, state) for when, state in changes if state not in (STATE_UNKNOWN, STATE_UNAVAILABLE)
            ]
            for entity_id, changes in states.items()
        }
        changes = {
            person: [(when, state == STATE_HOME) for when, state in known.get(person, [])]
            for person in people
        }
        workday_states = [(when, state == STATE_ON) for when, state in known.get(workday_entity or "", [])]
        tz = dt_util.get_default_time_zone()
        days = [(start.astimezone(tz) + timedelta(days=i, hours=12)).date() for i in range(ROUTINE_DAYS)]

        def is_workday(day: date) -> bool:
            noon = dt_util.as_utc(datetime.combine(day, time(12), tz))
            before = [workday for when, workday in workday_states if when <= noon]
            return before[-1] if before else day.weekday() < 5

        routines: dict[tuple[str, ...], Routine] = {}
        for group in groups:
            periods = home_periods({person: changes[person] for person in group}, start, end)
            routines[group] = learn_routine(absences(periods, end), days, is_workday, tz)
        regular = any(r.workday or r.other for r in routines.values())
        self._set_routine(routines, ROUTINE_OK if regular else ROUTINE_IRREGULAR)
        _LOGGER.debug("Usual departures: %s", routines)

    def _set_routine(self, routines: dict[tuple[str, ...], Routine], status: str) -> None:
        self._routines, self.routine_status = routines, status
        if self.data is not None:
            self.async_update_listeners()  # the usual departure sensor shows it right away

    async def _presence_history(
        self, start: datetime, end: datetime, entity_ids: list[str]
    ) -> dict[str, list[tuple[datetime, str]]]:
        """State changes (time, state) of the entities from the recorder, with the state at `start`."""
        if "recorder" not in self.hass.config.components:
            raise HomeAssistantError("the recorder is not running")
        from homeassistant.components.recorder import get_instance, history  # noqa: PLC0415

        states = await get_instance(self.hass).async_add_executor_job(
            partial(
                history.get_significant_states,
                self.hass,
                start,
                end,
                entity_ids,
                include_start_time_state=True,
                significant_changes_only=False,
                minimal_response=False,
                no_attributes=True,
            )
        )
        return {
            entity_id: [
                (state.last_changed, state.state) for state in entity_states if not isinstance(state, dict)
            ]
            for entity_id, entity_states in states.items()
        }

    def _workday_today(self) -> bool:
        entity_id = self.opts.get(CONF_WORKDAY)
        if entity_id and (state := self.hass.states.get(entity_id)) is not None:
            if state.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE):
                return state.state == STATE_ON
        return dt_util.now().weekday() < 5

    def routine(self, persons: list[str] | None = None) -> Routine | None:
        """The learned routine of these people (default: the global people)."""
        group = tuple(sorted(persons or self.opts.get(CONF_PERSONS) or []))
        return self._routines.get(group)

    def _trip(self, room: dict[str, Any]) -> Trip | None:
        """Today's usual departure of the room's people, if it is at most the lead time ahead."""
        lead = float(self.opts[CONF_LEAVE_LEAD])
        routine = self.routine(room.get(CONF_PERSONS))
        if lead <= 0 or routine is None:
            return None
        return next_trip(routine, dt_util.now(), self._workday_today(), timedelta(minutes=lead))

    def usual_departure(self) -> datetime | None:
        """The next usual departure of the global people (today, or the next day with one)."""
        routine = self.routine()
        if routine is None:
            return None
        now = dt_util.now()
        for offset in range(8):
            day = now.date() + timedelta(days=offset)
            workday = self._workday_today() if offset == 0 else day.weekday() < 5
            usual = routine.workday if workday else routine.other
            if usual is None:
                continue
            departure = datetime.combine(day, usual.departure, now.tzinfo)
            if departure > now:
                return departure
        return None

    def _needed_while_away(
        self, result: RoomResult, trip: Trip, parts: tuple[datetime | None, datetime | None]
    ) -> bool:
        """Airing would be due before everyone is back: stale air still while home (it builds up
        only while someone is home), humidity also while away."""
        if result.deferred_reason in WAIT_REASONS:
            return result.deferred_until is not None and result.deferred_until > trip.departure
        stale, humid = parts
        if stale is not None and stale <= trip.departure:
            return True
        return humid is not None and (trip.arrival is None or humid <= trip.arrival)

    @callback
    def _window_changed(self, event: Event[EventStateChangedData]) -> None:
        self.hass.async_create_task(self.async_request_refresh())

    def _save(self) -> None:
        self._store.async_delay_save(self._data_to_save, 15)

    @callback
    def _data_to_save(self) -> dict[str, Any]:
        return {
            "notifications_enabled": self.notifications_enabled,
            "rooms": {sid: rt.as_dict() for sid, rt in self.runtime.items()},
            **self.control.as_dict(),
        }

    async def async_shutdown(self) -> None:
        await self._store.async_save(self._data_to_save())
        await super().async_shutdown()

    # ---------------------------------------------------------------- readers --
    def _float(self, entity_id: str | None) -> float | None:
        if not entity_id:
            return None
        state = self.hass.states.get(entity_id)
        if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, ""):
            return None
        try:
            return float(state.state)
        except ValueError:
            return None

    def _temperature(self, entity_id: str | None) -> float | None:
        value = self._float(entity_id)
        if value is None:
            return None
        state = self.hass.states.get(entity_id)  # type: ignore[arg-type]
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if state else None
        if unit == UnitOfTemperature.FAHRENHEIT:
            return TemperatureConverter.convert(
                value, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.CELSIUS
            )
        return value

    def _outdoor(self) -> tuple[float | None, float | None]:
        o = self.opts
        t = self._temperature(o.get(CONF_OUTDOOR_TEMPERATURE))
        rh = self._float(o.get(CONF_OUTDOOR_HUMIDITY))
        weather = self.hass.states.get(o[CONF_WEATHER]) if o.get(CONF_WEATHER) else None
        if weather is not None and weather.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            if t is None and (wt := weather.attributes.get("temperature")) is not None:
                t = float(wt)
                if weather.attributes.get("temperature_unit") == UnitOfTemperature.FAHRENHEIT:
                    t = TemperatureConverter.convert(
                        t, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.CELSIUS
                    )
            if rh is None and (wh := weather.attributes.get("humidity")) is not None:
                rh = float(wh)
        return t, rh

    def _occupied(self, persons: list[str] | None = None) -> bool:
        persons = persons or self.opts.get(CONF_PERSONS)
        if not persons:
            return True
        return any((s := self.hass.states.get(p)) is not None and s.state == STATE_HOME for p in persons)

    def _heating_season(self, t_out: float | None) -> bool:
        entity_id = self.opts.get(CONF_HEATING_ENTITY)
        if entity_id and (state := self.hass.states.get(entity_id)) is not None:
            if state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                if entity_id.startswith("climate."):
                    return state.state in HEATING_HVAC_MODES
                return state.state == STATE_ON
        if t_out is None:
            return False
        return t_out < float(self.opts[CONF_HEATING_OUTDOOR_THRESHOLD])

    def _room_heating(self, room: dict[str, Any], season: bool) -> bool:
        """A room with thermostats is heated when any of them heats (radiator and air conditioner);
        thermostats that are unavailable are left out, without any it follows the heating season."""
        modes = [
            state.state
            for climate in as_list(room.get(CONF_CLIMATE))
            if (state := self.hass.states.get(climate)) is not None
            and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)
        ]
        if modes:
            return season and any(mode in HEATING_HVAC_MODES for mode in modes)
        return season

    def _quiet_hours(self, room: dict[str, Any] | None) -> tuple[time, time]:
        """The quiet hours of a room: its own when set, otherwise the home's."""
        source = room if room and room.get(CONF_OWN_QUIET) else self.opts
        start = time.fromisoformat(str(source[CONF_QUIET_START]))
        return start, time.fromisoformat(str(source[CONF_QUIET_END]))

    def _room_quiet(self, sid: str, when: datetime) -> bool:
        return self._quiet_at(when, self.rooms.get(sid))

    def _quiet_at(self, when: datetime, room: dict[str, Any] | None = None) -> bool:
        start, end = self._quiet_hours(room)
        now = dt_util.as_local(when).time()
        if start == end:
            return False
        if start < end:
            return start <= now < end
        return now >= start or now < end

    def _quiet_end(self, room: dict[str, Any] | None = None) -> datetime:
        """The next end of the quiet hours (local time), as an aware datetime."""
        _, end = self._quiet_hours(room)
        local = dt_util.now()
        at = local.replace(hour=end.hour, minute=end.minute, second=0, microsecond=0)
        if at <= local:
            at += timedelta(days=1)
        return dt_util.as_utc(at)

    def _defer(self, advice: Advice, room: dict[str, Any]) -> tuple[datetime, str] | None:
        """Postpone a non-urgent airing during the quiet hours - nobody gets up at night to air.

        Urgent means close to the mould limit or far above "high humidity"; that is still
        recommended (notifications wait for the end of the quiet hours anyway).
        """
        if not self.opts[CONF_QUIET_DEFER] or not self._quiet_at(dt_util.now(), room):
            return None
        if (
            advice.mould_score >= QUIET_URGENT_MOULD_SCORE
            or advice.humidity_score >= QUIET_URGENT_HUMIDITY_SCORE
        ):
            return None
        return self._quiet_end(room), DEFERRED_QUIET_HOURS

    # ---------------------------------------------------------------- weather --
    async def _refresh_forecast(self, now: datetime) -> None:
        """Read the hourly forecast of the weather entity (every FORECAST_REFRESH_MINUTES)."""
        entity_id = self.opts.get(CONF_WEATHER)
        state = self.hass.states.get(entity_id) if entity_id else None
        if not entity_id or float(self.opts[CONF_FORECAST_WAIT]) <= 0:
            self._forecast_hours, self._forecast_status, self._forecast_fetched = [], FORECAST_OFF, None
            return
        if self._forecast_fetched and now - self._forecast_fetched < timedelta(
            minutes=FORECAST_REFRESH_MINUTES
        ):
            return
        self._forecast_fetched = now
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            self._forecast_hours, self._forecast_status = [], FORECAST_UNAVAILABLE
            return
        if not int(state.attributes.get("supported_features") or 0) & WeatherEntityFeature.FORECAST_HOURLY:
            self._forecast_hours, self._forecast_status = [], FORECAST_NOT_SUPPORTED
            return
        try:
            response = await self.hass.services.async_call(
                "weather",
                "get_forecasts",
                {"type": "hourly"},
                target={"entity_id": entity_id},
                blocking=True,
                return_response=True,
            )
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.debug("Hourly forecast of %s not available: %s", entity_id, err)
            self._forecast_hours, self._forecast_status = [], FORECAST_UNAVAILABLE
            return
        items = ((response or {}).get(entity_id) or {}).get("forecast") or []
        fahrenheit = state.attributes.get("temperature_unit") == UnitOfTemperature.FAHRENHEIT
        inches = state.attributes.get("precipitation_unit") == "in"
        hours: list[ForecastHour] = []
        for item in items:
            start = dt_util.parse_datetime(str(item.get("datetime", "")))
            if start is None:
                continue
            temperature = item.get("temperature")
            if temperature is not None and fahrenheit:
                temperature = TemperatureConverter.convert(
                    float(temperature), UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.CELSIUS
                )
            amount = item.get("precipitation")
            if amount is not None and inches:
                amount = float(amount) * 25.4
            hours.append(
                ForecastHour(
                    start=dt_util.as_utc(start),
                    temperature=float(temperature) if temperature is not None else None,
                    humidity=float(item["humidity"]) if item.get("humidity") is not None else None,
                    rain=is_rainy(item.get("condition"), item.get("precipitation_probability"), amount),
                )
            )
        self._forecast_hours = hours
        if not hours:
            self._forecast_status = FORECAST_UNAVAILABLE
        elif all(h.humidity is None for h in hours):
            self._forecast_status = FORECAST_NO_HUMIDITY
        else:
            self._forecast_status = FORECAST_OK

    def _rain_now(self, now: datetime) -> bool:
        """Whether it rains now: the weather entity and/or the rain sensor (CONF_RAIN_MODE).
        A source that is missing or unavailable is left out."""
        weather: bool | None = None
        if (entity_id := self.opts.get(CONF_WEATHER)) and (state := self.hass.states.get(entity_id)):
            if state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                weather = is_rainy(state.state)
        sensor: bool | None = None
        if (entity_id := self.opts.get(CONF_RAIN_SENSOR)) and (state := self.hass.states.get(entity_id)):
            if state.state == STATE_ON:
                # a wet sensor dries slowly: "wet" counts only for a while, unless the weather agrees
                fresh = now - state.last_changed <= timedelta(minutes=RAIN_SENSOR_TRUST_MINUTES)
                sensor = fresh or bool(weather)
            elif state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                sensor = False
        if sensor is None:
            return bool(weather)
        mode = self.opts[CONF_RAIN_MODE]
        if mode == RAIN_SENSOR_ONLY or weather is None:
            return sensor
        if mode == RAIN_CONFIRM:
            return sensor and weather
        return sensor or weather

    def _weather_wait(
        self, sid: str, room: dict[str, Any], advice: Advice, heating: bool, now: datetime
    ) -> Wait | None:
        """Wait with a needed airing for drier, warmer (while heating) or cooler air, or for the
        rain to stop - at most CONF_FORECAST_WAIT hours from when the need began. Urgent needs
        never wait."""
        max_wait = float(self.opts[CONF_FORECAST_WAIT])
        if max_wait <= 0:
            return None
        if (
            advice.mould_score >= QUIET_URGENT_MOULD_SCORE
            or advice.humidity_score >= QUIET_URGENT_HUMIDITY_SCORE
            or advice.air_score >= WAIT_URGENT_AIR_SCORE
        ):
            return None
        state = self._waits.setdefault(sid, _WeatherWait(started=now))
        if not (self._forecast_hours or self._raining):
            return None
        deadline = state.started + timedelta(hours=max_wait)
        if now >= deadline:
            return None
        if state.until is not None and now >= state.until:
            state.released = True
        if state.released and not self._raining:
            return None
        if not self._forecast_hours:
            # no forecast (only a rain sensor): wait while it rains, at most until the deadline
            return Wait(deadline, WAIT_RAIN)
        quiet = bool(self.opts[CONF_QUIET_DEFER])
        wait = plan(
            self._forecast_hours,
            now,
            deadline=deadline,
            raining_now=self._raining,
            drying=not state.released and (advice.humidity_score >= 40 or advice.mould_score >= 30),
            heating=not state.released and heating,
            cooling=not state.released and advice.cooling_score >= 30,
            allowed=lambda when: not (quiet and self._quiet_at(when, room)),
        )
        if wait is not None and wait.reason != WAIT_RAIN:
            state.until = wait.until
        return wait

    def _wait_text(self, result: RoomResult) -> str | None:
        if result.deferred_until is None:
            return None
        until = dt_util.as_local(result.deferred_until).strftime("%H:%M")
        return build_wait_text(
            result.deferred_reason,
            until,
            self.language,
            result.deferred_ah_change,
            result.deferred_t_change,
            self.temperature_unit,
        )

    def _settings(self, rt: RoomRuntime) -> Settings:
        o = self.opts
        return Settings(
            rh_target=float(o[CONF_RH_TARGET]),
            rh_high=float(o[CONF_RH_HIGH]),
            rh_low=float(o[CONF_RH_LOW]),
            mould_f_rsi=float(o[CONF_F_RSI]),
            vent_interval_min=float(o[CONF_VENT_INTERVAL]),
            max_temp_drop=float(o[CONF_MAX_TEMP_DROP]),
            min_duration=float(o[CONF_MIN_DURATION]),
            max_duration=float(o[CONF_MAX_DURATION]),
            max_duration_heating=float(o[CONF_MAX_DURATION_HEATING]),
            comfort_max=float(o[CONF_COMFORT_MAX]),
            cooling_enabled=bool(o[CONF_COOLING]),
            need_threshold=float(o[CONF_NEED_THRESHOLD]),
            min_ah_diff=float(o[CONF_MIN_AH_DIFF]),
            tau_humidity=rt.learned.tau_humidity,
            tau_temperature=rt.learned.tau_temperature,
        )

    @property
    def language(self) -> str:
        return normalize_language(self.opts.get(CONF_LANGUAGE) or self.hass.config.language)

    @property
    def temperature_unit(self) -> str:
        """°C or °F for the texts, by the unit system of Home Assistant (values stay in °C inside)."""
        return (
            FAHRENHEIT if self.hass.config.units.temperature_unit == UnitOfTemperature.FAHRENHEIT else CELSIUS
        )

    # ----------------------------------------------------------------- update --
    async def _async_update_data(self) -> AdvisorData:
        now = dt_util.utcnow()
        minutes = 0.0
        if self._last_tick is not None:
            minutes = min((now - self._last_tick).total_seconds() / 60.0, 30.0)
        self._last_tick = now

        t_out, rh_out = self._outdoor()
        await self._refresh_forecast(now)
        was_raining = self._raining if self._rain_known else None
        self._raining, self._rain_known = self._rain_now(now), True
        occupied = self._occupied()
        season = self._heating_season(t_out)
        ah_out = absolute_humidity(t_out, rh_out) if t_out is not None and rh_out is not None else None
        threshold = float(self.opts[CONF_NEED_THRESHOLD])

        results: dict[str, RoomResult] = {}
        for sid, room in self.rooms.items():
            rt = self.runtime.setdefault(sid, RoomRuntime())
            results[sid] = self._evaluate_room(
                sid, room, rt, now, minutes, occupied, season, t_out, rh_out, ah_out, threshold
            )

        self._propagate_airings(now)
        self._carry_needs(results)
        await self.control.async_update(results, now)
        for res in results.values():
            self._explain_next(res)
        if results:
            await self._maybe_notify(results, now, occupied, t_out)
            if was_raining is False and self._raining:
                await self._notify_rain(results, now)
        self._save()

        return AdvisorData(
            rooms=results,
            outdoor_temperature=t_out,
            outdoor_humidity=rh_out,
            outdoor_abs_humidity=round(ah_out, 2) if ah_out is not None else None,
            occupied=occupied,
            heating_season=season,
            advice_text=self._advice_text,
            advice_title=self._advice_title,
            forecast=self._forecast_status,
            raining=self._raining,
        )

    def _evaluate_room(
        self,
        sid: str,
        room: dict[str, Any],
        rt: RoomRuntime,
        now: datetime,
        minutes: float,
        occupied: bool,
        season: bool,
        t_out: float | None,
        rh_out: float | None,
        ah_out: float | None,
        threshold: float,
    ) -> RoomResult:
        t_in = self._temperature(room.get(CONF_TEMPERATURE))
        rh_in = self._float(room.get(CONF_HUMIDITY))
        co2 = self._float(room.get(CONF_CO2))
        windows = self._airing_entities(room)  # a running fan airs the room like an open window
        window_open = any(is_window_open(self.hass.states.get(w)) for w in windows)
        windows_open = any(is_window_open(self.hass.states.get(w)) for w in room.get(CONF_WINDOWS, []))
        ah_in = absolute_humidity(t_in, rh_in) if t_in is not None and rh_in is not None else None
        heating = self._room_heating(room, season)
        if room.get(CONF_PERSONS):
            occupied = self._occupied(room[CONF_PERSONS])

        # --- window sessions & learning
        if t_in is not None and ah_in is not None and t_out is not None and ah_out is not None:
            if window_open and (rt.session is None or rt.session.closed is not None):
                # Start at the moment the window really opened - it may have been open
                # already before a restart or reload of the integration.
                opened = self._window_opened_at(windows, now)
                rt.window_opened(
                    opened, t_in, ah_in, t_out, ah_out, learnable=(now - opened) <= timedelta(minutes=2)
                )
            elif not window_open and rt.session is not None and rt.session.closed is None:
                self._window_closed(sid, rt, now)
            learned = rt.observe_session(now, t_in, ah_in)
            if learned:
                _LOGGER.debug("Room %s learned from airing: %s", room["name"], learned)
        elif not window_open and rt.session is not None and rt.session.closed is None:
            self._window_closed(sid, rt, now)

        rt.roll_day(dt_util.now().date().isoformat())
        rt.tick(now, minutes, occupied, window_open, t_in, ah_in)
        if (
            not windows
            and not self._aired_via(room)  # credited through its neighbours instead
            and self.opts[CONF_AUTO_DETECT]
            and t_out is not None
            and rt.detect_airing(now, t_out, self._last_duration.get(sid, 5.0))
        ):
            _LOGGER.debug("Room %s: airing detected from sensor drop", room["name"])
            self._airings[sid] = (1.0, self._last_duration.get(sid, 5.0))

        result = RoomResult(
            name=self.room_label(sid),
            available=None not in (t_in, rh_in, t_out, rh_out),
            window_open=window_open,
            windows_open=windows_open,
            heating=heating,
            occupied=occupied,
            t_in=t_in,
            rh_in=rh_in,
            snoozed_until=rt.snooze_until if rt.snooze_until and rt.snooze_until > now else None,
        )
        if rt.session is not None and rt.session.closed is None:
            result.window_open_minutes = (now - rt.session.start).total_seconds() / 60.0
        if not result.available:
            return result

        settings = self._settings(rt)
        advice = evaluate(
            RoomInput(
                t_in=t_in,  # type: ignore[arg-type]
                rh_in=rh_in,  # type: ignore[arg-type]
                t_out=t_out,  # type: ignore[arg-type]
                rh_out=rh_out,  # type: ignore[arg-type]
                heating=heating,
                occupied_minutes_since_vent=rt.occupied_minutes,
                co2=co2,
                window_open=window_open,
            ),
            settings,
        )
        result.advice = advice
        result.recommended = advice.need >= threshold and not window_open
        if not result.recommended:
            self._waits.pop(sid, None)  # the need is over (or the window is open): a new episode next time
        if result.recommended and (deferred := self._defer(advice, room)):
            result.recommended = False
            result.deferred_until, result.deferred_reason = deferred
        elif result.recommended and (wait := self._weather_wait(sid, room, advice, heating, now)):
            result.recommended = False
            result.deferred_until, result.deferred_reason = wait.until, wait.reason
            result.deferred_ah_change, result.deferred_t_change = wait.ah_change, wait.t_change
        parts = self._forecast_parts(rt, advice, result, settings, now, co2)
        if (
            not result.recommended
            and not window_open
            and occupied
            and result.deferred_reason != DEFERRED_QUIET_HOURS
            and (trip := self._trip(room)) is not None
            and self._needed_while_away(result, trip, parts)
        ):
            result.recommended = True
            result.before_leaving, result.leaving_at, result.back_at = True, trip.departure, trip.arrival
            result.deferred_until = result.deferred_reason = None
            result.deferred_ah_change = result.deferred_t_change = None
        result.deferred_text = self._wait_text(result)
        result.reasons_text = [reason_text(r, self.language) for r in advice.reasons]
        if result.before_leaving:
            result.reasons_text.insert(0, reason_text(NOTIFY_BEFORE_LEAVING, self.language))
        if not window_open:
            self._last_duration[sid] = advice.duration
        forecast = result.deferred_until or (now if result.recommended else self._earliest(now, parts))
        result.next_ventilation = self._stable_next(sid, forecast, now, due=result.recommended)
        result.aired_via = [self.room_label(v) for v in self._aired_via(room)]
        return result

    @staticmethod
    def _airing_entities(room: dict[str, Any]) -> list[str]:
        """Windows and doors of a room, and its fan: while any of them is open or on, it is aired."""
        return [*room.get(CONF_WINDOWS, []), *([room[CONF_FAN]] if room.get(CONF_FAN) else [])]

    @property
    def raining(self) -> bool:
        return self._raining

    def _window_closed(self, sid: str, rt: RoomRuntime, now: datetime) -> None:
        session = rt.session
        fraction = rt.window_closed(now, self._last_duration.get(sid, 5.0), float(self.opts[CONF_MIN_OPEN]))
        if fraction > 0 and session is not None:
            self._airings[sid] = (fraction, session.open_minutes)

    def _propagate_airings(self, now: datetime) -> None:
        """An airing of a room also airs the rooms that are aired through it."""
        if self._airings:
            today = dt_util.now().date().isoformat()
            for sid, room in self.rooms.items():
                if (rt := self.runtime.get(sid)) is None:
                    continue
                for via in self._aired_via(room):
                    if via in self._airings:
                        fraction, minutes = self._airings[via]
                        rt.roll_day(today)
                        rt.mark_vented(now, fraction)
                        # windows of several neighbours open at the same time are one airing
                        rt.count_shared_airing(now - timedelta(minutes=minutes), now)
        self._airings = {}

    def _carry_needs(self, results: dict[str, RoomResult]) -> None:
        """A room without own windows that needs airing is recommended through a neighbour."""
        for sid, room in self.rooms.items():
            res = results.get(sid)
            vias = [
                v
                for v in self._aired_via(room)
                if v in results and results[v].advice and not self._room_quiet(v, dt_util.now())
            ]
            if res is None or res.advice is None or not res.recommended or not vias:
                continue
            if any(results[v].window_open for v in vias):
                continue  # already being aired
            target = max(vias, key=lambda v: results[v].advice.need)  # type: ignore[union-attr]
            tres = results[target]
            tres.recommended = True
            tres.via_rooms.append(res.name)
            tres.advice.duration = max(tres.advice.duration, res.advice.duration)  # type: ignore[union-attr]
            tres.next_ventilation = res.next_ventilation or tres.next_ventilation
            self._last_duration[target] = tres.advice.duration  # type: ignore[union-attr]

    def room_label(self, sid: str) -> str:
        """Name used in notifications (the area for generically named rooms)."""
        return room_labels(self.hass, self.config_entry).get(sid, self.rooms.get(sid, {}).get("name", sid))

    def aired_through(self, sid: str) -> list[str]:
        """Rooms (subentry ids) without own windows that are aired through this room."""
        return [o for o, room in self.rooms.items() if o != sid and sid in room.get(CONF_AIRED_VIA, [])]

    def _aired_via(self, room: dict[str, Any]) -> list[str]:
        """Rooms (subentry ids) this room is aired through - only existing ones, never itself."""
        rooms = self.rooms
        return [v for v in room.get(CONF_AIRED_VIA, []) if v in rooms]

    def _window_opened_at(self, windows: list[str], now: datetime) -> datetime:
        """When the currently open window(s) of a room were opened (earliest), capped at 2 hours."""
        changed = [
            s.last_changed
            for w in windows
            if (s := self.hass.states.get(w)) is not None and is_window_open(s)
        ]
        if not changed:
            return now
        return max(min(changed), now - timedelta(hours=2))

    def _stable_next(self, sid: str, when: datetime | None, now: datetime, *, due: bool) -> datetime | None:
        """Keep "next airing" steady: recomputing it every minute moves it by seconds (or, when
        airing is due, to "now"), which would write a new state and a logbook entry every minute."""
        if when is None:
            self._next.pop(sid, None)
            return None
        when = when.replace(second=0, microsecond=0)
        prev = self._next.get(sid)
        if prev is not None and due and prev <= now:
            return prev  # due since then
        if prev is not None and not due and prev > now and abs((when - prev).total_seconds()) < 300:
            return prev
        self._next[sid] = when
        return when

    def _forecast_parts(
        self,
        rt: RoomRuntime,
        advice: Advice,
        result: RoomResult,
        s: Settings,
        now: datetime,
        co2: float | None,
    ) -> tuple[datetime | None, datetime | None]:
        """When the room is expected to need airing because of stale air and because of humidity."""
        stale = humid = None
        if co2 is None and s.need_threshold <= 80:
            at = s.need_threshold / 80.0 * s.vent_interval_min
            stale = now + timedelta(minutes=max(0.0, at - rt.occupied_minutes))
        rate = rt.learned.moisture_rate
        if rate is None:
            status = HUMIDITY_NOT_LEARNED
        elif rate <= 0.05:
            status = HUMIDITY_SLOW
        elif not advice.effective_for_humidity:
            status = HUMIDITY_NOT_EFFECTIVE
        else:
            status = HUMIDITY_REACHED
            rh_need = s.rh_target + (s.rh_high - s.rh_target) * min(s.need_threshold, 70) / 70
            ah_need = absolute_humidity(result.t_in, rh_need)  # type: ignore[arg-type]
            if ah_need > advice.abs_hum_in:
                humid = now + timedelta(minutes=(ah_need - advice.abs_hum_in) / rate * 60.0)
                status = HUMIDITY_OK
        result.stale_air_at, result.humidity_at, result.humidity_forecast = stale, humid, status
        result.stale_air_measured, result.moisture_rate = co2 is not None, rate
        return stale, humid

    def _explain_next(self, res: RoomResult) -> None:
        """The reason of *Next airing* in a code and in words (#21)."""
        if res.advice is None:
            res.next_reason = res.next_reason_text = None
            return
        lang = self.language
        if res.recommended:
            res.next_reason = NEXT_BEFORE_LEAVING if res.before_leaving else NEXT_DUE
            res.next_reason_text = build_next_text(res.next_reason, lang)
            return
        if res.deferred_until is not None:
            res.next_reason, res.next_reason_text = res.deferred_reason, res.deferred_text
            return
        humidity_hints = (
            [res.humidity_forecast]
            if res.humidity_forecast in (HUMIDITY_NOT_LEARNED, HUMIDITY_SLOW, HUMIDITY_NOT_EFFECTIVE)
            else []
        )
        stale, humid = res.stale_air_at, res.humidity_at
        if humid is not None and (stale is None or humid < stale):
            res.next_reason = NEXT_HUMIDITY
            res.next_reason_text = build_next_text(NEXT_HUMIDITY, lang, rate=res.moisture_rate)
        elif stale is not None:
            res.next_reason = NEXT_STALE_AIR
            res.next_reason_text = build_next_text(NEXT_STALE_AIR, lang, humidity_hints)
        else:
            res.next_reason = NEXT_NONE
            hints = (["co2"] if res.stale_air_measured else []) + humidity_hints
            res.next_reason_text = build_next_text(NEXT_NONE, lang, hints)

    @staticmethod
    def _earliest(now: datetime, parts: tuple[datetime | None, datetime | None]) -> datetime | None:
        candidates = [when for when in parts if when is not None]
        return min(candidates) if candidates else None

    # ---------------------------------------------------------- notifications --
    async def _maybe_notify(
        self,
        results: dict[str, RoomResult],
        now: datetime,
        occupied: bool,
        t_out: float | None,
    ) -> None:
        due = [sid for sid, res in results.items() if self._reminder_due(sid, res, now)]
        if not due:
            self._batch_since = None
        else:
            # wait a few minutes so that rooms becoming due one after another share one message
            if self._batch_since is None:
                self._batch_since = now
            if now - self._batch_since >= timedelta(minutes=float(self.opts[CONF_NOTIFY_BATCH])):
                self._batch_since = None
                await self._remind(due, results, now, t_out)
        if self._persistent_shown and not any(res.recommended for res in results.values()):
            await self._dismiss_persistent()
        await self._notify_open_windows(results, now, t_out)

    def _reminder_due(self, sid: str, res: RoomResult, now: datetime) -> bool:
        rt = self.runtime[sid]
        if not res.recommended or res.advice is None or not res.occupied or res.aired_via:
            return False
        if self._room_quiet(sid, now):
            return False
        if rt.snooze_until and rt.snooze_until > now:
            return False
        if res.before_leaving and NOTIFY_BEFORE_LEAVING not in self.notify_types:
            return False
        cooldown = timedelta(minutes=float(self.opts[CONF_NOTIFY_COOLDOWN]))
        return not (rt.last_notified and now - rt.last_notified < cooldown)

    def _near_rooms(self, results: dict[str, RoomResult], now: datetime, exclude: list[str]) -> list[str]:
        """Rooms just below the threshold join a reminder that goes out anyway
        ("while you're at it"), instead of getting their own one a little later."""
        floor = float(self.opts[CONF_NEED_THRESHOLD]) - NOTIFY_NEAR_POINTS
        cooldown = timedelta(minutes=float(self.opts[CONF_NOTIFY_COOLDOWN]))
        near = []
        for sid, res in results.items():
            rt = self.runtime[sid]
            a = res.advice
            if sid in exclude or a is None or res.recommended or res.window_open or not res.occupied:
                continue
            if res.aired_via or res.deferred_until or a.need < floor or self._room_quiet(sid, now):
                continue
            if (rt.snooze_until and rt.snooze_until > now) or (
                rt.last_notified and now - rt.last_notified < cooldown
            ):
                continue
            near.append(sid)
        return self._by_need(near, results)

    @staticmethod
    def _by_need(sids: list[str], results: dict[str, RoomResult]) -> list[str]:
        return sorted(sids, key=lambda sid: -(results[sid].advice.need if results[sid].advice else 0))

    async def _remind(
        self, due: list[str], results: dict[str, RoomResult], now: datetime, t_out: float | None
    ) -> None:
        due = self._by_need(due, results)
        also = self._near_rooms(results, now, due)
        payload = [self._room_payload(results[sid]) for sid in due]
        also_payload = [self._room_payload(results[sid]) for sid in also]
        # the whole picture: every room recommended now, also those reminded earlier
        recommended = self._by_need(
            [sid for sid, res in results.items() if res.recommended and not self._room_quiet(sid, now)],
            results,
        )
        everything = [self._room_payload(results[sid]) for sid in recommended]
        leaving = all(results[sid].before_leaving for sid in due)
        title, message = build_recommendation_message(
            everything or payload, t_out, self.language, also_payload, self.temperature_unit
        )
        previous = (self._advice_title, self._advice_text)
        self._advice_title, self._advice_text = title, message
        kind = NOTIFY_BEFORE_LEAVING if leaving else NOTIFY_RECOMMENDATION
        if self.notifications_enabled and kind in self.notify_types:
            reached = await self._notify_recommendation(due, also, recommended, results, now, t_out)
            if not reached:
                # all held back by the hourly limit: the rooms stay due, nothing happened
                self._advice_title, self._advice_text = previous
                return
        else:
            reached = set(due + also)
        for sid in due + also:
            if sid in reached:
                self.runtime[sid].last_notified = now
        self.hass.bus.async_fire(
            EVENT_RECOMMENDATION,
            {
                "entry_id": self.config_entry.entry_id,
                "rooms": payload,
                "also_rooms": also_payload,
                "outdoor_temperature": t_out,
            },
        )
        if self.opts[CONF_NOTIFY_PERSISTENT] and self.notifications_enabled and kind in self.notify_types:
            await self._show_persistent(title, message)

    async def _notify_recommendation(
        self,
        due: list[str],
        also: list[str],
        recommended: list[str],
        results: dict[str, RoomResult],
        now: datetime,
        t_out: float | None,
    ) -> set[str]:
        """Send each recipient one message with the rooms that concern them; returns the rooms told.

        A room's people are its own "People for this room" or, when empty, the global
        people; extra notify services receive every room. A recipient who gets a new
        reminder also gets the rooms reminded earlier that still need airing, so the new
        message (it replaces the old one on the phone) always shows the whole list.
        """
        cooldown = timedelta(minutes=float(self.opts[CONF_NOTIFY_COOLDOWN]))
        pending = [
            sid
            for sid in recommended
            if sid not in due
            and (last := self.runtime[sid].last_notified) is not None
            and now - last < cooldown
        ]
        targets_of = {
            sid: self.targets_for_room(self.rooms[sid], everyone=False) for sid in due + also + pending
        }
        reached: set[str] = set()
        texts: dict[tuple[tuple[str, ...], tuple[str, ...]], tuple[str, str]] = {}
        for target in sorted({t for sid in due for t in targets_of[sid]}):
            if not self._within_hourly_limit(target, now):
                continue
            mine = self._by_need([sid for sid in due + pending if target in targets_of[sid]], results)
            extra = [sid for sid in also if target in targets_of[sid]]
            key = (tuple(mine), tuple(extra))
            if key not in texts:
                rooms = [self._room_payload(results[sid]) for sid in mine]
                rooms_also = [self._room_payload(results[sid]) for sid in extra]
                title, message = build_recommendation_message(
                    rooms, t_out, self.language, rooms_also, self.temperature_unit
                )
                message = await self._ai_rewrite(message, rooms + rooms_also, t_out) or message
                texts[key] = (title, message)
            title, message = texts[key]
            await self._send(title, message, {target}, actionable_rooms=mine + extra, now=now)
            reached.update(mine + extra)
        if len(texts) == 1:
            # the advice sensor shows what was actually sent (the AI may have rewritten it)
            self._advice_title, self._advice_text = next(iter(texts.values()))
        orphans = [sid for sid in due if not targets_of[sid]]
        if orphans and not self.opts[CONF_NOTIFY_PERSISTENT]:
            # nobody to send it to: the persistent notification is the only place it shows
            rooms = [self._room_payload(results[sid]) for sid in orphans]
            title, message = build_recommendation_message(
                rooms, t_out, self.language, unit=self.temperature_unit
            )
            await self._send(title, message, set(), actionable_rooms=None)
        reached.update(orphans)
        return reached

    def _within_hourly_limit(self, target: str, now: datetime) -> bool:
        """Optional cap on messages per recipient and hour (0 = no cap)."""
        sent = [at for at in self._sent_at.get(target, []) if now - at < timedelta(hours=1)]
        self._sent_at[target] = sent
        limit = int(self.opts[CONF_NOTIFY_HOURLY_LIMIT] or 0)
        return limit <= 0 or len(sent) < limit

    async def _show_persistent(self, title: str, message: str) -> None:
        """A copy of the whole advice in Home Assistant's notifications (the bell): a phone
        may cut a long message short. One at a time, replaced by the next one and removed
        once no room needs airing."""
        await self.hass.services.async_call(
            "persistent_notification",
            "create",
            {"title": title, "message": message, "notification_id": self._persistent_id},
            blocking=False,
        )
        self._persistent_shown = True

    async def _dismiss_persistent(self) -> None:
        self._persistent_shown = False
        if self.hass.services.has_service("persistent_notification", "dismiss"):
            await self.hass.services.async_call(
                "persistent_notification",
                "dismiss",
                {"notification_id": self._persistent_id},
                blocking=False,
            )

    @property
    def _persistent_id(self) -> str:
        return f"{DOMAIN}_{self.config_entry.entry_id}"

    async def _notify_open_windows(
        self, results: dict[str, RoomResult], now: datetime, t_out: float | None
    ) -> None:
        """While a window is open: "aired enough" at the recommended time, "close it" when far over.

        Rooms that reach the same point in the same update share one message per recipient.
        """
        types = self.notify_types
        send = self.notifications_enabled
        enough: dict[str, list[str]] = {}
        close: dict[str, list[str]] = {}
        close_orphans: list[str] = []
        for sid, res in results.items():
            rt = self.runtime[sid]
            session = rt.session
            if not res.windows_open or session is None or res.advice is None:
                continue
            if self.control.handles_windows(sid, now):
                continue  # opened by the integration, which closes them itself
            recommended = self._last_duration.get(sid, res.advice.duration)
            payload = self._room_payload(res) | {
                "open_minutes": round(res.window_open_minutes),
                "recommended_minutes": round(recommended),
            }

            if res.window_open_minutes >= recommended and rt.enough_notified_for != session.start:
                rt.enough_notified_for = session.start
                self.hass.bus.async_fire(
                    EVENT_AIRED_ENOUGH, {"entry_id": self.config_entry.entry_id, **payload}
                )
                if send and NOTIFY_AIRED_ENOUGH in types:
                    # nobody of the room's people at home: the close reminder covers it
                    line = build_aired_enough_message(payload, t_out, self.language)[1]
                    for target in self.targets_for_room(self.rooms[sid], everyone=False):
                        enough.setdefault(target, []).append(line)

            # "close it" only matters when it is cold outside
            if t_out is None or res.t_in is None or res.t_in - t_out < 5:
                continue
            grace = max(5.0, recommended * 0.5) if NOTIFY_AIRED_ENOUGH in types else 2.0
            if res.window_open_minutes < recommended + grace or rt.close_reminded_for == session.start:
                continue
            rt.close_reminded_for = session.start
            self.hass.bus.async_fire(EVENT_CLOSE_WINDOW, {"entry_id": self.config_entry.entry_id, **payload})
            if send and NOTIFY_CLOSE_WINDOW in types:
                line = build_close_message(payload, t_out, self.language, self.temperature_unit)[1]
                # nobody of the room's people at home -> tell all of them, an open
                # window must not be forgotten
                targets = self.targets_for_room(self.rooms[sid], everyone=True)
                if not targets:
                    close_orphans.append(line)
                for target in targets:
                    close.setdefault(target, []).append(line)

        enough_title = text(self.language, "enough_title")
        close_title = text(self.language, "close_title")
        for target, lines in enough.items():
            if self._within_hourly_limit(target, now):
                await self._send(
                    enough_title, "\n".join(lines), {target}, actionable_rooms=None, now=now, window=True
                )
        for target, lines in close.items():  # never held back by the hourly limit
            await self._send(
                close_title, "\n".join(lines), {target}, actionable_rooms=None, now=now, window=True
            )
        if close_orphans:
            await self._send(close_title, "\n".join(close_orphans), set(), actionable_rooms=None, window=True)

    async def _notify_rain(self, results: dict[str, RoomResult], now: datetime) -> None:
        """It started to rain: tell about the windows that are open, one message per recipient.

        Only windows open when the rain starts - a window opened in the rain was opened on purpose.
        At most once in RAIN_ALERT_GAP_MINUTES, never held back by the hourly limit.
        """
        if self._rain_alerted_at and now - self._rain_alerted_at < timedelta(minutes=RAIN_ALERT_GAP_MINUTES):
            return
        # windows that the integration opened or just closed are not reported
        open_rooms = {
            sid: res
            for sid, res in results.items()
            if res.windows_open and not self.control.handles_windows(sid, now)
        }
        if not open_rooms:
            return
        self._rain_alerted_at = now
        payloads = {
            sid: {"room": res.name, "open_minutes": round(res.window_open_minutes)}
            for sid, res in open_rooms.items()
        }
        self.hass.bus.async_fire(
            EVENT_RAIN, {"entry_id": self.config_entry.entry_id, "rooms": list(payloads.values())}
        )
        if not self.notifications_enabled or NOTIFY_RAIN not in self.notify_types:
            return
        lines: dict[str, list[str]] = {}
        orphans: list[str] = []
        for sid in open_rooms:
            line = build_rain_message(payloads[sid], self.language)[1]
            # nobody of the room's people at home -> tell all of them, the rain gets in anyway
            targets = self.targets_for_room(self.rooms[sid], everyone=True)
            if not targets:
                orphans.append(line)
            for target in targets:
                lines.setdefault(target, []).append(line)
        title = text(self.language, "rain_title")
        for target, target_lines in lines.items():
            await self._send(
                title, "\n".join(target_lines), {target}, actionable_rooms=None, now=now, window=True
            )
        if orphans:
            await self._send(title, "\n".join(orphans), set(), actionable_rooms=None, window=True)

    def _room_payload(self, res: RoomResult) -> dict[str, Any]:
        a = res.advice
        assert a is not None
        return {
            "room": res.name,
            "duration_min": a.duration,
            "need": a.need,
            "temperature": res.t_in,
            "humidity": res.rh_in,
            "abs_humidity_in": a.abs_hum_in,
            "abs_humidity_out": a.abs_hum_out,
            "surface_rh": a.surface_rh,
            "expected_temp_drop": a.expected_temp_drop,
            "expected_rh_after": a.expected_rh_after,
            "heating": res.heating,
            "reasons": a.reasons,
            "reasons_text": res.reasons_text,
            "limited_by": a.limited_by,
            "via_rooms": list(res.via_rooms),
            "before_leaving": res.before_leaving,
            "leaving_at": res.leaving_at.isoformat() if res.leaving_at else None,
            "back_at": res.back_at.isoformat() if res.back_at else None,
        }

    def _ai_rooms(self, rooms: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Rooms for the AI with temperatures in the unit of Home Assistant, so it does not convert them."""
        if self.temperature_unit == CELSIUS:
            return rooms
        return [
            {
                **room,
                "temperature": None
                if room.get("temperature") is None
                else round(room["temperature"] * 1.8 + 32, 1),
                "expected_temp_drop": None
                if room.get("expected_temp_drop") is None
                else round(room["expected_temp_drop"] * 1.8, 1),
            }
            for room in rooms
        ]

    async def _ai_rewrite(
        self, fallback: str, rooms: list[dict[str, Any]], t_out: float | None
    ) -> str | None:
        entity_id = self.opts.get(CONF_AI_TASK_ENTITY)
        if not entity_id or self._ai_busy or not self.hass.services.has_service("ai_task", "generate_data"):
            return None
        lang = text(self.language, "ai_language")
        instructions = (
            f"You are a smart-home assistant. Write a short push notification {lang} "
            "(max 2 sentences, max 220 characters, no greeting, no markdown) telling the "
            "household which rooms to air out (wide-open windows) and for how many minutes. "
            "Mention the main reason briefly. Use only the numbers given. "
            f"Outdoor temperature: {format_temperature(t_out, self.temperature_unit)}. "
            f"Rooms (JSON, temperatures in {self.temperature_unit}): {self._ai_rooms(rooms)}. "
            f"Draft to improve: {fallback!r}. "
            f"{self.opts.get(CONF_AI_INSTRUCTIONS) or ''}"
        )
        self._ai_busy = True
        try:
            response = await self.hass.services.async_call(
                "ai_task",
                "generate_data",
                {"task_name": "Ventilation advice", "instructions": instructions, "entity_id": entity_id},
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # noqa: BLE001 - AI is optional, never break advice
            _LOGGER.warning("AI task failed, using built-in text: %s", err)
            return None
        finally:
            self._ai_busy = False
        data = (response or {}).get("data")
        if isinstance(data, str) and data.strip():
            return data.strip()[:500]
        return None

    def _person_notify_services(self, persons: list[str]) -> set[str]:
        ent_reg = er.async_get(self.hass)
        dev_reg = dr.async_get(self.hass)
        services: set[str] = set()
        for person in persons:
            state = self.hass.states.get(person)
            if state is None:
                continue
            for tracker in state.attributes.get("device_trackers", []):
                entry = ent_reg.async_get(tracker)
                if entry is None or entry.platform != "mobile_app" or not entry.device_id:
                    continue
                device = dev_reg.async_get(entry.device_id)
                if device is None or not device.name:
                    continue
                service = f"mobile_app_{slugify(device.name)}"
                if self.hass.services.has_service("notify", service):
                    services.add(service)
        return services

    def room_persons(self, room: dict[str, Any]) -> list[str]:
        """People who care about a room: its own people, else the global ones."""
        return list(room.get(CONF_PERSONS) or self.opts.get(CONF_PERSONS) or [])

    def targets_for_room(self, room: dict[str, Any], everyone: bool) -> set[str]:
        """Notify services for a room: phones of its people at home + extra services.

        Only people chosen in "Send only to these people" get it (none chosen = all of them);
        the others still count for presence. With `everyone` (open-window notices), when none
        of those people is at home, all of them get it - the window must not be forgotten.
        """
        o = self.opts
        targets = {s.removeprefix("notify.") for s in o.get(CONF_NOTIFY_SERVICES, [])}
        persons = self.room_persons(room)
        if only := o.get(CONF_NOTIFY_ONLY_PERSONS):
            persons = [p for p in persons if p in only]
        if o[CONF_NOTIFY_PERSONS_AT_HOME] and persons:
            at_home = [
                p for p in persons if (st := self.hass.states.get(p)) is not None and st.state == STATE_HOME
            ]
            targets |= self._person_notify_services(at_home if at_home or not everyone else persons)
        return {t for t in targets if self.hass.services.has_service("notify", t)}

    async def _send(
        self,
        title: str,
        message: str,
        targets: set[str],
        *,
        actionable_rooms: list[str] | None,
        now: datetime | None = None,
        window: bool = False,
    ) -> None:
        if not targets:
            # nobody to send it to: show it in Home Assistant; open-window notices get their own
            # id, so they are not removed together with the airing advice
            notification_id = self._persistent_id + ("_window" if window else "")
            await self.hass.services.async_call(
                "persistent_notification",
                "create",
                {"title": title, "message": message, "notification_id": notification_id},
                blocking=False,
            )
            return
        entry_id = self.config_entry.entry_id
        done, later = text(self.language, "done"), text(self.language, "snooze")
        url = str(self.opts.get(CONF_NOTIFY_URL) or "").strip()
        for target in targets:
            data: dict[str, Any] = {"title": title, "message": message}
            if target.startswith("mobile_app_"):
                # the same tag: a new message replaces the previous one instead of piling up
                extra: dict[str, Any] = {"tag": f"{DOMAIN}_{entry_id}" + ("_window" if window else "")}
                if url:
                    extra["url"] = url  # iOS
                    extra["clickAction"] = url  # Android
                if actionable_rooms and self.opts[CONF_ACTIONABLE]:
                    # the buttons act only on the rooms this recipient was told about
                    self._notified_rooms[target] = list(actionable_rooms)
                    extra["actions"] = [
                        {"action": f"{ACTION_DONE}_{entry_id}_{target}", "title": done},
                        {"action": f"{ACTION_SNOOZE}_{entry_id}_{target}", "title": later},
                    ]
                data["data"] = extra
            try:
                await self.hass.services.async_call("notify", target, data, blocking=False)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Notification via notify.%s failed: %s", target, err)
                continue
            if now is not None:
                self._sent_at.setdefault(target, []).append(now)

    @callback
    def _mobile_action(self, event: Event) -> None:
        action: str = event.data.get("action", "")
        entry_id = self.config_entry.entry_id
        done_prefix, snooze_prefix = f"{ACTION_DONE}_{entry_id}_", f"{ACTION_SNOOZE}_{entry_id}_"
        if action.startswith(done_prefix):
            rooms = self._notified_rooms.get(action.removeprefix(done_prefix), [])
            self.mark_vented(rooms)
        elif action.startswith(snooze_prefix):
            rooms = self._notified_rooms.get(action.removeprefix(snooze_prefix), [])
            self.snooze(rooms, SNOOZE_FROM_NOTIFICATION_MIN)
        else:
            return
        self.hass.async_create_task(self.async_request_refresh())

    # ------------------------------------------------------------ public API --
    def snooze(self, subentry_ids: list[str], minutes: float) -> None:
        until = dt_util.utcnow() + timedelta(minutes=minutes)
        for sid in subentry_ids:
            if sid in self.runtime:
                self.runtime[sid].snooze_until = until if minutes > 0 else None
        self._save()

    def mark_vented(self, subentry_ids: list[str]) -> None:
        """Manual airing (button, service, notification): counted with the recommended time as estimate."""
        now = dt_util.utcnow()
        today = dt_util.now().date().isoformat()
        for sid in subentry_ids:
            if (rt := self.runtime.get(sid)) is None:
                continue
            rt.mark_vented(now)
            if not self.rooms.get(sid, {}).get(CONF_WINDOWS):
                rt.roll_day(today)
                rt.count_airing(self._last_duration.get(sid, 5.0), add_minutes=True)
            self._airings[sid] = (1.0, self._last_duration.get(sid, 5.0))
        self._propagate_airings(now)
        self._save()

    def reset_learning(self, subentry_ids: list[str]) -> None:
        for sid in subentry_ids:
            if sid in self.runtime:
                old = self.runtime[sid]
                self.runtime[sid] = RoomRuntime(
                    last_vented=old.last_vented,
                    occupied_minutes=old.occupied_minutes,
                    day=old.day,
                    airing_minutes_today=old.airing_minutes_today,
                    airings_today=old.airings_today,
                    last_airing_minutes=old.last_airing_minutes,
                )
        self._save()

    async def async_set_control(self, enabled: bool) -> None:
        await self.control.async_set_enabled(enabled, dt_util.utcnow())
        self._save()
        self.async_update_listeners()

    def set_notifications(self, enabled: bool) -> None:
        self.notifications_enabled = enabled
        self._save()

    def reset_cooldown(self) -> None:
        for rt in self.runtime.values():
            rt.last_notified = None
