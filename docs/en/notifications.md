# Notifications

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/notifications.md) · [Contents](README.md)

There are five kinds of notifications. Each can be turned off in *Notifications to send*; the entities and events update either way.

| Kind | When | Example |
|---|---|---|
| **Time to air out** | A room is recommended for airing | *Kitchen: 8 min (high humidity)*<br>*Bedroom: 5 min (not aired for a long time)*<br>*While you're at it: Bathroom 4 min*<br>*Windows wide open, outside −2 °C. Expected temperature drop about 1.4 °C.* |
| **Air out before you leave** | Shortly before the usual departure, rooms that would need airing before everyone is back (see [Before you leave](how-it-works.md#before-you-leave)) | *Bedroom: 6 min (before you leave)* |
| **Aired enough** | An open window reaches the recommended time | *Bedroom: the window has been open for 8 min, that's enough. You can close it.* |
| **Window open too long** | A window stays open far longer than recommended while it is cold outside | *Bedroom: window open for 14 min (recommended 8 min). Outside −2 °C.* |
| **It's raining** | It starts to rain while a window is open | *Bedroom: window open for 25 min.* |

## Time to air out

A room is included when all of these hold:

- it is recommended (see [How it decides](how-it-works.md#3-airing-need-and-recommendation)),
- at least one of the room's people is home,
- it is not snoozed,
- the last reminder for the room is older than *Minimum time between reminders* (120 min),
- it is not the room's quiet hours (its own, or the home's),
- no device of the room airs it instead (a fan or motorized windows, see [Device control](how-it-works.md#device-control)).

Rooms without windows are never named on their own. Their need goes to a neighbour, whose line ends with *+ keep the door open: Hallway*.

### One message instead of many

- **Gathering.** When the first room becomes due, the integration waits *Gather reminders for* (3 min) before sending. Rooms that become due in the meantime come in the same message. A room aired in the meantime drops out. 0 sends right away.
- **While you're at it.** Rooms whose need is less than 15 points below the threshold (55–69 % with the default threshold of 70 %), that are occupied, closed, not snoozed and not reminded within *Minimum time between reminders*, are added on one line *While you're at it: Bathroom 4 min*. They do not get their own message a little later.
- **The whole list.** Each recipient gets **only the rooms that concern them**: the phone of a person gets the rooms where that person is one of the room's people; extra notify services get every room. A new message to a recipient also lists the rooms reminded earlier that still need airing, so it always shows the whole current list.
- **Replaced, not piled up.** Companion app notifications carry a tag, so a new reminder replaces the previous one on the phone. *Aired enough*, *Window open too long* and *It's raining* share a second tag.
- **Most needed first.** Rooms are listed by their need, the highest first, so the most important room stays visible when a phone cuts the message short. Tapping or long-pressing the notification shows the whole text.
- **Optional hourly limit.** *Maximum messages per hour per recipient* caps all messages to one recipient within any 60 minutes (0 = no limit). *Window open too long* and *It's raining* are never held back. A room whose reminder was held back stays due and goes out with the next message.

### Copy in Home Assistant

With *Copy the advice into Home Assistant notifications* on (default), the full advice also appears under the bell in Home Assistant. There is always at most one; the next reminder replaces it, and it disappears as soon as no room is recommended any more.

### Tap to open

*Open on tap* is a path of Home Assistant, e.g. `/dashboard-ventilation`. Tapping a phone notification of any kind opens it (`url` on iOS, `clickAction` on Android). Empty = what the app does by default.

## Aired enough

Sent once per opening, when the window has been open for the recommended time. Rooms that reach it in the same update come in one message, one line per room. It goes to the phones of the room's people who are at home, and to the extra notify services. When there is no recipient at all, it is skipped (no persistent notification); the *Window open too long* notification covers that case.

## Window open too long

Only when it is at least 5 °C warmer inside than outside (an open window in summer is not a problem). Sent once per opening, when the window has been open for the recommended time plus a grace period:

- with *Aired enough* on: half of the recommended time, at least 5 minutes,
- with *Aired enough* off: 2 minutes.

Rooms that reach it in the same update come in one message. It goes to the room's people at home and to the extra notify services. **When none of the room's people is at home, it goes to all of them**: an open window in winter must not be forgotten. Without any recipient it becomes a persistent notification.

## It's raining

Sent when **it starts to rain** while windows are open, with one line for every room whose window is open. Whether it rains comes from the weather entity and the rain sensor (see [Rain now](how-it-works.md#rain-now)); without either of them this notification never comes.

- Only windows that are open when the rain starts. A window opened in the rain was opened on purpose.
- At most once an hour. A weather entity that switches between *rainy* and *cloudy* does not send it again and again.
- Not after a restart of Home Assistant while it rains.
- Recipients as for *Window open too long*: the room's people at home and the extra notify services; **when none of the room's people is at home, all of them**. Without any recipient it becomes a persistent notification.

Rooms without window sensors cannot be included. With motorized windows (`cover`), an automation can close them on the event `fresh_air_advisor_rain` (see [Events](entities.md#events)).

The open-window notifications are also sent during the quiet hours.

## Recipients

- **Phones of people at home.** For every person the integration looks at the `device_trackers` of the `person` entity. For every tracker of the Companion app (`mobile_app`) it finds the device and its notify service `notify.mobile_app_<device>`.
- **Only chosen people.** With *Send only to these people* set, only those people's phones get notifications. The others still count for presence. When only the others are at home (e.g. the children), *Time to air out* goes to the extra notify services or becomes a notification in Home Assistant; *Window open too long* and *It's raining* go to the chosen people even when they are away.
- **Extra notify services**, e.g. `notify.family` or Telegram. They get every room.
- **No recipient at all** (nobody at home has a phone with the Companion app, no extra services): a notification in Home Assistant (the bell).

## Buttons

With *Actionable notifications* on, Companion app notifications of the *Time to air out* kind have two buttons. They act only on the rooms that this recipient was told about:

- **Done**: the rooms are marked as aired (see [What counts as airing](how-it-works.md#what-counts-as-airing)).
- **Snooze 1 h**: the rooms get no reminder for an hour.

## Language

The language of the notifications is the Home Assistant language, or the one chosen in *Notification language*: Czech, Slovak, Polish, German, Hungarian, Italian or English. Other languages fall back to English.

Temperatures in the texts follow the unit system of Home Assistant: °C, or °F with US customary units (a drop of 2 °C is written as 3.6 °F). The AI gets them in the same unit.

## AI texts

With an AI Task entity set, the text of the *Time to air out* notification is rewritten by the AI model: at most two sentences and 220 characters, in the notification language, using only the numbers of the built-in model. *Extra instructions for the AI* are added to the prompt. When the AI fails or returns nothing, the built-in text is sent.

## Notifications switch

The *Notifications* switch on the integration device turns all notifications off and on, e.g. during a holiday. Entities, events and learning keep working.

## Own automations

Every kind fires an event (see [Entities, services and events](entities.md#events)), also when the kind is turned off. With the events you can, for example, announce the advice on a speaker or flash a light. See the [`examples/`](../../examples) folder.
