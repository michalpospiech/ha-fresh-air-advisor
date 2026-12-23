"""Per-room runtime state and online learning (no Home Assistant imports)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .const import (
    AUTO_DETECT_AH_DROP,
    AUTO_DETECT_AH_ONLY_DROP,
    AUTO_DETECT_TEMP_DROP,
    AUTO_DETECT_WINDOW_MINUTES,
    DEFAULT_TAU_HUMIDITY,
    DEFAULT_TAU_TEMPERATURE,
    LEARN_MAX_MINUTES,
    LEARN_MIN_AH_DIFF,
    LEARN_MIN_MINUTES,
    LEARN_MIN_T_DIFF,
    LEARN_OK,
    LEARN_RESTARTED,
    LEARN_SMALL_DIFFERENCE,
    LEARN_TAIL_MINUTES,
    LEARN_TOO_LONG,
    LEARN_TOO_SHORT,
    LEARN_UNCLEAR,
    MIN_OPEN_MINUTES_TO_COUNT,
    TAU_HUMIDITY_RANGE,
    TAU_TEMPERATURE_RANGE,
)
from .physics import fit_time_constant

MAX_EVENTS = 20


def _clamp(value: float, bounds: tuple[float, float]) -> float:
    return max(bounds[0], min(bounds[1], value))


def _dt(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


@dataclass
class OpenSession:
    """A window-open episode that is being observed."""

    start: datetime
    t_in0: float
    ah_in0: float
    t_out: float
    ah_out: float
    t_min: float
    ah_min: float
    closed: datetime | None = None
    # False when the window was already open before we started watching (e.g. after
    # a restart): the starting values are unknown, so the session must not teach us.
    learnable: bool = True

    def observe(self, t_in: float, ah_in: float) -> None:
        self.t_min = min(self.t_min, t_in)
        self.ah_min = min(self.ah_min, ah_in)

    @property
    def open_minutes(self) -> float:
        end = self.closed
        if end is None:
            return 0.0
        return (end - self.start).total_seconds() / 60.0


@dataclass
class Learned:
    """What the advisor has learned about one room."""

    tau_humidity: float = DEFAULT_TAU_HUMIDITY
    tau_temperature: float = DEFAULT_TAU_TEMPERATURE
    samples_humidity: int = 0
    samples_temperature: int = 0
    # g/m³ per hour the room gains while closed and occupied (EMA)
    moisture_rate: float | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    # how the last airing with a window sensor was used: {"at", "minutes", "humidity", "temperature"}
    # where humidity/temperature is one of LEARN_RESULTS
    last_airing: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "tau_humidity": self.tau_humidity,
            "tau_temperature": self.tau_temperature,
            "samples_humidity": self.samples_humidity,
            "samples_temperature": self.samples_temperature,
            "moisture_rate": self.moisture_rate,
            "events": self.events[-MAX_EVENTS:],
            "last_airing": self.last_airing,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Learned:
        if not data:
            return cls()
        return cls(
            tau_humidity=data.get("tau_humidity", DEFAULT_TAU_HUMIDITY),
            tau_temperature=data.get("tau_temperature", DEFAULT_TAU_TEMPERATURE),
            samples_humidity=data.get("samples_humidity", 0),
            samples_temperature=data.get("samples_temperature", 0),
            moisture_rate=data.get("moisture_rate"),
            events=list(data.get("events", [])),
            last_airing=data.get("last_airing"),
        )


def _ema(old: float, new: float, samples: int) -> float:
    """Average that trusts early observations more and settles at alpha 0.2."""
    alpha = max(0.2, 1.0 / (samples + 1))
    return old * (1 - alpha) + new * alpha


@dataclass
class RoomRuntime:
    """Mutable state of one room, persisted between restarts."""

    last_vented: datetime | None = None
    occupied_minutes: float = 0.0
    snooze_until: datetime | None = None
    last_notified: datetime | None = None
    close_reminded_for: datetime | None = None
    enough_notified_for: datetime | None = None
    # daily statistics (reset at local midnight)
    day: str | None = None
    airing_minutes_today: float = 0.0
    airings_today: int = 0
    last_airing_minutes: float | None = None
    learned: Learned = field(default_factory=Learned)

    # not persisted
    session: OpenSession | None = None
    history: deque[tuple[datetime, float, float]] = field(default_factory=lambda: deque(maxlen=120))
    _rate_anchor: tuple[datetime, float] | None = None
    _auto_detect_cooldown: datetime | None = None
    # last airing counted through neighbouring rooms (rooms without own windows)
    _shared: tuple[datetime, datetime] | None = None

    # ---- persistence ---------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        return {
            "last_vented": self.last_vented.isoformat() if self.last_vented else None,
            "occupied_minutes": self.occupied_minutes,
            "snooze_until": self.snooze_until.isoformat() if self.snooze_until else None,
            "last_notified": self.last_notified.isoformat() if self.last_notified else None,
            "learned": self.learned.as_dict(),
            "day": self.day,
            "airing_minutes_today": self.airing_minutes_today,
            "airings_today": self.airings_today,
            "last_airing_minutes": self.last_airing_minutes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> RoomRuntime:
        if not data:
            return cls()
        return cls(
            last_vented=_dt(data.get("last_vented")),
            occupied_minutes=float(data.get("occupied_minutes", 0.0)),
            snooze_until=_dt(data.get("snooze_until")),
            last_notified=_dt(data.get("last_notified")),
            learned=Learned.from_dict(data.get("learned")),
            day=data.get("day"),
            airing_minutes_today=float(data.get("airing_minutes_today", 0.0)),
            airings_today=int(data.get("airings_today", 0)),
            last_airing_minutes=data.get("last_airing_minutes"),
        )

    # ---- bookkeeping ---------------------------------------------------------
    def mark_vented(self, when: datetime, fraction: float = 1.0) -> None:
        """Register an airing. fraction < 1 = partial airing (too short)."""
        fraction = max(0.0, min(1.0, fraction))
        self.occupied_minutes *= 1.0 - fraction
        if fraction >= 0.5:
            self.last_vented = when
        self._rate_anchor = None

    def roll_day(self, today: str) -> None:
        """Reset the daily statistics when the local date changes."""
        if self.day != today:
            self.day = today
            self.airing_minutes_today = 0.0
            self.airings_today = 0

    def count_shared_airing(self, start: datetime, end: datetime) -> None:
        """An airing through a neighbouring room (this room has no windows of its own).

        Airings of several neighbours that overlap in time (all windows open at once) are one
        airing: only the minutes not counted yet are added, and the count stays the same."""
        shared = self._shared
        if shared is not None and start <= shared[1]:
            if end > shared[1]:
                self.airing_minutes_today += (end - shared[1]).total_seconds() / 60.0
                self._shared = (shared[0], end)
                self.last_airing_minutes = round((end - shared[0]).total_seconds() / 60.0, 1)
            return
        self._shared = (start, end)
        self.count_airing((end - start).total_seconds() / 60.0, add_minutes=True)

    def count_airing(self, minutes: float, *, add_minutes: bool) -> None:
        """Record one airing in the daily statistics."""
        self.airings_today += 1
        self.last_airing_minutes = round(minutes, 1)
        if add_minutes:
            self.airing_minutes_today += minutes

    def tick(
        self,
        now: datetime,
        minutes: float,
        occupied: bool,
        window_open: bool,
        t_in: float | None,
        ah_in: float | None,
    ) -> None:
        """Advance counters by `minutes` and keep a short history."""
        if occupied and not window_open:
            self.occupied_minutes += minutes
        if window_open:
            self.airing_minutes_today += minutes
        if t_in is not None and ah_in is not None:
            self.history.append((now, t_in, ah_in))
            self._update_moisture_rate(now, ah_in, occupied and not window_open)

    def _update_moisture_rate(self, now: datetime, ah_in: float, eligible: bool) -> None:
        if not eligible:
            self._rate_anchor = None
            return
        if self._rate_anchor is None:
            self._rate_anchor = (now, ah_in)
            return
        start, ah0 = self._rate_anchor
        hours = (now - start).total_seconds() / 3600.0
        if hours < 0.5:
            return
        rate = (ah_in - ah0) / hours
        # ignore drops (heating dries the air, someone opened a door) and spikes
        if 0.0 <= rate <= 3.0:
            old = self.learned.moisture_rate
            self.learned.moisture_rate = rate if old is None else old * 0.8 + rate * 0.2
        self._rate_anchor = (now, ah_in)

    # ---- window sessions & learning -------------------------------------------
    def window_opened(
        self,
        now: datetime,
        t_in: float,
        ah_in: float,
        t_out: float,
        ah_out: float,
        *,
        learnable: bool = True,
    ) -> None:
        self.session = OpenSession(
            learnable=learnable,
            start=now,
            t_in0=t_in,
            ah_in0=ah_in,
            t_out=t_out,
            ah_out=ah_out,
            t_min=t_in,
            ah_min=ah_in,
        )

    def window_closed(
        self, now: datetime, recommended_minutes: float, min_open: float = MIN_OPEN_MINUTES_TO_COUNT
    ) -> float:
        """Close the session; returns the airing fraction that was applied."""
        if self.session is None or self.session.closed is not None:
            return 0.0
        self.session.closed = now
        minutes = self.session.open_minutes
        if minutes < min_open:
            return 0.0
        self.count_airing(minutes, add_minutes=False)
        fraction = min(1.0, minutes / max(recommended_minutes, 1.0) * 1.25)
        self.mark_vented(now, fraction)
        return fraction

    def observe_session(self, now: datetime, t_in: float | None, ah_in: float | None) -> dict | None:
        """Feed readings into an open/closing session. Returns a learning event when done."""
        s = self.session
        if s is None:
            return None
        if t_in is not None and ah_in is not None:
            s.observe(t_in, ah_in)
        if s.closed is None:
            return None
        if (now - s.closed) < timedelta(minutes=LEARN_TAIL_MINUTES):
            return None
        self.session = None
        return self._learn(s)

    def _learn(self, s: OpenSession) -> dict | None:
        """Fit the time constants from a finished airing; records why it was (not) used."""
        minutes = s.open_minutes
        learned = self.learned
        outcome: dict[str, Any] = {
            "at": s.closed.isoformat() if s.closed else None,
            "minutes": round(minutes, 1),
        }
        reason = None
        if not s.learnable:
            reason = LEARN_RESTARTED
        elif minutes < LEARN_MIN_MINUTES:
            reason = LEARN_TOO_SHORT
        elif minutes > LEARN_MAX_MINUTES:
            reason = LEARN_TOO_LONG
        if reason is not None:
            learned.last_airing = outcome | {"humidity": reason, "temperature": reason}
            return None

        event: dict[str, Any] = {
            "at": outcome["at"],
            "minutes": outcome["minutes"],
            "t_out": round(s.t_out, 1),
            "temp_drop": round(s.t_in0 - s.t_min, 2),
            "ah_drop": round(s.ah_in0 - s.ah_min, 2),
        }
        outcome["humidity"] = LEARN_SMALL_DIFFERENCE
        if abs(s.ah_in0 - s.ah_out) >= LEARN_MIN_AH_DIFF:
            tau = fit_time_constant(s.ah_in0, s.ah_min, s.ah_out, minutes)
            outcome["humidity"] = LEARN_UNCLEAR
            if tau is not None:
                tau = _clamp(tau, TAU_HUMIDITY_RANGE)
                learned.tau_humidity = _ema(learned.tau_humidity, tau, learned.samples_humidity)
                learned.samples_humidity += 1
                event["tau_humidity"] = round(tau, 1)
                outcome["humidity"] = LEARN_OK
        outcome["temperature"] = LEARN_SMALL_DIFFERENCE
        if s.t_in0 - s.t_out >= LEARN_MIN_T_DIFF:
            tau = fit_time_constant(s.t_in0, s.t_min, s.t_out, minutes)
            outcome["temperature"] = LEARN_UNCLEAR
            if tau is not None:
                tau = _clamp(tau, TAU_TEMPERATURE_RANGE)
                learned.tau_temperature = _ema(learned.tau_temperature, tau, learned.samples_temperature)
                learned.samples_temperature += 1
                event["tau_temperature"] = round(tau, 1)
                outcome["temperature"] = LEARN_OK
        learned.last_airing = outcome
        learned.events.append(event)
        del learned.events[:-MAX_EVENTS]
        return event

    def detect_airing(self, now: datetime, t_out: float, estimate_minutes: float = 5.0) -> bool:
        """Heuristic for rooms without window sensors: a fast drop of T and AH, or a large drop of AH."""
        if self._auto_detect_cooldown and now < self._auto_detect_cooldown:
            return False
        if not self.history:
            return False
        _, t_now, ah_now = self.history[-1]
        if t_now - t_out < 3.0:
            return False
        horizon = now - timedelta(minutes=AUTO_DETECT_WINDOW_MINUTES)
        recent = [h for h in self.history if h[0] >= horizon]
        if len(recent) < 2:
            return False
        t_max = max(h[1] for h in recent)
        ah_max = max(h[2] for h in recent)
        t_drop, ah_drop = t_max - t_now, ah_max - ah_now
        if (
            t_drop >= AUTO_DETECT_TEMP_DROP and ah_drop >= AUTO_DETECT_AH_DROP
        ) or ah_drop >= AUTO_DETECT_AH_ONLY_DROP:
            self._auto_detect_cooldown = now + timedelta(minutes=45)
            self.mark_vented(now)
            self.count_airing(estimate_minutes, add_minutes=True)
            return True
        return False
