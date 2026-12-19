# Fresh Air Advisor for Home Assistant

![Fresh Air Advisor](https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/hero.png)

[![Validate](https://github.com/michalpospiech/ha-fresh-air-advisor/actions/workflows/ci.yml/badge.svg)](https://github.com/michalpospiech/ha-fresh-air-advisor/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/michalpospiech/ha-fresh-air-advisor?include_prereleases)](https://github.com/michalpospiech/ha-fresh-air-advisor/releases)
[![Marketplace](https://img.shields.io/badge/HA%20Marketplace-default-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)

🇬🇧 **English** · 🇨🇿 [Čeština](README.cs.md) · 🇸🇰 [Slovenčina](README.sk.md) · 🇵🇱 [Polski](README.pl.md) · 🇩🇪 [Deutsch](README.de.md) · 🇭🇺 [Magyar](README.hu.md) · 🇮🇹 [Italiano](README.it.md)

📖 **[Documentation](docs/en/README.md)** · [Dokumentace česky](docs/cs/README.md)

Tells you **when** to air out **which room** and **for how long**, without cooling your home down while the heating is on.
It uses only the temperature and humidity sensors you already have. CO₂ sensors and window contacts make it better but aren't required.

- 💧 **Physics, not guesswork.** It compares *absolute* humidity inside and out, so it never tells you to open a window when the air outside is more humid.
- 🍄 **Mould risk.** It estimates the relative humidity on the coldest wall surface (EN ISO 13788 temperature factor).
- 🫁 **Stale air.** It uses CO₂ if you have a sensor. Otherwise it counts how long people were home since the last airing.
- 🔥 **Heating aware.** Shock ventilation is kept short enough that the room air cools by at most your limit (default 2 °C). Very dry winter air gets the shortest possible exchange.
- 🌦️ **Waits for better weather.** With an hourly forecast it can hold a non-urgent airing for a few hours (3 h by default) when it will be clearly drier outside, warmer while heating, cooler on a hot day, or when it rains right now (weather entity or your own rain sensor).
- 🚪 **Before you leave.** It learns from the presence history when you usually leave and come back, and an hour before you go it reminds you to air rooms that would need it while nobody is home.
- 🏠 **Presence aware.** Choose the people who count. Reminders go only to the phones of people who are at home, and stale air builds up only while someone is home. Each room can have its own people (for example, the kids' room). You can also choose who gets notifications at all, e.g. only the parents while the children's tablets still count for presence.
- 🎓 **Learns your home.** From every window opening it learns how fast each room exchanges air and how fast it cools down, and it learns how quickly moisture builds up. These values feed the duration calculation and the "next airing" forecast.
- 🪟 **While the window is open.** An *aired enough* notice when the recommended time is reached, and a *close the window* reminder if it stays open much longer in the cold. If nobody is home, everyone of the room gets it. When it starts to rain, it tells you which windows are open. Motorized windows (`cover`) work as window sensors too.
- 🌀 **Runs your devices, if you want.** Per room: a fan or switch runs for the recommended time instead of a reminder, motorized windows open and close again (only with someone home, outside quiet hours, without rain and strong wind), and a dehumidifier runs when it is humid and airing would not help. One switch turns it all off.
- 🤖 **Optional AI.** Pick any [AI Task](https://www.home-assistant.io/integrations/ai_task/) entity (OpenAI, Google, Ollama…) and it writes the notification text. The decisions and numbers always come from the built-in model.
- 📱 **Notifications that don't pile up.** Rooms are gathered into one message, most needed first, and a new one replaces the old one on the phone. *Done* and *Snooze 1 h* buttons, a copy under the bell in Home Assistant, tap to open your dashboard, quiet hours, an optional hourly limit and a global on/off switch.
- 🌍 **Languages**: English, Czech, Slovak, Polish, German, Hungarian and Italian, for both the settings and the notifications. Temperatures in °C or °F, by your Home Assistant unit system.

If Fresh Air Advisor helps you, you can support its further development:

<a href="https://www.buymeacoffee.com/poskol"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20beer&emoji=%F0%9F%8D%BA&slug=poskol&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a beer" height="60"></a>

## Documentation

The full documentation explains everything in detail ([česky](docs/cs/README.md)):

| Chapter | What you find there |
|---|---|
| [Getting started](docs/en/getting-started.md) | Installation, first setup, adding rooms, the first days |
| [Configuration](docs/en/configuration.md) | Every setting with its default, range and meaning |
| [How it decides](docs/en/how-it-works.md) | Absolute humidity, mould risk, stale air, the need score, the airing time, quiet hours, rooms without windows, the forecast |
| [Learning](docs/en/learning.md) | What it learns from window sensors, when an airing is used, the learning status |
| [Notifications](docs/en/notifications.md) | Kinds, recipients, timing, buttons, AI texts |
| [Entities, services and events](docs/en/entities.md) | Every entity and attribute, services, events, diagnostics |
| [Troubleshooting](docs/en/troubleshooting.md) | No notification, nothing learned, odd forecast |
| [Sources and assumptions](docs/en/sources.md) | Standards and guidelines behind the formulas and defaults, and what is the integration's own choice |

## Screenshots

Screenshots are from a Czech installation; with Home Assistant in another language everything appears in that language.

| Room device | Notification settings | Room setup |
|---|---|---|
| <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/room.png" alt="Room device with sensors" width="420"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/options.png" alt="Notification options" width="260"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/add-room.png" alt="Room setup form" width="260"> |

## Installation

**Home Assistant 2026.11+ (Marketplace):** *Settings → Marketplace*, search for **Fresh Air Advisor**, install it and follow the setup.

Or with one click (with [My Home Assistant](https://my.home-assistant.io/) set up):

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=michalpospiech&repository=ha-fresh-air-advisor&category=integration)

**Older versions with HACS:** HACS → search for **Fresh Air Advisor** → download, restart Home Assistant, then *Settings → Devices & services → Add integration → Fresh Air Advisor*.

Then click **Add room** on the integration card for every room. Requires Home Assistant 2025.9 or newer (config subentries).

## Configuration

| Where | What |
|---|---|
| Initial setup | Outdoor temperature and humidity sensors and/or a weather entity, the people, a heating-season indicator |
| **Add room** | Temperature and humidity sensor (required); CO₂ sensor, window/door contacts or motorized windows (`cover`), thermostats, area, room-specific people, own quiet hours and device control: fan, motorized windows, dehumidifier (optional) |
| Options | Notifications (which kinds to send - time to air out / before you leave / aired enough / close the window / it's raining; phones of people at home, extra notify services, quiet hours, cooldown, buttons, language), AI, fine tuning |

**Floors or households**: give rooms their own **People for this room** (e.g. upstairs = one family, downstairs = another).
A room then counts as occupied only while one of its people is home, and its reminders, *Done*/*Snooze* buttons and close-window alerts go only to their phones. Extra notify services still receive every room.
A room can also have its **own quiet hours**, e.g. a kids' room that goes to bed earlier. Two separate instances (one per household) work too if you want different thresholds.

**Rooms without windows** (e.g. an inner hallway): set **Aired through rooms** to the neighbouring rooms it gets its air from.
The room then never gets its own reminder; when it needs fresh air, the neighbour that needs it most is recommended with a note to keep the door open, and every airing of those neighbours (window sensor or *Mark as aired*) also counts for this room.

**Heating season**: either an entity you choose (an `input_boolean`, a switch, or a `climate` whose `hvac_mode` isn't `off`) or outdoor temperature below a threshold (default 14 °C).
A room can have several thermostats (e.g. a radiator and an air conditioner); it counts as heated when any of them heats, and not when all are `off`.

## Entities

Each room gets its own device:

| Entity | Meaning |
|---|---|
| `binary_sensor.<room>_airing_recommended` | Air the room now |
| `sensor.<room>_airing_need` | 0–100 % score; attributes show the partial scores and reasons |
| `sensor.<room>_recommended_airing_time` | Minutes with the window wide open; attributes show the expected temperature drop and humidity afterwards |
| `sensor.<room>_absolute_humidity`, `_dew_point` | g/m³ and °C |
| `sensor.<room>_mould_risk_surface_humidity` | RH at the coldest surface (mould grows above about 80 %) |
| `sensor.<room>_last_aired`, `_next_airing` | Timestamps; *next* is a forecast |
| `sensor.<room>_airing_time_today`, `_airings_today` | Minutes with an open window and number of airings today (reset at midnight, kept in long-term statistics). Rooms without window sensors count manual or detected airings with the recommended time as an estimate |
| `sensor.<room>_aired_through`, `_also_airs` | Only for rooms set up with *Aired through rooms*: the rooms it is aired through, and on those rooms the inner rooms they also air |
| `sensor.<room>_learning_status` (diagnostic) | *Learning*, *Learned* or *Not learning*; attributes show the progress and why the last airing was or was not used |
| `sensor.<room>_learned_*` (diagnostic) | Learned time constants and the last airings |
| `button.<room>_mark_as_aired` | For rooms without window sensors |

Whole house: `binary_sensor.*_airing_recommended_somewhere`, `sensor.*_advice` (the last message), `sensor.*_outdoor_absolute_humidity`, `switch.*_notifications`.

## Services and events

- `fresh_air_advisor.snooze` (`entity_id`, `minutes`), `mark_ventilated`, `reset_learning`, `evaluate` (`notify: true` ignores the cooldown).
  Target any entity of a room, or a whole-house entity to target all rooms.
- Event `fresh_air_advisor_recommendation`: `{rooms: [{room, duration_min, need, reasons, …}], outdoor_temperature}`
- Event `fresh_air_advisor_aired_enough`: `{room, open_minutes, recommended_minutes, …}` (window open for the recommended time)
- Event `fresh_air_advisor_close_window`: `{room, open_minutes, recommended_minutes, …}`
- Event `fresh_air_advisor_rain`: `{rooms: [{room, open_minutes}]}` (it started to rain while windows are open; e.g. close motorized windows)

Events fire even for notification kinds you turned off, so you can handle them your own way.

Use the events to build your own automations, for example announcing the advice on a speaker. See [`examples/`](examples).

## How it decides

```
need = max(humidity, mould, stale air / CO₂, free cooling)      0–100
recommend when need ≥ threshold (70) and the window is closed
           (during quiet hours only when urgent: close to the mould limit or far above "high humidity")
notify when someone (of the room's people) is home, outside the room's quiet hours, not snoozed and past the cooldown
```

**Duration** starts from a rule of thumb for shock ventilation (4–5 min below 0 °C, up to 30 min in summer).
It is extended until humidity would fall to the target, using the learned humidity exchange time τₕ.
While heating, it is capped so the room air cools by at most the limit: `t = −τₜ · ln(1 − ΔT_max / (T_in − T_out))`, using the learned cooling time τₜ.
If the indoor air is already dry (below 35 % RH), airing is kept as short as possible.

**Learning**: every window opening between 3 and 60 minutes is fitted to `x(t) = x_out + (x_0 − x_out)·e^(−t/τ)`.
The fit uses the lowest value seen up to 5 minutes after closing, because wireless sensors report with a delay.
The time constants are averaged (early samples count more, then α = 0.2). The *Learning status* sensor shows the progress.

All the details are in the [documentation](docs/en/README.md).
While the room is closed and occupied, the moisture rise in g/m³·h is tracked and used to forecast the next airing.

## Translations

The integration speaks English, Czech, Slovak, Polish, German, Hungarian and Italian. Corrections and new languages are very welcome.

**Fix a wording.** Open an [issue](https://github.com/michalpospiech/ha-fresh-air-advisor/issues) with the language, the current text and your suggestion. Or edit the file right on GitHub with the ✏️ button: GitHub makes a fork and a pull request for you.

**Add a language** (`xx` = the language code Home Assistant uses, e.g. `fr`, `nl`, `es`):

1. Copy `custom_components/fresh_air_advisor/translations/en.json` to `translations/xx.json` and translate only the values. Keep the keys and the structure. This file holds the settings, entity names, services and the notification kinds.
2. In `custom_components/fresh_air_advisor/messages.py` (the texts of the notifications):
   - add `"xx"` to `LANGUAGES`,
   - add an `"xx": "…"` line to every entry of `REASONS`,
   - add an `"xx": {…}` block to `TEXTS` (copy the `"en"` block). Keep the placeholders in braces as they are (`{room}`, `{minutes}`, `{why}`, `{rooms}`, `{t}`, `{drop}`, `{open}`, `{rec}`). `ai_language` stays in English, e.g. `"in French"`.
3. Optional: a short `README.xx.md` (copy `README.de.md`) and a link to it in the language line at the top of every README.
4. Open a pull request. The tests check every language in `LANGUAGES` automatically.

Tips: keep the texts short, notifications are read on a lock screen. Address the user informally, like the other languages do (Czech *ty*, German *du*). For common words (area, notifications, people) use the words Home Assistant itself uses in your language.

## Updates

Releases are published on GitHub; the Marketplace (or HACS) picks them up and Home Assistant shows them under *Settings → Updates*. Pre-releases (`b`/`rc` versions) are offered only when the *Pre-release* switch is on for the repository. See [CHANGELOG.md](CHANGELOG.md).

## Development

```bash
pip install -r requirements_test.txt ruff    # Python 3.14, the latest Home Assistant
ruff check custom_components tests .github/scripts --select E,F,W,I,B,UP --ignore E501
ruff format --check custom_components tests .github/scripts
pytest
```

The tests also check that every translation has the same keys and placeholders as `strings.json`, that every link and heading anchor in the documentation works and that `docs/en` and `docs/cs` have the same chapters and headings. `tests/test_model_snapshot.py` pins the exact numbers of the model; after an intended change of `physics.py` or `learning.py`, review the diff and run `pytest tests/test_model_snapshot.py --snapshot-update`.

**Pull requests** run the same checks in CI on the oldest supported (2025.9, `requirements_test_oldest.txt`) and the latest Home Assistant, plus a check that a change of the integration has a `CHANGELOG.md` entry (the maintainer can add the `skip-changelog` label) and that a new version is higher than the last release. A change of the model (`physics.py`, `learning.py`, `forecast.py`, `routine.py`) also runs **mutation tests** ([mutmut](https://github.com/boxed/mutmut)): small changes of the code that the tests must notice. Locally: `pip install mutmut && mutmut run && mutmut results`.

**Releasing:** bump `version` in `custom_components/fresh_air_advisor/manifest.json` and move `[Unreleased]` in `CHANGELOG.md` to a new `## [X.Y.Z] - YYYY-MM-DD` section in the same commit. After the checks pass on `master`, CI tags `X.Y.Z` (no `v` prefix), builds `fresh_air_advisor.zip` and publishes the GitHub Release with that changelog section. A lower version than the latest tag fails the build.

## License

MIT
