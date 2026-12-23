# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.8.1] - 2026-12-23

### Fixed
- **Airing not detected without a window sensor when the thermometer barely cools down** ([#28](https://github.com/michalpospiech/ha-fresh-air-advisor/issues/28)): a drop of the absolute humidity by at least 1.5 g/m³ within 15 minutes now counts as an airing on its own. Until now the temperature also had to drop by at least 1 °C, which a thermometer far from the window often does not.

## [0.8.0] - 2026-12-19

### Added
- **Send only to these people** in *Notifications* ([#10](https://github.com/michalpospiech/ha-fresh-air-advisor/issues/10)): only the chosen people get notifications on their phones, the others still count for presence (e.g. children whose tablet tells that they are home). None chosen = everyone, as before, so existing installations do not change. A person added later gets nothing until they are added here. *Window open too long* and *It's raining* go to the chosen people even when only the others are at home.
- **°F** ([#9](https://github.com/michalpospiech/ha-fresh-air-advisor/issues/9)): temperatures in the notification texts, the reasons for waiting and the settings (heating season threshold, maximum temperature drop, comfort temperature maximum) follow the unit system of Home Assistant. With US customary units they are in °F; a difference of 2 °C is shown as 3.6 °F. The settings are still stored in °C, so nothing changes for existing installations. The AI gets the temperatures in the same unit. Attributes and events stay in °C.
- **Quiet hours per room** ([#15](https://github.com/michalpospiech/ha-fresh-air-advisor/issues/15)): a room can have its own quiet hours (room settings → *Quiet hours*), e.g. a kids' room that goes to bed earlier than the rest of the home. During them the room waits with non-urgent airing, is left out of airing reminders (also of other rooms' reminders) and the weather plan skips them, while the other rooms follow the home's quiet hours. Until now the quiet hours held back reminders for all rooms at once. Without own quiet hours nothing changes.
- **Device control** ([#14](https://github.com/michalpospiech/ha-fresh-air-advisor/issues/14)), opt-in per room (room settings → *Device control*): a **fan or switch** runs for the recommended airing time instead of a reminder; **motorized windows** (covers among *Windows and doors*) open for the recommended time and close again, only while someone of the room's people is home, outside quiet hours, without rain and when the wind is not above *Keep motorized windows closed above wind* (new in *Fine tuning*, 30 km/h), and close at once when it starts to rain, the wind rises or everyone leaves; a **dehumidifier** runs from *High humidity* to *Target humidity* while airing would not help. Two switches per room let the fan and the dehumidifier run with nobody home and in quiet hours. A running fan counts as airing like an open window. Devices switched off or closed by hand stay off until the need is over, and the room gets the usual reminder. A new switch *Automatic control* turns it all off and stops what the integration started; every switching fires the event `fresh_air_advisor_device`. Runs are kept over a restart.
- **Why *Next airing* says what it says** ([#21](https://github.com/michalpospiech/ha-fresh-air-advisor/issues/21)): new attributes of *Next airing*: `reason` (`due`, `before_leaving`, a postponing reason, `stale_air`, `humidity`, `none`) and `reason_text` in the language of the notifications, e.g. *Stale air builds up while someone is home (the moisture rate is still being learned)*, plus both parts of the forecast (`stale_air_at`, `humidity_at`) and `humidity_forecast` (`ok`, `not_learned`, `slow`, `not_effective`, `reached`). Right after an airing it shows at once why the next one is far away.

### Changed
- Fresh Air Advisor is in the default Marketplace catalog (and the HACS default list): find it by searching in *Settings → Marketplace*, no need to add the repository by link.

## [0.7.1] - 2026-12-14

### Fixed
- **Diagnostics no longer contain people's names.** *Persons* (global and per room), *notify services* and the *instructions for the AI* are replaced by `**REDACTED**` in the downloaded diagnostics, which the troubleshooting guide asks to attach to public GitHub issues.

## [0.7.0] - 2026-12-11

### Added
- **Motorized windows.** *Windows and doors* of a room also accept `cover` entities (motorized windows, roof windows). A cover counts as open in every state but `closed`, so also while opening or closing; unknown and unavailable count as closed. Learning, statistics and the open-window notifications work as with a window contact.
- **It's raining.** A new notification kind: when it starts to rain (weather entity or rain sensor) while windows are open, one message lists the rooms with an open window. Only windows that are open when the rain starts, at most once an hour, not after a restart in the rain, also during the quiet hours and never held back by the hourly limit. When none of the room's people is home, all of them get it. On for existing installations that send *Window open too long*. New event `fresh_air_advisor_rain` with `rooms: [{room, open_minutes}]`, fired even when the notification is off - e.g. to close motorized windows.
- **Minimum drier outside air** in *Fine tuning* (0.5 g/m³ by default, 0.1–3): how much less water the outdoor air must hold for airing to count as drying. Before, the 0.5 g/m³ were fixed.
- **Sources and assumptions**, a new chapter of the documentation (English and Czech): which formulas and defaults rest on standards and guidelines (Magnus formula per WMO, mould limit and fRsi per EN ISO 13788 / DIN 4108-2, CO₂ guide values of the German Environment Agency and EN 16798-1, shock ventilation times, the single-zone decay model of ISO 12569) and which are the integration's own choices.

### Changed
- **Several thermostats in a room** (e.g. a radiator and an air conditioner). The room is heated when any of them heats; unavailable ones are left out. Rooms with one thermostat are migrated automatically.

### Fixed
- Home Assistant 2026.8 and later warned that the rooms link to the whole-house device with the deprecated `via_device` (it stops working in 2027.8). They now use `via_device_id`; older Home Assistant versions keep `via_device`.

## [0.6.0] - 2026-12-07

### Added
- **Air out before you leave.** From the recorder history of the *People* (last 10 days, read at start and every night) the integration learns when the household usually leaves (everyone away for at least 2 hours) and comes back, separately for workdays and other days; a routine needs at least 3 days and 60 % of the days of that kind within ±30 minutes. *Remind before the usual departure* (60 min by default, 0 = off) before today's usual departure, rooms are recommended when stale air would be due before leaving, humidity before the usual return, or the room would wait for better weather past the departure. New notification kind *Air out before you leave* (on for existing installations that send *Time to air out*), new *Workday sensor* option, new *Usual departure* sensor, and the attributes `before_leaving`, `leaving_at`, `back_at` on *Airing need* (also in the event payload).
- **Waiting for better weather.** With a weather entity that has an hourly forecast, a room that needs airing may wait up to *Wait for better weather at most* (3 h by default, in *Fine tuning*, 0 = off) for a clearly better hour: at least 1 g/m³ drier outside when the room needs drying, at least 3 °C warmer while heating (less heat lost), at least 3 °C cooler for free cooling, or the first hour without rain while it rains. Each hour of waiting costs 0.1 of the gain. The forecast is used as a change against now, added to the outdoor sensors. Urgent airing (close to the mould limit, very humid, CO₂ at the bad level) never waits. While waiting, *Airing recommended* is off, *Next airing* shows the planned hour and *Airing need* has `deferred_until`, `deferred_reason` (`drier`, `warmer`, `cooler`, `rain`), `deferred_humidity_change`, `deferred_temperature_change` and a readable `deferred_text` (also for the quiet hours). The *Outdoor absolute humidity* sensor has the new attributes `forecast` and `raining`.
- **Rain sensor** (optional, *Outdoor conditions*): any `binary_sensor` outside, on = wet, e.g. a water leak sensor. *Use the rain sensor* combines it with the weather entity: *Together with the weather* (default, rain when either says so), *Only to confirm* (both) or *Instead of the weather*. "Wet" counts for 60 minutes after the sensor turned on unless the weather reports rain too, because such sensors dry slowly. With a rain sensor but no hourly forecast, airing waits while it rains, at most the maximum wait.
- **Reminders are gathered into one message.** When a room becomes due, the integration waits *Gather reminders for* (3 min by default, 0 = right away) so rooms that follow shortly come in the same message. Rooms just below the threshold (up to 15 points) join it on one line *While you're at it: …* instead of getting their own message a little later.
- **The whole list in every message.** A new reminder to a recipient also lists the rooms reminded earlier that still need airing, and it replaces the previous one on the phone (same notification tag). *Aired enough* and *Window open too long* for several windows in the same update come in one message too.
- **Copy in Home Assistant notifications** (on by default): the full advice also appears under the bell, replaced by the next one and removed once no room needs airing. A phone may cut a long message short.
- **Open on tap**: a Home Assistant page (e.g. your ventilation dashboard) that tapping a phone notification opens.
- Optional **Maximum messages per hour per recipient** (0 = no limit). *Window open too long* is never held back.
- The event `fresh_air_advisor_recommendation` has the new field `also_rooms`.
- **Learning status** sensor for every room (diagnostic): *Learning*, *Learned* or *Not learning* (no window sensor). Attributes show how many airings were used for the humidity exchange and the cooling time, the progress, and how the last airing was used - or why not: the window was already open at a restart, open for less than 3 or more than 60 minutes, inside and outside too similar, or no clear change measured.
- Option **Postpone non-urgent airing during quiet hours** (on by default, in *Notifications*).
- **Detailed documentation** in English and Czech in `docs/`: getting started, every setting, how the integration decides, learning, notifications, entities, services and events, troubleshooting.

### Changed
- Rooms in a reminder are listed by need, the most needed first, so the most important one stays visible when the phone shortens the message. Each line is shorter ("Kitchen: 8 min (high humidity)"); "windows wide open" moved to the last line.
- **Quiet hours now also postpone the recommendation itself**, not only the notification. During quiet hours a room is not marked for airing unless it is urgent (surface humidity close to the mould limit, or humidity at least 10 % above *High humidity*), and *Next airing* shows the end of the quiet hours. The *Airing need* sensor has the new attributes `deferred_until` and `deferred_reason`. Turn the option off to get the previous behaviour.

### Fixed
- Everything fixed in [0.5.1](https://github.com/michalpospiech/ha-fresh-air-advisor/releases/tag/0.5.1): a room without windows counted one airing several times.

## [0.5.1] - 2026-12-04

### Fixed
- **A room without windows counted one airing several times.** When the windows of several of its neighbours were open at the same time, *Airings today* of the room (e.g. a hallway) went up once for every window and the minutes were added up. Airings of the neighbours that overlap in time now count as one airing, and only the minutes not counted yet are added.

## [0.5.0] - 2026-12-04

### Added
- **Rooms without windows** (e.g. an inner hallway) can be *aired through* neighbouring rooms (room setting *Aired through rooms*). Such a room never gets its own airing reminder. When it needs fresh air, the neighbour that needs it most is recommended instead, for the longer of both airing times and with a note to keep the door open. Every airing of those neighbours (window sensor, *Mark as aired*, *Done* in a notification) also counts for this room: *Last aired*, *Airings today* and *Airing time today*. Automatic airing detection is off for such rooms.
- Sensors **Aired through** (on a room without windows: the rooms it is aired through) and **Also airs** (on those rooms: the inner rooms they also air), so the setup is visible on the room's device page. They exist only for rooms that use *Aired through rooms*.
- Attributes `aired_via` and `also_airs` on the *Airing need* sensor.
- **Italian** translation: settings, entity names, services and notifications, plus `README.it.md`.
- A guide for translators in the README (fixing a wording, adding a language).

### Fixed
- **Next airing** no longer changes every minute. While airing was due it jumped to "now" on every update, and the forecast moved by seconds, so each minute wrote a new state and a new logbook entry (visible in the device's *Activity*). It now stays at the moment airing became due, and a forecast only changes when it moves by 5 minutes or more.

## [0.4.2] - 2026-12-03

### Fixed
- **A window that was already open when Home Assistant restarted or the integration reloaded** (e.g. after an update or a settings change) was timed only from the reload. The "aired enough" and "close the window" notifications came late or not at all, and the airing could count as too short, so *Last aired* stayed empty. The open time now starts when the window sensor changed to open. Such an airing is still counted, but not used for learning, because its starting values are unknown.
- **Notifications name the room by its area when the room's own name doesn't identify it** (several rooms with the same name, or a room named like the integration, e.g. every room called "Ventilation" in its own area). Previously such notifications showed only that generic name.

## [0.4.1] - 2026-12-03

### Added
- **German and Hungarian** translations of the settings and the notifications, and README in both languages. All READMEs link to each other.

## [0.4.0] - 2026-12-03

### Added
- **Airing time today** and **Airings today** sensors per room (reset at local midnight, kept in long-term statistics). Rooms without window sensors count manual or detected airings with the recommended time as an estimate (`estimated` attribute).
- **"Aired enough" notification** when an open window reaches the recommended time, so you know you can close it; event `fresh_air_advisor_aired_enough`.
- **Choose which notifications to send** (options → Notifications): time to air out, aired enough, close the window. Events still fire for every kind.
- **Shortest opening that counts as airing** (options → Fine tuning, default 1 min, was fixed at 2 min). Shorter openings are not counted as an airing and do not reset the time since the last airing.
- **Slovak and Polish** translations of the settings and the notifications (next to English and Czech). The notification language follows Home Assistant unless set in the options. README in Czech, Slovak and Polish.

### Changed
- With "aired enough" enabled, the close-window reminder comes later (recommended time + half of it, at least 5 min) instead of 2 minutes after the recommended time.
- The *Remind to close windows* switch is replaced by the notification kinds; turning it off in 0.3 and older is respected until the options are saved again.

## [0.3.0] - 2026-12-03

### Changed
- **Notifications follow the room's people** (floors / households). When a room has *People for this room*, its airing reminders, close-window alerts and the *Done* / *Snooze 1 h* buttons go only to their phones; each person gets one notification with just their rooms. Rooms without their own people use the global people as before; extra notify services still receive every room.
- The *Done* / *Snooze 1 h* buttons now act only on the rooms listed in that notification.

## [0.2.0] - 2026-12-03

### Changed
- **Renamed to Fresh Air Advisor, domain `fresh_air_advisor`** (was `ventilation_advisor`). The old domain is already used by other community integrations, which made the Marketplace show a foreign icon and would block inclusion in the catalog. Services are now `fresh_air_advisor.*`, events `fresh_air_advisor_recommendation` and `fresh_air_advisor_close_window`, and the release asset `fresh_air_advisor.zip`. **Upgrading from 0.1.x:** remove the old integration and its repository, install this version and set the rooms up again (learned values start from scratch).

## [0.1.1] - 2026-12-03

### Added
- Brand icon (`brand/icon.png`, `brand/icon@2x.png`), shown in Home Assistant 2026.3+ and in the Marketplace before installation.

### Changed
- README: installation through the Home Assistant Marketplace (2026.11+); HACS instructions kept for older versions.
- CI: the HACS action runs without ignored checks, as required for the Marketplace catalog.

## [0.1.0] - 2026-12-03

### Added
- First release.
- Per-room ventilation advice from temperature and humidity: absolute humidity indoors vs. outdoors, mould risk on the coldest surface, stale air (CO₂ or occupied time since the last airing) and free cooling in summer.
- Recommended airing time that respects the heating season (maximum room-air temperature drop) and keeps airing short when the air is already dry.
- Presence: global and per-room people; reminders only go to the phones of people at home.
- Learning from window sensors (air exchange and cooling time constants), moisture build-up rate and a forecast of the next airing; airing detection for rooms without window sensors.
- Notifications with quiet hours, cooldown, close-window reminders and actionable *Done* / *Snooze 1 h* buttons; optional notification text written by an AI Task entity.
- Services `snooze`, `mark_ventilated`, `reset_learning`, `evaluate`; events `ventilation_advisor_recommendation` and `ventilation_advisor_close_window`.
- Czech and English translations.
