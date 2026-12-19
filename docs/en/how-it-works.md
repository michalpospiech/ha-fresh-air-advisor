# How it decides

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/how-it-works.md) · [Contents](README.md)

Every 60 seconds, and right after a window (contact or motorized window) changes, the integration evaluates every room. This chapter follows that evaluation step by step. All values in brackets are the defaults; they can be changed in [Configuration](configuration.md). Where the formulas and defaults come from is in [Sources and assumptions](sources.md).

## 1. Absolute humidity

Relative humidity (RH) depends on temperature: cold air at 90 % RH holds less water than warm air at 50 % RH. Airing dries a room only when the outdoor air holds less water, so the integration compares **absolute humidity** (AH, grams of water per m³ of air). It is computed from temperature and RH with the Magnus formula (constants of Sonntag 1990, valid from −45 to 60 °C).

Airing is considered **effective for humidity** when the outdoor AH is at least *Minimum drier outside air* (0.5 g/m³) lower than the indoor AH. This is the attribute `effective_for_humidity` of the *Airing need* sensor.

Example: 22 °C and 60 % inside is 11.6 g/m³. 0 °C and 90 % outside is 4.4 g/m³. Airing removes water, even though the outdoor RH is higher.

## 2. Partial scores

Each room gets four scores from 0 to 100.

### Humidity

Counted only when airing is effective for humidity and the indoor RH is above the target (50 %).

- Between the target and *High humidity* (60 %) the score rises linearly from 0 to 70.
- Above *High humidity* it continues from 70 to 100 over the next 10 % RH.
- From 40 on, the reason *high humidity* is shown.

When airing is not effective and the RH is above *High humidity*, the score stays 0 and the reason *outside is more humid, airing won't help* is shown.

### Mould risk

Mould grows when the relative humidity **at a surface** stays above about 80 %. The coldest spots (corners, window reveals, thermal bridges) are colder than the room air, so the RH there is higher than the RH the sensor shows. The integration estimates the temperature of the coldest spot from the temperature factor fRsi (EN ISO 13788):

```
T_surface = T_out + fRsi · (T_in − T_out)
```

With the indoor AH at that temperature it computes the surface RH. That is the *Mould risk (surface humidity)* sensor. The score is 0 at 70 % surface RH and rises linearly to 100 at 85 %. It is counted only when airing is effective for humidity. From 30 on, the reason *mould risk on cold surfaces* is shown.

Example: 21 °C and 55 % inside, −5 °C outside, fRsi 0.7: the coldest spot has 13.2 °C and a surface RH of about 88 %. The score is 100.

### Stale air

- **With a CO₂ sensor:** 0 at 800 ppm, 100 at 1400 ppm. From 50 on, the reason *high CO₂* is shown.
- **Without CO₂:** the integration counts the minutes **someone has been home with the window closed** since the last airing. The score rises from 0 to 80 over the interval *Air the rooms at least every* (240 min), and from 80 to 100 over the same time again. From 70 on, the reason *not aired for a long time* is shown.

