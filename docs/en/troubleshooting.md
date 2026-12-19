# Troubleshooting

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/troubleshooting.md) · [Contents](README.md)

## No notification came

Go through the conditions in [Notifications](notifications.md#time-to-air-out):

1. Is *Airing recommended* on? If not, the need is below the threshold, a window is open, or it is postponed by the quiet hours or waits for better weather (attributes `deferred_until` and `deferred_text` on *Airing need*).
2. Is anyone of the room's people at home? (attribute `occupied` on *Airing need*)
3. Is it the quiet hours (22:00–07:00 by default, or the room's own)?
4. Was the room reminded less than 120 minutes ago, or is it snoozed (`snoozed_until`)?
5. Reminders are gathered for 3 minutes before they go out, and *Maximum messages per hour per recipient* may hold one back.
6. Is the *Notifications* switch on and *Time to air out* checked in *Notifications to send*?
7. Does the person have a phone with the Companion app among their `device_trackers`? Without any recipient a persistent notification is created in Home Assistant instead.

The event `fresh_air_advisor_recommendation` (Developer tools → Events) shows whether the integration decided to remind; if it fires, the problem is in the delivery.

## *Last aired* stays empty

*Last aired* records an airing that reached at least 40 % of the recommended time. Shorter openings only partly reset the stale-air counter. Openings shorter than *Shortest opening that counts as airing* (1 min) do not count at all. Rooms without window sensors need *Mark as aired*, *Done* in a notification, or airing detection.

## The learned values do not change

Look at the **Learning status** sensor of the room. The attributes `last_airing_humidity` and `last_airing_temperature` say why the last airing was not used:

| Value | What to do |
|---|---|
| `too_short` | Air for at least 3 minutes. |
| `too_long` | Airings longer than 60 minutes are not used. |
| `small_difference` | Inside and outside are too similar (humidity less than 1 g/m³ apart, or less than 5 °C colder outside). Normal in summer and in mild weather; learning continues when the difference is larger. |
| `unclear` | The sensor did not show a clear change. It may be too far from the window, behind furniture, or report too rarely. |
| `restarted` | The window was already open when Home Assistant started. |

*Not learning* means the room has no window sensors.

## *Next airing* is far away or empty

The forecast assumes someone will be home the whole time. When the moisture rate is not learned yet, only stale air is forecast; with a CO₂ sensor and no moisture rate, there is no forecast at all. Right after an airing the forecast is far, because both humidity and stale air start from low values. The attribute `reason_text` of *Next airing* tells which case it is. See [Next airing](how-it-works.md#next-airing).

## It recommends airing although it is humid outside

The decision uses **absolute** humidity. Cold air at 90 % RH holds much less water than warm air inside, so airing dries the room. When the outdoor air really holds more water, the reason *outside is more humid, airing won't help* is shown and the humidity does not count. The outdoor air has to hold at least *Minimum drier outside air* (0.5 g/m³) less water; raise it when airing for a small difference does not help in your home.

## The mould risk looks high

The mould risk is the relative humidity at the coldest spot of the walls, estimated with the fRsi factor (0.7 by default). In a well insulated house with modern windows, raise it to 0.8 or more. Values up to about 70 % are fine; mould grows above about 80 % when it lasts for days.

## The recommended time is short in winter

While heating, the time is capped so the room cools by at most 2 °C, and at most 10 minutes. In cold weather the air exchanges fast, so a few minutes wide open are enough. Tilted windows are not shock ventilation: they cool the walls around the window without exchanging much air.

## The notification shows only some rooms

A phone shows only the first lines of a notification until you tap or long-press it. The rooms are listed with the most needed first, and the whole advice is in Home Assistant under the bell (*Copy the advice into Home Assistant notifications*).

## The open-window notifications came at night

*Aired enough* and *Window open too long* are not held back by the quiet hours: a window left open at night should not be forgotten. Turn the kinds off in *Notifications to send* if you do not want them.

## Airing waits for better weather

The attribute `deferred_text` on *Airing need* says until when and why, e.g. *Waits until 14:00: drier outside then (−1.7 g/m³)*. Urgent airing never waits. To air at once, set *Wait for better weather at most* to 0. If it never waits, look at the attribute `forecast` of the *Outdoor absolute humidity* sensor:

| `forecast` | Meaning |
|---|---|
| `ok` | The hourly forecast with humidity is used |
| `no_humidity` | The forecast has no humidity: only warmer, cooler air and rain are considered |
| `not_supported` | The weather entity has no hourly forecast (some services offer only a daily one) |
| `unavailable` | The weather entity or its forecast is not available right now |
| `off` | No weather entity, or *Wait for better weather at most* is 0 (a rain sensor still holds airing back while it rains) |

It waits because of rain although it stopped? A rain sensor may still be wet: "wet" counts for at most 60 minutes unless the weather agrees. A sensor that reports rain wrongly: set *Use the rain sensor* to *Only to confirm*.

## No "Air out before you leave"

Look at the *Usual departure* sensor. Its `status`:

| `status` | Meaning |
|---|---|
| `ok` | A routine was found; `workday_departure` / `other_departure` show the times |
| `irregular` | The history was read, but no departure happened on most days within ±30 minutes (at least 3 days and 60 % of the days of that kind) |
| `no_people` | No *People* are set |
| `no_history` | The recorder is not running or could not be read |
| `off` | *Remind before the usual departure* is 0 |

With a routine, the reminder comes only when the room would need airing before you are back (see [Before you leave](how-it-works.md#before-you-leave)) and *Air out before you leave* is checked in *Notifications to send*. After setting it up, the routine is read at the next start or at 3:17 at night.

## No "It's raining"

The notification needs a source of rain: the weather entity or the rain sensor (attribute `raining` of the *Outdoor absolute humidity* sensor). It comes only

- when the rain **starts** while the window is already open (not for a window opened in the rain, not after a restart),
- for rooms with window contacts or motorized windows,
- at most once an hour,
- with *It's raining* checked in *Notifications to send*.

A weather service often reports rain late. A rain sensor outside reacts within minutes (see [Rain now](how-it-works.md#rain-now)).

## The fan or the windows did not start

Look at the event `fresh_air_advisor_device` in *Developer tools → Events* and at the attribute `device` of *Airing need*. Then check:

1. Is *Automatic control* on, and is the room recommended (*Airing recommended*)?
2. Is someone of the room's people home and is it outside the room's quiet hours? The fan and the dehumidifier have switches for both; motorized windows never open without someone home, in quiet hours, in rain or above the wind limit, and never in a room without people set.
3. Is the device available and off? A device that is already on is left alone.
4. Was it switched off or closed by hand (`reason: manual`)? Then it waits until the need is over and you get the usual reminder.

## Reporting a problem

Open an issue on [GitHub](https://github.com/michalpospiech/ha-fresh-air-advisor/issues) with the diagnostics file (*Download diagnostics* on the integration) and a description of what you expected.
