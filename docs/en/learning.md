# Learning

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/learning.md) · [Contents](README.md)

Every room is different: a small room with a large window airs out in two minutes, a large room with one small window takes ten. Heavy walls keep the heat, light ones lose it fast. The integration learns three properties of every room and uses them for the airing time and the forecast.

| What | Default | Used for | Needs |
|---|---|---|---|
| Humidity exchange time τₕ | 6 min | How long to air to dry the room | Window sensors |
| Cooling time τₜ | 60 min | How long to air without cooling the room too much | Window sensors, cold outside |
| Moisture rate | – | *Next airing* forecast | Only the room's sensors |

A fan of the room set in *Device control* counts like a window sensor: the room learns from its runs too (see [Device control](how-it-works.md#device-control)). In a room with both windows and a fan, the learned values mix both.

## The model

After a window opens, the indoor value (absolute humidity or temperature) approaches the outdoor value exponentially:

```
x(t) = x_out + (x_start − x_out) · e^(−t/τ)
```

The **time constant τ** says how fast: after τ minutes about 63 % of the difference between inside and outside is gone, after 2τ about 86 %, after 3τ about 95 %. Humidity exchanges fast (minutes), because only the air is replaced. Temperature is much slower (tens of minutes), because walls and furniture keep the heat and warm the fresh air again.

## How an airing is learned

1. **The window opens.** The integration stores the indoor temperature and absolute humidity, and the outdoor values.
2. **While it is open**, it keeps the lowest indoor values.
3. **After it closes**, it waits another 5 minutes, because wireless sensors report with a delay, and keeps watching for the lowest values.
4. From the start value, the lowest value, the outdoor value and the time the window was open, it computes τ:

   ```
   τ = −minutes / ln((x_lowest − x_out) / (x_start − x_out))
   ```

5. The new value is limited to a sane range (τₕ 2–90 min, τₜ 5–300 min) and merged into the learned value by a **moving average**. Early airings count more: the first airing replaces the default completely, the second counts half, the third a third, the fourth a quarter. From the fifth airing on, every new airing counts 20 %. The room gets its own values quickly, and a single odd airing does not throw them off later.

### When an airing is used

| Condition | Why |
|---|---|
| The window was open 3–60 min | Shorter openings carry too little information; after an hour the room is mostly equal to outside and the end of the curve tells nothing. |
| The integration saw the window open | When the window was already open at a restart of Home Assistant or a reload of the integration, the start values are unknown. |
| Humidity: inside and outside differ by at least 1 g/m³ | Without a difference nothing measurable happens. |
| Cooling: it is at least 5 °C colder outside | Same; in summer the cooling time cannot be learned. |
| A clear change was measured | The lowest value moved by more than 3 % and less than 97 % of the difference. Otherwise the sensor did not react (too far from the window, too slow) or the room equalised completely. |

Humidity and cooling are judged separately: one airing in autumn can teach the humidity exchange but not the cooling.

## Learning status

The diagnostic sensor **Learning status** of every room shows where learning is:

| State | Meaning |
|---|---|
| Learning | Fewer than 5 usable airings for humidity, or (during the heating season) for cooling. |
| Learned | At least 5 usable airings for humidity and, during the heating season, also for cooling. Learning continues with every airing; the values only change more slowly. |
| Not learning | The room has no window sensors (e.g. a room aired through other rooms). The time constants stay at the defaults; the moisture rate is still learned. |

Outside the heating season the cooling time cannot be learned, so the state depends only on the humidity exchange.

Attributes:

| Attribute | Meaning |
|---|---|
| `humidity_airings`, `temperature_airings` | Number of airings used for each value. |
| `airings_needed` | 5. |
| `progress` | 0–100 %. During the heating season both values count half; outside it only the humidity. |
| `last_airing_at`, `last_airing_minutes` | The last airing that was judged. |
| `last_airing_humidity`, `last_airing_temperature` | How it was used: `learned`, or why not: `restarted` (window already open at a restart), `too_short`, `too_long`, `small_difference` (inside and outside too similar), `unclear` (no clear change measured). |

The learned values themselves are the diagnostic sensors **Learned humidity exchange time** and **Learned cooling time**. Their attributes show the number of samples, the moisture rate and the last five airings with the measured drops.

## Moisture rate

While a room is closed and someone is home, the integration measures how fast its absolute humidity rises (g/m³ per hour), in steps of at least 30 minutes. Drops (the heating dries the air, a door opened) and rises over 3 g/m³ per hour (a shower) are ignored. The value is averaged (new measurement 20 %) and used for the humidity part of the [Next airing](how-it-works.md#next-airing) forecast. It is shown as `moisture_rate_g_m3_h` on the learned-time sensors.

## Airing detection without window sensors

In rooms without window sensors (and when *Detect airing without window sensors* is on), an airing is recognised when, within 15 minutes, the temperature drops by at least 1 °C **and** the absolute humidity by at least 0.6 g/m³, or the absolute humidity alone drops by at least 1.5 g/m³ (a thermometer far from the window barely cools down), while it is at least 3 °C warmer inside than outside. It then counts as a full airing with the recommended time, and the next detection is possible after 45 minutes. Nothing is learned from it. Rooms aired through other rooms do not use detection; their airings come from the neighbours.

## Resetting

The service `fresh_air_advisor.reset_learning` forgets the learned values of the targeted rooms (or all rooms). Use it after a change that makes the old values wrong: new windows, a moved sensor, a renovation. The statistics of the day and the time since the last airing are kept.

## Diagnostics

*Download diagnostics* on the integration or a room device gives a JSON file with the settings, the learned values, the last 20 airings with their measured drops and the current evaluation of every room. Attach it when reporting a problem. Names of people are hidden in it (see [Diagnostics](entities.md#diagnostics)).
