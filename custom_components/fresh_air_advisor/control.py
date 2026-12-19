"""Device control (#14): run a fan, a dehumidifier and the room's motorized windows.

Opt-in per room. A fan or switch runs for the recommended airing time, motorized windows open for
it and close again, a dehumidifier runs while the room is humid and airing would not help. Runs
are stored, so a device started before a restart is still switched off or closed afterwards.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import SpeedConverter

from .const import (
    CONF_DEHUMIDIFIER,
    CONF_DEVICES_AWAY,
    CONF_DEVICES_QUIET,
    CONF_FAN,
    CONF_MAX_WIND,
    CONF_OPEN_WINDOWS,
    CONF_RH_HIGH,
    CONF_RH_TARGET,
    CONF_WEATHER,
    DEFERRED_QUIET_HOURS,
    DEVICE_DEHUMIDIFIER,
    DEVICE_FAN,
    DEVICE_WINDOWS,
    EVENT_DEVICE,
)
from .rooms import covers

if TYPE_CHECKING:
    from .coordinator import RoomResult, VentilationCoordinator

_LOGGER = logging.getLogger(__name__)

# a device that still looks off (or windows still closed) this soon after our command is still
# starting - not switched off by hand
START_GRACE = timedelta(minutes=2)
# windows closed by the integration are still moving for a while: no open-window notifications then
CLOSING_GRACE = timedelta(minutes=5)

# why a device was switched
REASON_NEEDED = "needed"  # the room needs airing (fan, windows)
REASON_HUMID = "humid"  # humid and airing would not help (dehumidifier)
REASON_DONE = "done"  # the recommended time is over
REASON_DRY = "dry"  # back at the target humidity (dehumidifier)
REASON_RAIN = "rain"
REASON_WIND = "wind"
REASON_AWAY = "away"  # nobody of the room's people is home
REASON_QUIET = "quiet_hours"
REASON_AIRING = "airing"  # a window was opened (or the fan started) while the dehumidifier ran
REASON_AIRING_HELPS = "airing_helps"  # outside became drier: airing helps again (dehumidifier)
REASON_DISABLED = "disabled"  # automatic control switched off
REASON_MANUAL = "manual"  # switched or closed by hand - not a command of ours


@dataclass
class Run:
    """A device switched on (or windows opened) by the integration."""

    entities: list[str]
    started: datetime
    until: datetime | None  # None: the dehumidifier runs until the room is dry

    def as_dict(self) -> dict[str, Any]:
        return {
            "entities": self.entities,
            "started": self.started.isoformat(),
            "until": self.until.isoformat() if self.until else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Run | None:
        try:
            started = dt_util.parse_datetime(data["started"])
            until = dt_util.parse_datetime(data["until"]) if data.get("until") else None
            entities = [str(e) for e in data["entities"]]
        except (KeyError, TypeError, ValueError):
            return None
        if started is None or not entities:
            return None
        return cls(entities, started, until)


def _domain(entity_id: str) -> str:
    return entity_id.split(".", 1)[0]


class DeviceControl:
    """Switches the devices of the rooms; owned by the coordinator."""

    def __init__(self, coordinator: VentilationCoordinator) -> None:
        self.coordinator = coordinator
        self.hass = coordinator.hass
        self.enabled = True
        # room (subentry id) -> device kind -> run
        self.runs: dict[str, dict[str, Run]] = {}
        # switched off or closed by hand: not started again until the need is over
        self._declined: dict[str, set[str]] = {}
        # when the integration last closed the windows of a room
        self._closed_at: dict[str, datetime] = {}

    # ----------------------------------------------------------------- state --
    def load(self, stored: dict[str, Any]) -> None:
        self.enabled = stored.get("control_enabled", True)
        for sid, kinds in (stored.get("runs") or {}).items():
            for kind, data in kinds.items():
                if (run := Run.from_dict(data)) is not None:
                    self.runs.setdefault(sid, {})[kind] = run

    def as_dict(self) -> dict[str, Any]:
        return {
            "control_enabled": self.enabled,
            "runs": {
                sid: {kind: run.as_dict() for kind, run in kinds.items()}
                for sid, kinds in self.runs.items()
                if kinds
            },
        }

    @staticmethod
    def configured(room: dict[str, Any]) -> bool:
        return bool(room.get(CONF_FAN) or room.get(CONF_DEHUMIDIFIER) or covers(room))

    def run(self, sid: str, kind: str) -> Run | None:
        return self.runs.get(sid, {}).get(kind)

    def active(self, sid: str) -> dict[str, Run]:
        return self.runs.get(sid, {})

    # ------------------------------------------------------------- readers --
    def _state(self, entity_id: str) -> str | None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        return state.state

    def _wind(self) -> float | None:
        """Wind speed (the gusts when known) of the weather entity in km/h."""
        weather_id = self.coordinator.opts.get(CONF_WEATHER)
        state = self.hass.states.get(weather_id) if weather_id else None
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        speeds = [
            float(v)
            for key in ("wind_speed", "wind_gust_speed")
            if isinstance(v := state.attributes.get(key), int | float)
        ]
        if not speeds:
            return None
        unit = state.attributes.get("wind_speed_unit") or "km/h"
        try:
            return SpeedConverter.convert(max(speeds), unit, "km/h")
        except HomeAssistantError:
            return max(speeds)

    def windy(self) -> bool:
        limit = float(self.coordinator.opts[CONF_MAX_WIND])
        wind = self._wind()
        return limit > 0 and wind is not None and wind > limit

    # ---------------------------------------------------------------- update --
    def handles_windows(self, sid: str, now: datetime) -> bool:
        """The windows of the room are opened by the integration, or it has just closed them."""
        closed = self._closed_at.get(sid)
        return DEVICE_WINDOWS in self.active(sid) or (closed is not None and now - closed < CLOSING_GRACE)

    async def async_update(self, results: dict[str, RoomResult], now: datetime) -> None:
        """Start and stop the devices of every room."""
        rooms = self.coordinator.rooms
        for sid in list(self.runs):
            if sid not in rooms:
                self.runs.pop(sid)
        for sid, room in rooms.items():
            res = results.get(sid)
            if res is None or not self.configured(room):
                continue
            await self._windows(sid, room, res, now)
            await self._fan(sid, room, res, now)
            await self._dehumidifier(sid, room, res, now)
            kinds = self.active(sid)
            res.device = next(
                (k for k in (DEVICE_WINDOWS, DEVICE_FAN, DEVICE_DEHUMIDIFIER) if k in kinds), None
            )
            res.device_until = kinds[res.device].until if res.device else None

    def _wanted(self, sid: str, res: RoomResult, now: datetime, *, quiet_ok: bool) -> bool:
        """The room needs airing and its people let a device do it."""
        if not res.advice:
            return False
        rt = self.coordinator.runtime.get(sid)
        if rt and rt.snooze_until and rt.snooze_until > now:
            return False
        if res.recommended:
            return not self.coordinator._room_quiet(sid, now) or quiet_ok
        # postponed only by the quiet hours: a device allowed in them runs anyway
        return quiet_ok and res.deferred_reason == DEFERRED_QUIET_HOURS

    def _switched_off(self, run: Run, now: datetime) -> bool:
        return now - run.started >= START_GRACE and self._state(run.entities[0]) == STATE_OFF

    def _available(self, entities: list[str]) -> bool:
        return all(self._state(e) is not None for e in entities)

    def _declined_now(self, sid: str, kind: str, wanted: bool) -> bool:
        """A device switched off by hand stays off until the need is over."""
        declined = self._declined.setdefault(sid, set())
        if not wanted:
            declined.discard(kind)
        return kind in declined

    # ------------------------------------------------------------- windows --
    async def _windows(self, sid: str, room: dict[str, Any], res: RoomResult, now: datetime) -> None:
        entities = covers(room) if room.get(CONF_OPEN_WINDOWS) else []
        run = self.run(sid, DEVICE_WINDOWS)
        if run is not None:
            reason = self._windows_stop_reason(sid, run, res, now)
            if reason == REASON_MANUAL:
                self._end(sid, DEVICE_WINDOWS, run, now, reason)
                self._declined.setdefault(sid, set()).add(DEVICE_WINDOWS)
            elif reason is not None:
                await self._close(sid, run, now)
                self._end(sid, DEVICE_WINDOWS, run, now, reason)
            else:
                res.recommended = False
            return
        # nobody to watch the windows: only with people set (without them the home always counts as occupied)
        wanted = (
            self._wanted(sid, res, now, quiet_ok=False)
            and res.occupied
            and bool(self.coordinator.room_persons(room))
        )
        if self._declined_now(sid, DEVICE_WINDOWS, wanted) or not wanted or not entities or not self.enabled:
            return
        if self.coordinator.raining or self.windy() or not self._available(entities):
            return
        await self._start(sid, DEVICE_WINDOWS, entities, res, now, res.advice.duration)  # type: ignore[union-attr]

    async def _close(self, sid: str, run: Run, now: datetime) -> None:
        await self._switch(run.entities, False, DEVICE_WINDOWS)
        self._closed_at[sid] = now

    def _windows_stop_reason(self, sid: str, run: Run, res: RoomResult, now: datetime) -> str | None:
        if now - run.started >= START_GRACE and all(self._state(e) == "closed" for e in run.entities):
            return REASON_MANUAL
        if not self.enabled:
            return REASON_DISABLED
        if self.coordinator.raining:
            return REASON_RAIN
        if self.windy():
            return REASON_WIND
        if not res.occupied:
            return REASON_AWAY
        if self.coordinator._room_quiet(sid, now):
            return REASON_QUIET
        if run.until is not None and now >= run.until:
            return REASON_DONE
        return None

    # ------------------------------------------------------------------ fan --
    async def _fan(self, sid: str, room: dict[str, Any], res: RoomResult, now: datetime) -> None:
        fan = room.get(CONF_FAN)
        run = self.run(sid, DEVICE_FAN)
        if run is not None:
            if self._switched_off(run, now):
                self._end(sid, DEVICE_FAN, run, now, REASON_MANUAL)
                self._declined.setdefault(sid, set()).add(DEVICE_FAN)
            elif not self.enabled or (run.until is not None and now >= run.until):
                await self._switch(run.entities, False, DEVICE_FAN)
                self._end(sid, DEVICE_FAN, run, now, REASON_DONE if self.enabled else REASON_DISABLED)
            else:
                res.recommended = False
            return
        wanted = self._wanted(sid, res, now, quiet_ok=bool(room.get(CONF_DEVICES_QUIET))) and (
            res.occupied or bool(room.get(CONF_DEVICES_AWAY))
        )
        if self._declined_now(sid, DEVICE_FAN, wanted) or not wanted or not fan or not self.enabled:
            return
        if self._state(fan) != STATE_OFF:
            return  # unavailable, or already running (by hand or another automation)
        await self._start(sid, DEVICE_FAN, [fan], res, now, res.advice.duration)  # type: ignore[union-attr]

    # --------------------------------------------------------- dehumidifier --
    async def _dehumidifier(self, sid: str, room: dict[str, Any], res: RoomResult, now: datetime) -> None:
        device = room.get(CONF_DEHUMIDIFIER)
        o = self.coordinator.opts
        allowed = (not self.coordinator._room_quiet(sid, now) or bool(room.get(CONF_DEVICES_QUIET))) and (
            res.occupied or bool(room.get(CONF_DEVICES_AWAY))
        )
        run = self.run(sid, DEVICE_DEHUMIDIFIER)
        if run is not None:
            reason = None
            if self._switched_off(run, now):
                self._end(sid, DEVICE_DEHUMIDIFIER, run, now, REASON_MANUAL)
                self._declined.setdefault(sid, set()).add(DEVICE_DEHUMIDIFIER)
                return
            if not self.enabled:
                reason = REASON_DISABLED
            elif res.window_open:
                reason = REASON_AIRING
            elif not allowed:
                reason = REASON_QUIET if self.coordinator._room_quiet(sid, now) else REASON_AWAY
            elif res.rh_in is not None and res.rh_in <= float(o[CONF_RH_TARGET]):
                reason = REASON_DRY
            elif res.advice is not None and res.advice.effective_for_humidity:
                reason = REASON_AIRING_HELPS
            if reason is not None:
                await self._switch(run.entities, False, DEVICE_DEHUMIDIFIER)
                self._end(sid, DEVICE_DEHUMIDIFIER, run, now, reason)
            return
        wanted = (
            res.advice is not None
            and not res.advice.effective_for_humidity
            and res.rh_in is not None
            and res.rh_in >= float(o[CONF_RH_HIGH])
            and not res.window_open
            and allowed
        )
        if (
            self._declined_now(sid, DEVICE_DEHUMIDIFIER, wanted)
            or not wanted
            or not device
            or not self.enabled
        ):
            return
        if self._state(device) != STATE_OFF:
            return
        await self._start(sid, DEVICE_DEHUMIDIFIER, [device], res, now, None)

    # -------------------------------------------------------------- actions --
    async def _start(
        self, sid: str, kind: str, entities: list[str], res: RoomResult, now: datetime, minutes: float | None
    ) -> None:
        if not await self._switch(entities, True, kind):
            self._declined.setdefault(sid, set()).add(kind)  # failed: remind as usual instead
            return
        until = now + timedelta(minutes=minutes) if minutes is not None else None
        self.runs.setdefault(sid, {})[kind] = Run(entities, now, until)
        if kind != DEVICE_DEHUMIDIFIER:
            res.recommended = False  # the device airs it: no reminder
        self._fire(
            sid, kind, entities, "on", REASON_HUMID if kind == DEVICE_DEHUMIDIFIER else REASON_NEEDED, minutes
        )

    def _end(self, sid: str, kind: str, run: Run, now: datetime, reason: str) -> None:
        self.runs.get(sid, {}).pop(kind, None)
        minutes = round((now - run.started).total_seconds() / 60.0, 1)
        self._fire(sid, kind, run.entities, "off", reason, minutes)

    async def _switch(self, entities: list[str], on: bool, kind: str) -> bool:
        try:
            for entity_id in entities:
                domain = _domain(entity_id)
                if domain == "cover":
                    service = "open_cover" if on else "close_cover"
                else:
                    service = "turn_on" if on else "turn_off"
                await self.hass.services.async_call(domain, service, {"entity_id": entity_id}, blocking=True)
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.warning("Could not switch %s %s: %s", kind, entities, err)
            return False
        return True

    def _fire(
        self, sid: str, kind: str, entities: list[str], action: str, reason: str, minutes: float | None
    ) -> None:
        self.hass.bus.async_fire(
            EVENT_DEVICE,
            {
                "entry_id": self.coordinator.config_entry.entry_id,
                "room": self.coordinator.room_label(sid),
                "device": kind,
                "entity_ids": entities,
                "action": action,
                "reason": reason,
                "minutes": round(minutes, 1) if minutes is not None else None,
            },
        )

    async def async_set_enabled(self, enabled: bool, now: datetime) -> None:
        """Switch automatic control on or off; off stops every device it started."""
        self.enabled = enabled
        if enabled:
            return
        for sid, kinds in list(self.runs.items()):
            for kind, run in list(kinds.items()):
                if kind == DEVICE_WINDOWS:
                    await self._close(sid, run, now)
                elif self._state(run.entities[0]) == STATE_ON:
                    await self._switch(run.entities, False, kind)
                self._end(sid, kind, run, now, REASON_DISABLED)