Who counts as "someone" is described in [Presence](#presence).

### Free cooling

Only outside the heating season and when *Suggest free cooling* is on. The score rises when the room is warmer than *Comfort temperature maximum* (25 °C), it is at least 2 °C cooler outside, and the outdoor air is not humid (airing effective for humidity, or outdoor RH below 80 %). It reaches 100 at 3 °C above the comfort maximum. From 30 on, the reason *free cooling* is shown.

## 3. Airing need and recommendation

```
need = max(humidity, mould risk, stale air, cooling)
```

A room is **recommended** for airing when:

- the need is at least *Recommend from need score* (70 %),
- the window is closed,
- the recommendation is not postponed by the quiet hours or while waiting for better weather (see below).

Shortly before the usual departure a room can also be recommended below the threshold, see [Before you leave](#before-you-leave).

That is the *Airing recommended* binary sensor. A room without windows is never recommended for itself; its need is passed to a neighbour (see [Rooms without windows](#rooms-without-windows)).

## 4. Airing time

The recommended time assumes **windows wide open** (shock ventilation), not tilted.

1. **Base time by outdoor temperature.** The colder it is, the faster the air exchanges:

   | Outdoor | ≤ −5 °C | 0 °C | 5 °C | 10 °C | 15 °C | 20 °C | ≥ 25 °C |
   |---|---|---|---|---|---|---|---|
   | Minutes | 4 | 5 | 8 | 12 | 16 | 22 | 30 |

   Values in between are interpolated linearly.

2. **Drying.** When the humidity score is at least 40 or the mould score at least 30, the time is extended until the indoor AH would drop to the AH of the target humidity. With the learned humidity exchange time τₕ (6 min by default):

   ```
   f = (AH_in − AH_target) / (AH_in − AH_out)        (at most 0.95)
   t = −τₕ · ln(1 − f)
   ```

3. **Cooling.** When the cooling score is at least 30, the time is extended to *Maximum airing time*.

4. **Dry air.** When the indoor RH is below *Dry air below* (35 %), it is colder outside and no drying is needed, the time is shortened to 60 % of the base time (at least *Minimum airing time*). The reason *air is dry, keep it short* is shown.

5. **Maximum.** At most *Maximum airing time* (20 min), or *Maximum airing time while heating* (10 min) during the heating season. The attribute `limited_by` is then `max_duration`.

6. **Heat.** While heating, the time is cut so the room air cools by at most *Max. temperature drop while heating* (2 °C). With the learned cooling time τₜ (60 min by default):

   ```
   t = −τₜ · ln(1 − ΔT_max / (T_in − T_out))
   ```

   The attribute `limited_by` is then `temperature`.

7. **Minimum.** At least *Minimum airing time* (3 min).

The *Recommended airing time* sensor also shows the **expected effect**: the temperature drop `ΔT · (1 − e^(−t/τₜ))` and the RH after airing, judged at the room temperature (the air warms up again from the walls and furniture).

## Quiet hours

Nobody gets up at night to open a window. With *Postpone non-urgent airing during quiet hours* on (default), a room that needs airing during the quiet hours (22:00–07:00) is **not marked for airing**:

- *Airing recommended* stays off,
- *Next airing* shows the end of the quiet hours,
- the *Airing need* sensor has the attributes `deferred_until` (end of the quiet hours) and `deferred_reason` (`quiet_hours`).

Airing is still recommended during the quiet hours when it is **urgent**:

- the mould score is at least 50 (surface RH about 77.5 %, close to the mould limit), or
- the humidity score reaches 100 (RH at least 10 % above *High humidity*).

No airing reminder is sent during the quiet hours either way; it comes when the quiet hours end, if the room still needs it. With the option off, the quiet hours only hold back notifications, as in versions before 0.6.

A room can have its **own quiet hours** (room settings → *Quiet hours*), e.g. a kids' room that goes to bed at 19:00 while the rest of the home is quiet from 22:00. Everything above then follows the room's own hours: the room waits from 19:00 and is not named in reminders, nor in another room's reminder (the *While you're at it* line included), while the other rooms are reminded until 22:00. A room without windows is not aired through a neighbour during that neighbour's quiet hours. *Postpone non-urgent airing during quiet hours* stays one switch for the whole home.

## Waiting for better weather

With a **weather entity that has an hourly forecast** (met.no, Google Weather, OpenWeatherMap and most others), a room that needs airing may wait a little for better conditions instead of being recommended at once. The forecast is read every 30 minutes with `weather.get_forecasts`.

The forecast is used only as a **change against the current hour**, added to the measured outdoor values: a weather service is often a few degrees or percent off for one house, but the change over the next hours is usually right. For example: the outdoor sensor shows 6.1 g/m³, the forecast 6.5 g/m³ now and 4.8 g/m³ at 14:00, so 14:00 is expected at 6.1 − 1.7 = 4.4 g/m³.

Every forecast hour up to *Wait for better weather at most* (3 h) **from when the need began** is compared with now. An hour is skipped when rain is forecast (condition *rainy*, *pouring*, *lightning-rainy*, *snowy-rainy* or *hail*, a probability of at least 50 % or at least 0.5 mm) and when it falls in the quiet hours (with *Postpone non-urgent airing during quiet hours* on). An hour is better when:

| Reason | When | Gain |
|---|---|---|
| `drier` | The room needs drying (humidity score at least 40 or mould score at least 30) and it will be at least 1 g/m³ drier outside | g/m³ drier |
| `warmer` | The room is heated and it will be at least 3 °C warmer outside, so less heat is lost; when the room also needs drying, the air must not hold more than 0.3 g/m³ more water | °C warmer / 3 |
| `cooler` | Free cooling is wanted (cooling score at least 30, not heated) and it will be at least 3 °C cooler outside | °C cooler / 3 |

Waiting costs too: **0.1 of the gain per hour** of waiting. The hour with the highest `gain − 0.1 · hours` wins, if that is at least 1. So 1 g/m³ drier is worth waiting for in the next hour, but in three hours it has to be at least 1.3 g/m³.

When it **rains now** (see [Rain now](#rain-now)) and no hour is better, the airing waits for the first hour without rain. When the rain lasts until the end of the waiting time, airing is recommended anyway.

While a room waits:

- *Airing recommended* stays off and no reminder is sent,
- *Next airing* shows the hour it waits for,
- the *Airing need* sensor has `deferred_until`, `deferred_reason` (`drier`, `warmer`, `cooler` or `rain`), the expected change outside (`deferred_humidity_change` in g/m³, `deferred_temperature_change` in °C) and a readable `deferred_text`, e.g. *Waits until 14:00: drier outside then (−1.7 g/m³)*.

When the hour comes, airing is recommended and is not postponed again for better weather; only fresh rain can still hold it back until the waiting time is over. Airing **never waits** when it is urgent: mould score at least 50, humidity score 100, or air score 100 (CO₂ at the *bad* level, or twice the airing interval).

Without a weather entity, with a weather entity without an hourly forecast, or with *Wait for better weather at most* set to 0, airing is recommended at once as before. Without humidity in the forecast, only `warmer`, `cooler` and `rain` are possible. The attribute `forecast` of the *Outdoor absolute humidity* sensor shows which case applies.

### Rain now

Whether it rains **now** comes from the state of the weather entity (*rainy*, *pouring*, *lightning-rainy*, *snowy-rainy* or *hail*) and, if set, from the **rain sensor**. *Use the rain sensor* decides how they are combined:

| Option | Rain now when |
|---|---|
| Together with the weather (default) | the weather entity or the sensor says so |
| Only to confirm | both say so (for a sensor that sometimes reports rain wrongly) |
| Instead of the weather | the sensor says so |

A sensor that is unavailable or unknown is left out, and so is the weather entity. A rain sensor, especially a water leak sensor, stays wet long after the rain, so **"wet" counts only for 60 minutes** after the sensor turned on, unless the weather entity reports rain too.

With a rain sensor but **without an hourly forecast**, the airing waits while it rains, at most *Wait for better weather at most* from when the need began; *Next airing* shows that latest time. The attribute `raining` of the *Outdoor absolute humidity* sensor shows the combined result. When the rain starts while a window is open, the notification [It's raining](notifications.md#its-raining) comes.

## Before you leave

Nobody airs an empty home. The integration learns when the household **usually leaves and comes back** and, shortly before a usual departure, recommends rooms that would need airing before everyone is back.

**Learning the routine.** At start and every night at 3:17 it reads the history of the *People* (`person` entities) from the recorder, the last 10 full days (the recorder keeps 10 days by default). From it:

- it finds the times **everyone was away for at least 2 hours** (one person arriving as another leaves is no gap);
- for every day it takes the **first** such absence that started that day;
- separately for **workdays** and **other days**: the usual departure is the median time, if at least 3 days and at least 60 % of all days of that kind had a departure within **±30 minutes** of it; the usual return is the median return of those days.

Workdays are Monday to Friday, or the days the *Workday sensor* (e.g. from the Workday integration) was on at noon. With 10 days of history the weekend usually has too few days for a routine of its own. A room with its own *People for this room* gets the routine of those people.

**Before the departure.** From *Remind before the usual departure* (60 min) before today's usual departure, while someone of the room's people is home, a room that is not recommended yet is recommended when:

- **stale air** would be due before the departure (stale air builds up only while someone is home, so it does not count after you leave), or
- **humidity** would be due before the usual return (at the learned moisture rate, see [Next airing](#next-airing)), or
- the room is **waiting for better weather** past the departure: then it is aired now instead.

Such a room has `before_leaving` (with `leaving_at` and `back_at`) on *Airing need*, the reason *before you leave*, and goes out in a reminder titled **Air out before you leave** (its own kind in *Notifications to send*). It is not recommended during the quiet hours. *Remind before the usual departure* = 0 turns it off.

The *Usual departure* sensor shows the next usual departure and the learned times.

## Presence

A room counts as **occupied** when at least one of its people is home (`person` state `home`):

- the room's own *People for this room*, if set,
- otherwise the global *People*,
- with no people at all, the home is always occupied.

Occupancy decides two things: the stale-air counter runs only while the room is occupied and closed, and airing reminders go out only while someone of the room's people is home.

## Heating season

It is the heating season when the heating indicator is on (a `climate` entity in mode `heat`, `auto` or `heat_cool`), or, without an indicator, when it is colder outside than the threshold (14 °C). A room with thermostats is heated only when at least one of them heats (mode `heat`, `auto` or `heat_cool`), so a radiator and an air conditioner can share a room; when all are `off` (or `cool`), it is not heated even in the heating season. Unavailable thermostats are left out. Heating matters for the airing time (step 4.5 and 4.6), the free-cooling score and learning of the cooling time.

## What counts as airing

- **Window sensor:** the window was open for at least *Shortest opening that counts as airing* (1 min). The stale-air counter drops by the share of the recommended time the window was open, multiplied by 1.25; from 80 % of the recommended time on, it is reset completely. From 40 % of the recommended time on, the airing is recorded as *Last aired*.
- **Mark as aired** (button, service, *Done* in a notification): a full airing. In rooms without window sensors it is counted in the statistics with the recommended time.
- **Fan** of the room (see [Device control](#device-control)): while it is on, like an open window.
- **Detected airing** in rooms without window sensors (see [Learning](learning.md#airing-detection-without-window-sensors)): a full airing with the recommended time.

## Rooms without windows

A room without its own windows (e.g. an inner hallway) cannot be aired directly. Set **Aired through rooms** to the neighbouring rooms it gets its air from. Then:

- The room **never gets its own reminder**.
- When it needs airing, the neighbour **with the highest need** is recommended instead. It gets the **longer** of both airing times and the note *keep the door open: Hallway*. If a window of one of the neighbours is already open, nothing more is recommended.
- **Every airing of the neighbours counts for this room too**: window sensor, *Mark as aired*, *Done* in a notification. *Last aired*, *Airings today* and *Airing time today* update. The share of the airing is taken over from the neighbour. Windows of several neighbours open at the same time count as **one** airing; only the minutes not counted yet are added.
- Airing detection from sensor drops is off for such a room.
- The room gets the sensor *Aired through*, the neighbours get *Also airs*.

The time constants of such a room are not learned (it has no window sensors); its learning status is *Not learning*.

## Device control

A room can let the integration switch its devices instead of only advising (room settings → *Device control*, off by default):

- **Fan or switch** (`fan`, `switch` or `input_boolean`), e.g. a fan in a garage, cellar or bathroom,
- **Open motorized windows**: the motorized windows (`cover`) among the room's *Windows and doors*,
- **Dehumidifier** (`humidifier`, `switch` or `input_boolean`).

The whole home gets the switch **Automatic control** (only when a room has a device). Switched off, the integration starts nothing and at once switches off or closes everything it started. Every switching fires the event `fresh_air_advisor_device` (see [Events](entities.md#events)).

### Fan

The fan is switched on when all of these hold:

- the room is recommended for airing (after the quiet hours and waiting for better weather, see above),
- it is not snoozed,
- at least one of the room's people is home, or *Run the fan and dehumidifier with nobody home* is on,
- it is not the room's quiet hours, or *Run the fan and dehumidifier in quiet hours* is on; then the fan also runs when airing is postponed only by the quiet hours,
- the fan is off and available,
- the room's motorized windows do not open instead (see below).

It runs for the recommended airing time at the start and is then switched off. The room gets **no airing reminder** for it. While the fan is on (switched by the integration or by hand), the room counts as aired like with an open window: the stale-air counter, *Last aired*, *Airings today* and learning (see [What counts as airing](#what-counts-as-airing)). *Aired enough*, *Window open too long* and *It's raining* are only for windows. Airing detection from sensor drops is off in a room with a fan.

A fan that is still off 2 minutes after it was switched on, or later, was switched off by hand. The integration then leaves it off until the need is over, and the room gets the usual reminder. The same when the fan is unavailable or the command fails. A fan that is already on is left alone.

### Motorized windows

The windows are opened when all of these hold:

- the room is recommended for airing and not snoozed,
- at least one of the room's people is home; without any people set they never open (the home would always count as occupied),
- it is not the room's quiet hours (motorized windows never open in quiet hours),
- it does not rain (see [Rain now](#rain-now)),
- the wind is not above *Keep motorized windows closed above wind* (30 km/h): the wind speed of the weather entity, the gusts when it reports them; without a weather entity or wind data the wind is not checked,
- all motorized windows of the room are available.

They are closed again after the recommended airing time, or at once when it starts to rain, the wind rises above the limit, everyone of the room's people leaves, the room's quiet hours begin or *Automatic control* is switched off. When they are all closed by hand (2 minutes after opening or later), the integration leaves them until the need is over. A room with both uses the windows when they may open, otherwise the fan.

For windows opened by the integration there is no *Aired enough*, *Window open too long* or *It's raining*, and none for 5 minutes after it closed them.

### Dehumidifier

The dehumidifier is switched on when the relative humidity is at least *High humidity* (60 %) and airing would not help (the air outside is not at least *Minimum drier outside air* drier, attribute `effective_for_humidity` false), no window is open and no fan runs, someone of the room's people is home and it is not the room's quiet hours (or the two switches of the room allow it), and the dehumidifier is off and available.

It is switched off at *Target humidity* (50 %), or when a window opens or the fan starts, the air outside becomes dry enough for airing to help, the room's quiet hours begin or everyone leaves (unless allowed), or *Automatic control* is switched off. Switched off by hand, it stays off until the conditions to start it are no longer met. The integration only switches it on and off; the dehumidifier's own humidity setting stays in charge too.

### After a restart

Every device started by the integration is stored with its planned end. After a restart or reload, a fan is switched off and windows are closed at the planned time, and a dehumidifier keeps running until the room is dry.

## Next airing

The *Next airing* sensor is a forecast:

- When the room is recommended: the moment it became due.
- When postponed by the quiet hours: the end of the quiet hours. When waiting for better weather: the hour it waits for.
- Otherwise the earlier of:
  - **stale air** (only without a CO₂ sensor and with a threshold of at most 80): when the occupied minutes reach `threshold / 80 · interval`. With the defaults that is 210 minutes of someone being home. The forecast assumes someone will be home the whole time, so it moves when nobody is.
  - **humidity** (needs the learned moisture rate, see [Learning](learning.md#moisture-rate), and airing effective for humidity): when the indoor RH reaches `target + (high − target) · min(threshold, 70) / 70`, at the learned rate.

The value is rounded to minutes and changes only when the new forecast differs by at least 5 minutes. Otherwise every recalculation would write a new state.

The attributes say why, in the language of the notifications:

- `reason`: `due` (recommended now), `before_leaving`, the postponing reason (`quiet_hours`, `drier`, `warmer`, `cooler`, `rain`), `stale_air` or `humidity` (the earlier part), `none` (no forecast),
- `reason_text`: the same in words. For a postponed airing it is the waiting text (*Waits until 07:00: quiet hours*). When stale air comes first or there is no forecast, it says why humidity is not forecast: *the moisture rate is still being learned* (`humidity_forecast: not_learned`), *humidity builds up only slowly* (learned rate at most 0.05 g/m³ per hour, `slow`), *airing would not dry the room now* (`not_effective`); without a stale-air forecast also *stale air is measured by the CO₂ sensor*,
- `stale_air_at`, `humidity_at`: both parts of the forecast, rounded to minutes,
- `humidity_forecast`: `ok`, `not_learned`, `slow`, `not_effective`, or `reached` (humidity is already at the level the forecast waits for).

## Snooze

*Snooze 1 h* in a notification, or the `snooze` service, suppresses reminders for the room for the given time. The room can still be recommended (the entity shows it); only the notification waits.
