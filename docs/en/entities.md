# Entities, services and events

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/entities.md) · [Contents](README.md)

Entity IDs below are shown for an English installation; the part after the device name follows the Home Assistant language. `<room>` is the room's device name.

## Whole home

The integration's own device (named like the instance, e.g. *Ventilation*).

| Entity | State | Attributes |
|---|---|---|
| `binary_sensor.<name>_airing_recommended_somewhere` | On when at least one room is recommended | `rooms`: `{room: minutes}` of the recommended rooms |
| `sensor.<name>_advice` | `ok`, or the recommended rooms with minutes (e.g. *Bedroom 8 min*) | `title`, `message`: the last notification text (built-in or AI) |
| `sensor.<name>_outdoor_absolute_humidity` | Outdoor absolute humidity, g/m³ | `outdoor_temperature`, `outdoor_humidity`, `someone_home`, `heating_season`, `forecast` (the hourly forecast: `ok`, `no_humidity`, `not_supported`, `unavailable`, `off`, see [Troubleshooting](troubleshooting.md#airing-waits-for-better-weather)), `raining` (it rains now: weather entity and/or rain sensor, see [Rain now](how-it-works.md#rain-now)) |
| `sensor.<name>_usual_departure` | Next usual departure (timestamp), unknown without a routine | `status`: `ok`, `irregular` (no regular departure found), `no_people`, `no_history` (no recorder), `off`; `workday_departure`, `workday_return`, `workday_days` (e.g. *8/8*: days close to the usual time / days of that kind), the same with `other_` for other days. See [Before you leave](how-it-works.md#before-you-leave) |
| `switch.<name>_notifications` | Notifications on/off | – |
| `switch.<name>_automatic_control` | Automatic control of the rooms' devices on/off; off stops the devices the integration started. Only when a room has a device (see [Device control](how-it-works.md#device-control)) | – |

## Every room

Each room is its own device.

### Airing recommended

`binary_sensor.<room>_airing_recommended`: on when the room should be aired now (see [How it decides](how-it-works.md#3-airing-need-and-recommendation)). Off while a window is open and while the recommendation is postponed by the quiet hours or waits for better weather.

Attributes: `duration_min`, `need`, `reasons` (codes), `reasons_text` (in the notification language).

### Airing need

`sensor.<room>_airing_need`: 0–100 %, the highest partial score.

| Attribute | Meaning |
|---|---|
| `recommended` | Same as the binary sensor |
| `window_open` | A window of the room is open, or its fan runs |
| `heating` | The room is heated (heating season, and at least one thermostat of the room heats if it has any) |
| `occupied` | At least one of the room's people is home |
| `reasons`, `reasons_text` | Why: `humidity_high`, `mould_risk`, `co2_high`, `stale_air`, `cooling`, `air_dry_keep_short`, `outside_too_humid` |
| `humidity_score`, `mould_score`, `air_score`, `cooling_score` | Partial scores 0–100 |
| `effective_for_humidity` | Outdoor air holds at least *Minimum drier outside air* (0.5 g/m³) less water, so airing dries the room |
| `abs_humidity_outdoor` | g/m³ |
| `occupied_minutes_since_airing` | The stale-air counter |
| `device`, `device_until` | The device the integration runs in the room now (`windows`, `fan` or `dehumidifier`) and its planned end (none for the dehumidifier) |
| `snoozed_until` | End of a snooze |
| `deferred_until`, `deferred_reason` | Airing is needed but postponed until this time: `quiet_hours`, or waiting for better weather (`drier`, `warmer`, `cooler`, `rain`, see [Waiting for better weather](how-it-works.md#waiting-for-better-weather)) |
| `deferred_text` | The same in words, e.g. *Waits until 14:00: drier outside then (−1.7 g/m³)* |
| `deferred_humidity_change`, `deferred_temperature_change` | Expected change outside against now while waiting for better weather (g/m³, negative = drier; °C) |
| `before_leaving`, `leaving_at`, `back_at` | Recommended because of the usual departure at `leaving_at`, back at `back_at` (see [Before you leave](how-it-works.md#before-you-leave)) |
| `aired_via` | For a room without windows: the rooms it is aired through |
| `also_airs` | Rooms without windows whose need was added to this room's current recommendation |

### Recommended airing time

`sensor.<room>_recommended_airing_time`: minutes with windows wide open.

| Attribute | Meaning |
|---|---|
| `expected_temperature_drop` | °C after airing for the recommended time |
| `expected_humidity_after` | Relative humidity after airing, at the room temperature |
| `limited_by` | `max_duration` or `temperature` when the time was cut, otherwise empty |
| `window_open_minutes` | How long the window is open now |

### Other room sensors

| Entity | Meaning |
|---|---|
| `sensor.<room>_absolute_humidity` | Indoor absolute humidity, g/m³ |
| `sensor.<room>_dew_point` | °C; Home Assistant shows it in °F with US customary units, or in the unit chosen in the entity settings |
| `sensor.<room>_mould_risk_surface_humidity` | Relative humidity at the coldest surface, % (mould grows above about 80 %) |
| `sensor.<room>_last_aired` | Timestamp of the last airing that counted (at least 40 % of the recommended time) |
| `sensor.<room>_next_airing` | Timestamp forecast (see [Next airing](how-it-works.md#next-airing)). Attributes: `reason` (`due`, `before_leaving`, a postponing reason such as `quiet_hours` or `drier`, `stale_air`, `humidity`, `none`), `reason_text` (the same in words, e.g. *Stale air builds up while someone is home (the moisture rate is still being learned)*), `stale_air_at` and `humidity_at` (the two parts of the forecast, empty when not forecast), `humidity_forecast` (`ok`, `not_learned`, `slow`, `not_effective`, `reached`) |
| `sensor.<room>_airing_time_today` | Minutes with an open window today; resets at midnight, kept in long-term statistics. Attributes: `last_airing_minutes`, `window_open_minutes`, `estimated` (true for rooms without window sensors, where the recommended time is used) |
| `sensor.<room>_airings_today` | Number of airings today |
| `sensor.<room>_aired_through` | Only rooms with *Aired through rooms*: names of those rooms |
| `sensor.<room>_also_airs` | Only rooms that other rooms are aired through: names of those rooms |
| `button.<room>_mark_as_aired` | Marks the room as aired now. Mainly for rooms without window sensors |

### Diagnostic sensors

| Entity | Meaning |
|---|---|
| `sensor.<room>_learning_status` | `learning`, `learned`, `not_learning` (see [Learning status](learning.md#learning-status)) |
| `sensor.<room>_learned_humidity_exchange_time` | τₕ, minutes |
| `sensor.<room>_learned_cooling_time` | τₜ, minutes |

The learned-time sensors have the attributes `samples`, `moisture_rate_g_m3_h` and `recent_airings` (the last five airings: time, minutes, outdoor temperature, measured drops and the fitted τ).

## Services

Every service takes an optional `entity_id`: any entity of a room targets that room, an entity of the whole-home device targets every room of that instance. Without `entity_id` all rooms of all instances are targeted.

| Service | Fields | What it does |
|---|---|---|
| `fresh_air_advisor.snooze` | `minutes` (0–1440, default 60; 0 cancels) | No reminders for the rooms for this time |
| `fresh_air_advisor.mark_ventilated` | – | The rooms were just aired |
| `fresh_air_advisor.reset_learning` | – | Forget the learned values (see [Resetting](learning.md#resetting)) |
| `fresh_air_advisor.evaluate` | `notify` (default false) | Evaluate now. With `notify: true` the reminder cooldown is reset first, so a notification goes out if airing is recommended (quiet hours, snooze and presence still apply) |

## Events

Events fire even when the notification kind or all notifications are turned off, so automations can react their own way.

| Event | When | Data |
|---|---|---|
| `fresh_air_advisor_recommendation` | A reminder goes out (same rules as the notification, after gathering, without the notification switch) | `entry_id`, `outdoor_temperature`, `rooms`: room payloads of the due rooms, most needed first; `also_rooms`: rooms just below the threshold that join the message |
| `fresh_air_advisor_aired_enough` | An open window reached the recommended time | `entry_id`, room payload, `open_minutes`, `recommended_minutes` |
| `fresh_air_advisor_close_window` | A window stays open too long while it is cold outside | `entry_id`, room payload, `open_minutes`, `recommended_minutes` |
| `fresh_air_advisor_rain` | It started to rain while windows are open (at most once an hour, see [It's raining](notifications.md#its-raining)) | `entry_id`, `rooms`: `[{room, open_minutes}]` of the rooms with an open window |
| `fresh_air_advisor_device` | The integration switched a device of a room (see [Device control](how-it-works.md#device-control)), or noticed it was switched off or closed by hand | `entry_id`, `room`, `device` (`fan`, `windows`, `dehumidifier`), `entity_ids`, `action` (`on` = switched on or opened, `off`), `reason` (on: `needed`, `humid`; off: `done`, `dry`, `rain`, `wind`, `away`, `quiet_hours`, `airing` (a window opened or the fan started), `airing_helps`, `disabled`, `manual`), `minutes` (on: the planned time, none for the dehumidifier; off: how long it ran) |

Temperatures in attributes and events are always in °C, whatever the unit system.

Room payload: `room`, `duration_min`, `need`, `temperature`, `humidity`, `abs_humidity_in`, `abs_humidity_out`, `surface_rh`, `expected_temp_drop`, `expected_rh_after`, `heating`, `reasons`, `reasons_text`, `limited_by`, `via_rooms` (rooms without windows aired through this one), `before_leaving`, `leaving_at`, `back_at`.

Example automation: [`examples/automation_tts.yaml`](../../examples/automation_tts.yaml).

## Diagnostics

*Download diagnostics* gives the options, every room's configuration, its runtime state (learned values, last 20 airings, statistics) and the current evaluation, plus the outdoor values, the state of the forecast, the next 12 forecast hours and the rooms waiting for better weather. People (also *Send only to these people*), notify services and the instructions for the AI are replaced by `**REDACTED**`, because they usually carry names; room names, entity ids of sensors and all values stay.
