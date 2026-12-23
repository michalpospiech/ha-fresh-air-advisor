# Configuration

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/configuration.md) · [Contents](README.md)

Settings live in three places: the first setup, every room, and the integration's options (*Settings → Devices & services → Fresh Air Advisor → Configure*). The options are split into sections; each section can be collapsed.

Temperatures in the forms follow the unit system of Home Assistant (*Settings → System → General*): with US customary units they are in °F. The integration stores them in °C, so changing the unit system keeps the settings. The values below are in °C.

## Outdoor conditions

| Setting | Default | Meaning |
|---|---|---|
| Outdoor temperature sensor | – | A local sensor is more accurate than a weather service. Fahrenheit is converted. |
| Outdoor humidity sensor | – | Relative humidity outside. |
| Weather entity | – | Used for the temperature or the humidity whenever the sensor above is missing or unavailable. With an hourly forecast, airing can also wait for better weather (*Wait for better weather at most* in *Fine tuning*). |
| Rain sensor | – | Optional `binary_sensor` outside, on = wet (a water leak sensor works too). It reacts faster than a weather service and is used to decide whether it rains now. See [Rain now](how-it-works.md#rain-now). |
| Use the rain sensor | Together with the weather | How the rain sensor and the weather entity are combined: *Together with the weather* (rain when either says so), *Only to confirm* (rain when both say so) or *Instead of the weather* (only the sensor decides). |

At least one source of both values is required. The outdoor values drive almost everything: whether airing dries the room, the airing time, the mould risk and learning. A sensor in direct sun gives wrong values; use a radiation shield and a shaded spot, ideally on the north side.

## Presence and heating

| Setting | Default | Meaning |
|---|---|---|
| People | – | `person` entities. Recommendations go out only while at least one of them is home, and stale air accumulates only while someone is home. Empty = the home is always occupied. |
| Heating indicator | – | An `input_boolean`, `switch` or `binary_sensor` that is `on` during the heating season, or a `climate` entity whose mode is `heat`, `auto` or `heat_cool`. |
| Heating season below outdoor temperature | 14 °C (−10 to 25) | Used when no heating indicator is set: below this outdoor temperature it is the heating season. |
| Remind before the usual departure | 60 min (0–180) | How long before the usual departure (learned from the people's history) rooms are recommended that would need airing before everyone is back. 0 = off. See [Before you leave](how-it-works.md#before-you-leave). |
| Workday sensor | – | Optional `binary_sensor`, on = workday (e.g. from the Workday integration). Without it Monday to Friday are workdays. |

Do not use an entity that switches on and off during the day (e.g. the boiler running). The heating season decides whether the airing time is capped to keep the room warm, so it should stay stable for days.

## Notifications

| Setting | Default | Meaning |
|---|---|---|
| Notify phones of people at home | on | Sends to the Companion app of the selected people who are currently home. The phone is found through the person's `device_trackers`. |
| Send only to these people | – | Only these people get notifications on their phones; none chosen = everyone (as before). The others still count for presence, e.g. children whose tablet tells that they are home. A person added later gets nothing until you add them here. |
| Extra notify services | – | Always notified about every room, e.g. `notify.family` or a Telegram notifier. |
| Minimum time between reminders for a room | 120 min (10–1440) | A room is reminded again only after this time. |
| Quiet hours start / end | 22:00 / 07:00 | No airing reminders during this time. Start = end turns quiet hours off. A room can have its own (see [Room](#room)). |
| Postpone non-urgent airing during quiet hours | on | During quiet hours a room is not marked for airing unless it is urgent, and *Next airing* shows the end of the quiet hours. See [Quiet hours](how-it-works.md#quiet-hours). |
| Gather reminders for | 3 min (0–30) | Rooms that become due within this time share one message; rooms just below the threshold join it. 0 = send right away. See [One message instead of many](notifications.md#one-message-instead-of-many). |
| Maximum messages per hour per recipient | 0 (0–20) | 0 = no limit. *Window open too long* and *It's raining* are never held back. |
| Copy the advice into Home Assistant notifications | on | The full advice also appears under the bell in Home Assistant, replaced by the next one and removed once no room needs airing. |
| Notifications to send | all five | *Time to air out*, *Air out before you leave*, *Aired enough*, *Window open too long*, *It's raining*. Unchecked kinds are not sent, but entities and events still update. |
| Actionable notifications | on | Adds the *Done* and *Snooze 1 h* buttons to Companion app notifications. |
| Open on tap | – | A path of Home Assistant that tapping a phone notification opens, e.g. `/dashboard-ventilation`. |
| Notification language | Home Assistant language | Czech, Slovak, Polish, German, Hungarian, Italian or English. |

Details in [Notifications](notifications.md).

## AI (optional)

| Setting | Default | Meaning |
|---|---|---|
| AI Task entity | – | Any `ai_task` entity (OpenAI, Google, Ollama…). It rewrites the text of the *Time to air out* notification. |
| Extra instructions for the AI | – | E.g. *Be playful, address the family by name.* |

Only the text is generated. The decision and the numbers always come from the built-in model. When the AI fails, the built-in text is used.

## Fine tuning

| Setting | Default | Range | Meaning |
|---|---|---|---|
| Target humidity | 50 % | 30–70 | Relative humidity airing should reach. The humidity score starts above it. |
| High humidity | 60 % | 40–90 | Above this airing is clearly needed (humidity score 70 and more). |
| Dry air below | 35 % | 15–50 | Below this, airing is kept as short as possible. |
| Air the rooms at least every | 240 min | 30–1440 | For rooms without a CO₂ sensor: time someone has to be home since the last airing for the stale-air score to reach 80. |
| Recommend from need score | 70 % | 10–100 | A room is recommended when its need reaches this. Higher = fewer recommendations. |
| Max. temperature drop while heating | 2 °C | 0.2–6 | While heating, the airing time is cut so the room air cools by at most this much. |
| Minimum airing time | 3 min | 1–30 | No recommendation is shorter. |
| Maximum airing time | 20 min | 3–120 | Outside the heating season. |
| Maximum airing time while heating | 10 min | 2–60 | During the heating season. |
| Wall temperature factor (fRsi) | 0.70 | 0.40–0.95 | Quality of the coldest spot on the walls for the mould risk: 0.7 typical older house, 0.8+ well insulated, 0.5 poor thermal bridge. |
| Comfort temperature maximum | 25 °C | 18–32 | Above this, airing is suggested to cool the room when it is cooler outside (outside the heating season). |
| Suggest free cooling | on | | Turns the cooling score on or off. |
| Shortest opening that counts as airing | 1 min | 0–15 | Shorter openings are not counted as airing and do not reset the time since the last airing. Their minutes still count in *Airing time today*. |
| Detect airing without window sensors | on | | Recognises airing from a quick drop of temperature and humidity, or a large drop of humidity alone, in rooms without window sensors. See [Learning](learning.md#airing-detection-without-window-sensors). |
| Minimum drier outside air | 0.5 g/m³ | 0.1–3 | Airing counts as drying only when the outdoor air holds at least this much less water (absolute humidity) than the room. Below it the humidity and mould scores stay at 0. Higher = air out for humidity only when it clearly helps. See [Absolute humidity](how-it-works.md#1-absolute-humidity). |
| Keep motorized windows closed above wind | 30 km/h | 0–150 | Motorized windows opened by the integration stay closed (and are closed) when the wind of the weather entity is stronger, the gusts when it reports them. 0 = ignore the wind. See [Device control](how-it-works.md#device-control). |
| Wait for better weather at most | 3 h | 0–6 | How long a needed airing may wait when the hourly forecast of the weather entity promises drier air, warmer air while heating, cooler air on a hot day or the end of rain. Urgent airing never waits. 0 turns waiting off. See [Waiting for better weather](how-it-works.md#waiting-for-better-weather). |

## Room

| Setting | Required | Meaning |
|---|---|---|
| Name | yes | Shown on the device and in notifications. When the name does not identify the room (several rooms with the same name, or the same name as the integration), notifications use the area name instead. |
| Temperature sensor | yes | |
| Humidity sensor | yes | Relative humidity. |
| CO₂ sensor | no | Replaces the stale-air estimate based on time. |
| Windows and doors | no | Only outer windows and doors: contacts (`binary_sensor`, open = `on`) or motorized windows (`cover`, open in every state but `closed`, so also while opening or closing). Needed for learning, for the open-window and rain notifications and exact statistics. |
| Thermostats | no | One or more `climate` entities, e.g. a radiator and an air conditioner. The room is heated when any of them is in mode `heat`, `auto` or `heat_cool` (and it is the heating season); when all are in another mode, e.g. `off` or `cool`, it is not. Unavailable thermostats are left out. |
| Area | no | Assigns the room device to an area. |
| People for this room | no | The room counts as occupied only while one of them is home, and its notifications go only to their phones. Empty = the global people. |
| Aired through rooms | no | Only for rooms without their own windows. See [Rooms without windows](how-it-works.md#rooms-without-windows). |
| Quiet hours → Own quiet hours, start / end | no | Different quiet hours for this room, e.g. a kids' room that goes to bed earlier. Off = the quiet hours of the whole home. Start = end means no quiet hours for this room. See [Quiet hours](how-it-works.md#quiet-hours). |
| Device control → Fan or switch | no | A `fan`, `switch` or `input_boolean` run for the recommended airing time when the room needs airing, instead of a reminder. See [Device control](how-it-works.md#device-control). |
| Device control → Open motorized windows | no | Opens the motorized windows (`cover`) among *Windows and doors* for the recommended time and closes them again; only while someone of the room's people is home, outside quiet hours, without rain and strong wind. Needs a `cover` among the windows. |
| Device control → Dehumidifier | no | A `humidifier`, `switch` or `input_boolean` switched on at *High humidity* when airing would not help, off at *Target humidity*. |
| Device control → Run the fan and dehumidifier with nobody home | no (off) | Off = only while someone of the room's people is home. On e.g. for a garage or cellar. |
| Device control → Run the fan and dehumidifier in quiet hours | no (off) | Off = they wait for the end of the room's quiet hours. Motorized windows never open in quiet hours. |

## Several households

For a house with two households (e.g. one per floor) there are two options:

- **One instance** with *People for this room* set on each room. Each household gets only its own rooms. Thresholds are shared; quiet hours can be set per room.
- **Two instances** of the integration, one per household, each with its own people and thresholds.
