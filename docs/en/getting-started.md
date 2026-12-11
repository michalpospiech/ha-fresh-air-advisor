# Getting started

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/getting-started.md) · [Contents](README.md)

## Requirements

- Home Assistant 2025.9 or newer.
- For every room you want advice for: a **temperature** and a **relative humidity** sensor.
- Outdoor conditions: an outdoor **temperature and humidity sensor**, a **weather entity**, or both. A local sensor is more accurate. The weather entity is used whenever a sensor is missing or unavailable.

Optional, but they make the advice better:

- **Window and door contacts** or **motorized windows** (`cover`), outer windows and doors only. Needed for learning, for the *aired enough*, *close the window* and *it's raining* notifications and for exact airing statistics.
- **CO₂ sensors.** Replace the estimate of stale air based on time.
- **`person` entities** of the people who live there. Notifications go only to people at home and stale air accumulates only while someone is home.
- A **heating-season indicator** (an `input_boolean`, a switch, a binary sensor or a `climate` entity).

## Installation

**Home Assistant 2026.11 and newer (Marketplace):** *Settings → Marketplace → Add via link* → `https://github.com/michalpospiech/ha-fresh-air-advisor`, install **Fresh Air Advisor** and go through the setup.

Or with one click (with [My Home Assistant](https://my.home-assistant.io/) set up):

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=michalpospiech&repository=ha-fresh-air-advisor&category=integration)

**Older versions with HACS:** HACS → ⋮ → *Custom repositories* → the address above, category *Integration*. Install it, restart Home Assistant, then *Settings → Devices & services → Add integration → Fresh Air Advisor*.

## First setup

The first form asks for things that apply to the whole home:

1. **Name** of the instance (e.g. *Ventilation*).
2. **Outdoor temperature and humidity sensors** and/or a **weather entity**. At least one source is required.
3. **People.** Notifications go to the phones of those who are at home. Leave empty to treat the home as always occupied.
4. **Heating indicator**, or a **threshold of the outdoor temperature** below which it is the heating season (14 °C by default).

Every other setting has a sensible default and can be changed later in the options (see [Configuration](configuration.md)).

## Adding rooms

Rooms are added on the integration card with **Add room**. Each room becomes its own device with its own entities. For each room you set:

- the temperature and humidity sensor (required),
- the CO₂ sensor, window and door contacts or motorized windows, thermostats, area (optional),
- **People for this room**, when the room belongs to only some of the household, for example one floor of a two-family house,
- **Aired through rooms**, when the room has no windows of its own, for example an inner hallway (see [How it decides](how-it-works.md#rooms-without-windows)).

A room can be edited at any time with **Reconfigure** on its entry.

## What to expect in the first days

- Recommendations work from the first minute. They use default values for how fast a room airs out (6 min) and cools down (60 min).
- With window sensors the integration learns these values from every airing. After about five usable airings they are settled. The **Learning status** sensor of every room shows the progress and why an airing was not used (see [Learning](learning.md)).
- The rise of humidity while the room is closed is learned within hours. Until then, the **Next airing** forecast is based only on the time since the last airing.
- During quiet hours (22:00–07:00 by default) a room is marked for airing only when it is urgent, and no reminders are sent.
