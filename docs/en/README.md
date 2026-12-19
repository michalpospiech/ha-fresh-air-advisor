# Fresh Air Advisor – documentation

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/README.md)

Fresh Air Advisor is a Home Assistant integration that tells you **when** to air out **which room** and **for how long**. It works with the temperature and humidity sensors you already have. CO₂ sensors and window contacts make it more accurate, but they are optional.

This documentation describes in detail how the integration works and how to set it up. The [project README](../../README.md) gives a short overview.

## Contents

| Chapter | What you find there |
|---|---|
| [Getting started](getting-started.md) | Installation, first setup, adding rooms, what to expect in the first days |
| [Configuration](configuration.md) | Every setting with its default value, range and meaning |
| [How it decides](how-it-works.md) | The physical model: absolute humidity, mould risk, stale air, the need score, the airing time, quiet hours, device control (fan, motorized windows, dehumidifier), rooms without windows, the next-airing forecast |
| [Learning](learning.md) | What the integration learns from your window sensors, when an airing is used, the learning status |
| [Notifications](notifications.md) | Kinds of notifications, who gets them and when, buttons, AI texts |
| [Entities, services and events](entities.md) | Every entity and attribute, services, events, diagnostics |
| [Troubleshooting](troubleshooting.md) | Typical questions: no notification, nothing learned, odd forecast |
| [Sources and assumptions](sources.md) | Where the formulas and defaults come from: standards, guidelines, rules of thumb and the integration's own choices |

## In one paragraph

Every minute the integration reads the indoor and outdoor temperature and humidity of every room. It converts them to **absolute humidity** (grams of water per m³), because only that tells whether airing can dry a room: cold air outside often has a high relative humidity, but holds far less water than warm air inside. From that it computes four partial scores (humidity, mould risk, stale air or CO₂, free cooling); the highest one is the room's **airing need** (0–100 %). When the need reaches the threshold (70 % by default), it recommends airing and computes how long the windows should be **wide open**. While the heating is on it keeps the airing short enough that the room cools by at most 2 °C. With window sensors it **learns** how fast each room exchanges air and cools down, and uses that for the airing time.
