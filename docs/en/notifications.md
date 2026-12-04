# Notifications

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/notifications.md) · [Contents](README.md)

There are three kinds of notifications. Each can be turned off in *Notifications to send*; the entities and events update either way.

| Kind | When | Example |
|---|---|---|
| **Time to air out** | A room is recommended for airing | *Bedroom: 8 min wide open (high humidity). Outside −2 °C. Expected temperature drop about 1.4 °C.* |
| **Aired enough** | An open window reaches the recommended time | *Bedroom: the window has been open for 8 min, that's enough. You can close it.* |
| **Window open too long** | A window stays open far longer than recommended while it is cold outside | *Bedroom: window open for 14 min (recommended 8 min). Outside −2 °C.* |

## Time to air out

A room is included when all of these hold:

- it is recommended (see [How it decides](how-it-works.md#3-airing-need-and-recommendation)),
- at least one of the room's people is home,
- it is not snoozed,
- the last reminder for the room is older than *Minimum time between reminders* (120 min),
- it is not the quiet hours.

Rooms without windows are never named on their own. Their need goes to a neighbour, whose line ends with *+ keep the door open: Hallway*.

All due rooms are sent together, one line per room. Every recipient gets **only the rooms that concern them**: the phone of a person gets the rooms where that person is one of the room's people; extra notify services get every room.

## Aired enough

Sent once per opening, when the window has been open for the recommended time. It goes to the phones of the room's people who are at home, and to the extra notify services. When there is no recipient at all, it is skipped (no persistent notification); the *Window open too long* notification covers that case.

## Window open too long

Only when it is at least 5 °C warmer inside than outside (an open window in summer is not a problem). Sent once per opening, when the window has been open for the recommended time plus a grace period:

- with *Aired enough* on: half of the recommended time, at least 5 minutes,
- with *Aired enough* off: 2 minutes.

It goes to the room's people at home and to the extra notify services. **When none of the room's people is at home, it goes to all of them**: an open window in winter must not be forgotten. Without any recipient it becomes a persistent notification.

The open-window notifications are also sent during the quiet hours.

## Recipients

- **Phones of people at home.** For every person the integration looks at the `device_trackers` of the `person` entity. For every tracker of the Companion app (`mobile_app`) it finds the device and its notify service `notify.mobile_app_<device>`.
- **Extra notify services**, e.g. `notify.family` or Telegram. They get every room.
- **No recipient at all** (nobody at home has a phone with the Companion app, no extra services): a persistent notification in Home Assistant.

## Buttons

With *Actionable notifications* on, Companion app notifications of the *Time to air out* kind have two buttons. They act only on the rooms that this recipient was told about:

- **Done**: the rooms are marked as aired (see [What counts as airing](how-it-works.md#what-counts-as-airing)).
- **Snooze 1 h**: the rooms get no reminder for an hour.

## Language

The language of the notifications is the Home Assistant language, or the one chosen in *Notification language*: Czech, Slovak, Polish, German, Hungarian, Italian or English. Other languages fall back to English.

## AI texts

With an AI Task entity set, the text of the *Time to air out* notification is rewritten by the AI model: at most two sentences and 220 characters, in the notification language, using only the numbers of the built-in model. *Extra instructions for the AI* are added to the prompt. When the AI fails or returns nothing, the built-in text is sent.

## Notifications switch

The *Notifications* switch on the integration device turns all notifications off and on, e.g. during a holiday. Entities, events and learning keep working.

## Own automations

Every kind fires an event (see [Entities, services and events](entities.md#events)), also when the kind is turned off. With the events you can, for example, announce the advice on a speaker or flash a light. See the [`examples/`](../../examples) folder.
