"""Constants for Fresh Air Advisor."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "fresh_air_advisor"
SUBENTRY_ROOM: Final = "room"

STORAGE_VERSION: Final = 1
UPDATE_INTERVAL_SECONDS: Final = 60

# ---- global options ---------------------------------------------------------
CONF_OUTDOOR_TEMPERATURE: Final = "outdoor_temperature"
CONF_OUTDOOR_HUMIDITY: Final = "outdoor_humidity"
CONF_WEATHER: Final = "weather"
CONF_RAIN_SENSOR: Final = "rain_sensor"
CONF_RAIN_MODE: Final = "rain_sensor_mode"
RAIN_EITHER: Final = "either"  # rain when the weather entity or the sensor says so
RAIN_CONFIRM: Final = "confirm"  # rain only when both say so
RAIN_SENSOR_ONLY: Final = "sensor_only"  # the sensor decides, the weather entity is ignored
RAIN_MODES: Final = (RAIN_EITHER, RAIN_CONFIRM, RAIN_SENSOR_ONLY)
CONF_PERSONS: Final = "persons"
CONF_HEATING_ENTITY: Final = "heating_entity"
CONF_HEATING_OUTDOOR_THRESHOLD: Final = "heating_outdoor_threshold"
CONF_LEAVE_LEAD: Final = "leave_lead_minutes"
CONF_WORKDAY: Final = "workday_entity"

CONF_NOTIFY_SERVICES: Final = "notify_services"
CONF_NOTIFY_PERSONS_AT_HOME: Final = "notify_persons_at_home"
# only these people get notifications on their phones (empty = all); the others still count for presence
CONF_NOTIFY_ONLY_PERSONS: Final = "notify_only_persons"
CONF_NOTIFY_COOLDOWN: Final = "notify_cooldown"
CONF_QUIET_START: Final = "quiet_start"
CONF_QUIET_END: Final = "quiet_end"
CONF_QUIET_DEFER: Final = "quiet_defer"
# a room with its own quiet hours (CONF_QUIET_START/END in the room data) instead of the home's
CONF_OWN_QUIET: Final = "own_quiet_hours"
CONF_CLOSE_REMINDER: Final = "close_reminder"  # legacy (<= 0.3), replaced by CONF_NOTIFY_TYPES
CONF_NOTIFY_TYPES: Final = "notify_types"
NOTIFY_RECOMMENDATION: Final = "recommendation"
NOTIFY_AIRED_ENOUGH: Final = "aired_enough"
NOTIFY_CLOSE_WINDOW: Final = "close_window"
NOTIFY_BEFORE_LEAVING: Final = "before_leaving"
NOTIFY_RAIN: Final = "rain"
NOTIFY_TYPES: Final = (
    NOTIFY_RECOMMENDATION,
    NOTIFY_BEFORE_LEAVING,
    NOTIFY_AIRED_ENOUGH,
    NOTIFY_CLOSE_WINDOW,
    NOTIFY_RAIN,
)
CONF_ACTIONABLE: Final = "actionable_notifications"
CONF_NOTIFY_BATCH: Final = "notify_batch_minutes"
CONF_NOTIFY_PERSISTENT: Final = "notify_persistent"
CONF_NOTIFY_URL: Final = "notify_url"
CONF_NOTIFY_HOURLY_LIMIT: Final = "notify_max_per_hour"
CONF_LANGUAGE: Final = "language"

CONF_AI_TASK_ENTITY: Final = "ai_task_entity"
CONF_AI_INSTRUCTIONS: Final = "ai_instructions"

CONF_RH_TARGET: Final = "rh_target"
CONF_RH_HIGH: Final = "rh_high"
CONF_RH_LOW: Final = "rh_low"
CONF_VENT_INTERVAL: Final = "vent_interval"
CONF_MAX_TEMP_DROP: Final = "max_temp_drop"
CONF_MIN_DURATION: Final = "min_duration"
CONF_MAX_DURATION: Final = "max_duration"
CONF_MAX_DURATION_HEATING: Final = "max_duration_heating"
CONF_NEED_THRESHOLD: Final = "need_threshold"
CONF_F_RSI: Final = "f_rsi"
CONF_COMFORT_MAX: Final = "comfort_max"
CONF_COOLING: Final = "cooling_enabled"
CONF_AUTO_DETECT: Final = "auto_detect"
CONF_MIN_OPEN: Final = "min_open_minutes"
CONF_FORECAST_WAIT: Final = "forecast_max_wait"
CONF_MIN_AH_DIFF: Final = "min_abs_humidity_diff"
# motorized windows stay closed above this wind speed (km/h, from the weather entity); 0 = ignore the wind
CONF_MAX_WIND: Final = "max_wind_for_windows"

# ---- room subentry ----------------------------------------------------------
CONF_ROOM_NAME: Final = "name"
CONF_TEMPERATURE: Final = "temperature"
CONF_HUMIDITY: Final = "humidity"
CONF_CO2: Final = "co2"
CONF_WINDOWS: Final = "windows"
CONF_CLIMATE: Final = "climate"
CONF_AREA: Final = "area"
CONF_AIRED_VIA: Final = "aired_via"
# device control (#14): a fan or switch run for the recommended time, a dehumidifier while airing
# would not help, the room's motorized windows (covers among CONF_WINDOWS) opened and closed
CONF_FAN: Final = "fan"
CONF_DEHUMIDIFIER: Final = "dehumidifier"
CONF_OPEN_WINDOWS: Final = "open_windows"
CONF_DEVICES_AWAY: Final = "devices_when_away"  # fan and dehumidifier also with nobody home
CONF_DEVICES_QUIET: Final = "devices_in_quiet_hours"  # fan and dehumidifier also in quiet hours
DEVICE_FAN: Final = "fan"
DEVICE_WINDOWS: Final = "windows"
DEVICE_DEHUMIDIFIER: Final = "dehumidifier"

DEFAULTS: Final = {
    CONF_HEATING_OUTDOOR_THRESHOLD: 14.0,
    CONF_LEAVE_LEAD: 60,
    CONF_NOTIFY_PERSONS_AT_HOME: True,
    CONF_NOTIFY_COOLDOWN: 120,
    CONF_QUIET_START: "22:00:00",
    CONF_QUIET_END: "07:00:00",
    CONF_QUIET_DEFER: True,
    CONF_NOTIFY_TYPES: list(NOTIFY_TYPES),
    CONF_ACTIONABLE: True,
    CONF_NOTIFY_BATCH: 3,
    CONF_NOTIFY_PERSISTENT: True,
    CONF_NOTIFY_URL: "",
    CONF_NOTIFY_HOURLY_LIMIT: 0,
    CONF_RH_TARGET: 50.0,
    CONF_RH_HIGH: 60.0,
    CONF_RH_LOW: 35.0,
    CONF_VENT_INTERVAL: 240,
    CONF_MAX_TEMP_DROP: 2.0,
    CONF_MIN_DURATION: 3,
    CONF_MAX_DURATION: 20,
    CONF_MAX_DURATION_HEATING: 10,
    CONF_NEED_THRESHOLD: 70,
    CONF_F_RSI: 0.7,
    CONF_COMFORT_MAX: 25.0,
    CONF_COOLING: True,
    CONF_AUTO_DETECT: True,
    CONF_MIN_OPEN: 1,
    CONF_FORECAST_WAIT: 3.0,
    CONF_MIN_AH_DIFF: 0.5,
    CONF_MAX_WIND: 30,
    CONF_RAIN_MODE: RAIN_EITHER,
}

# During quiet hours and while waiting for better weather, airing is postponed unless it is urgent:
QUIET_URGENT_MOULD_SCORE: Final = 50.0  # surface humidity about 77.5 %, close to the mould limit
QUIET_URGENT_HUMIDITY_SCORE: Final = 100.0  # 10 % or more above "high humidity"
WAIT_URGENT_AIR_SCORE: Final = 100.0  # CO2 at "bad" or twice the airing interval (weather wait only)
DEFERRED_QUIET_HOURS: Final = "quiet_hours"
# a rain sensor (often a water leak sensor) stays wet long after the rain: trust "wet" only
# this long after it turned on, unless the weather entity reports rain too
RAIN_SENSOR_TRUST_MINUTES: Final = 60
# "It started to rain, close the window": at most once in this time, so that a weather entity
# switching between rainy and cloudy does not send it again and again
RAIN_ALERT_GAP_MINUTES: Final = 60
# usual departures (routine.py): state of the learned routine (attribute of the usual departure sensor)
ROUTINE_OK: Final = "ok"
ROUTINE_IRREGULAR: Final = "irregular"  # history read, but no regular departure found
ROUTINE_NO_PEOPLE: Final = "no_people"
ROUTINE_NO_HISTORY: Final = "no_history"  # no recorder, or reading it failed
ROUTINE_OFF: Final = "off"  # "Remind before the usual departure" is 0
# the history is read again every night at this local time
ROUTINE_REFRESH_TIME: Final = (3, 17)
# the hourly forecast of the weather entity is read this often
FORECAST_REFRESH_MINUTES: Final = 30
# state of the forecast (diagnostics, attribute of the whole-house need sensor)
FORECAST_OK: Final = "ok"
FORECAST_NO_HUMIDITY: Final = "no_humidity"  # only temperature and rain are used
FORECAST_NOT_SUPPORTED: Final = "not_supported"  # the weather entity has no hourly forecast
FORECAST_UNAVAILABLE: Final = "unavailable"
FORECAST_OFF: Final = "off"  # no weather entity or waiting turned off

# ---- learning ---------------------------------------------------------------
DEFAULT_TAU_HUMIDITY: Final = 6.0  # minutes
DEFAULT_TAU_TEMPERATURE: Final = 60.0  # minutes
TAU_HUMIDITY_RANGE: Final = (2.0, 90.0)
TAU_TEMPERATURE_RANGE: Final = (5.0, 300.0)
MIN_OPEN_MINUTES_TO_COUNT: Final = 1.0  # default of CONF_MIN_OPEN
LEARN_TAIL_MINUTES: Final = 5.0
LEARN_MIN_MINUTES: Final = 3.0  # shorter airings carry too little information
LEARN_MAX_MINUTES: Final = 60.0  # longer ones mostly show the room already equal to outside
LEARN_MIN_AH_DIFF: Final = 1.0  # g/m³ inside vs. outside needed to learn humidity exchange
LEARN_MIN_T_DIFF: Final = 5.0  # °C inside vs. outside needed to learn cooling
LEARNED_SAMPLES: Final = 5  # usable airings after which a time constant counts as settled
# outcome of one airing for learning (state attributes of the learning status sensor)
LEARN_OK: Final = "learned"
LEARN_RESTARTED: Final = "restarted"
LEARN_TOO_SHORT: Final = "too_short"
LEARN_TOO_LONG: Final = "too_long"
LEARN_SMALL_DIFFERENCE: Final = "small_difference"
LEARN_UNCLEAR: Final = "unclear"
LEARN_RESULTS: Final = (
    LEARN_OK,
    LEARN_RESTARTED,
    LEARN_TOO_SHORT,
    LEARN_TOO_LONG,
    LEARN_SMALL_DIFFERENCE,
    LEARN_UNCLEAR,
)
AUTO_DETECT_WINDOW_MINUTES: Final = 15.0
AUTO_DETECT_TEMP_DROP: Final = 1.0
AUTO_DETECT_AH_DROP: Final = 0.6
# a drop of the absolute humidity this large counts on its own, without the temperature drop (#28):
# a thermometer far from the window barely cools down
AUTO_DETECT_AH_ONLY_DROP: Final = 1.5

# ---- events / actions -------------------------------------------------------
EVENT_RECOMMENDATION: Final = f"{DOMAIN}_recommendation"
EVENT_CLOSE_WINDOW: Final = f"{DOMAIN}_close_window"
EVENT_AIRED_ENOUGH: Final = f"{DOMAIN}_aired_enough"
EVENT_RAIN: Final = f"{DOMAIN}_rain"
EVENT_DEVICE: Final = f"{DOMAIN}_device"

# why *Next airing* says what it says (#21); postponed airing uses the deferred reason instead
NEXT_DUE: Final = "due"
NEXT_BEFORE_LEAVING: Final = "before_leaving"
NEXT_STALE_AIR: Final = "stale_air"
NEXT_HUMIDITY: Final = "humidity"
NEXT_NONE: Final = "none"
# whether the humidity part of the forecast is possible
HUMIDITY_OK: Final = "ok"
HUMIDITY_NOT_LEARNED: Final = "not_learned"  # no moisture rate learned yet
HUMIDITY_SLOW: Final = "slow"  # the learned rate is at most 0.05 g/m³ per hour
HUMIDITY_NOT_EFFECTIVE: Final = "not_effective"  # airing would not dry the room now
HUMIDITY_REACHED: Final = "reached"  # humidity is already at the level the forecast waits for
ACTION_DONE: Final = "VENTADV_DONE"
ACTION_SNOOZE: Final = "VENTADV_SNOOZE"
SNOOZE_FROM_NOTIFICATION_MIN: Final = 60
# rooms this many need points below the threshold join a reminder that goes out anyway
NOTIFY_NEAR_POINTS: Final = 15.0

SERVICE_SNOOZE: Final = "snooze"
SERVICE_MARK_VENTILATED: Final = "mark_ventilated"
SERVICE_RESET_LEARNING: Final = "reset_learning"
SERVICE_EVALUATE: Final = "evaluate"
ATTR_MINUTES: Final = "minutes"
ATTR_NOTIFY: Final = "notify"
