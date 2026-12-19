"""Sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_AIRED_VIA, CONF_WINDOWS, LEARN_RESULTS, LEARNED_SAMPLES
from .coordinator import AdvisorData, RoomResult, VentilationConfigEntry, VentilationCoordinator
from .entity import AdvisorEntity, RoomEntity

ABS_HUMIDITY_UNIT = "g/m³"


@dataclass(frozen=True, kw_only=True)
class RoomSensorDescription(SensorEntityDescription):
    value_fn: Callable[[RoomResult, VentilationCoordinator, str], Any]
    exists_fn: Callable[[VentilationCoordinator, str], bool] = lambda c, s: True


LEARNING = "learning"
LEARNED = "learned"
NOT_LEARNING = "not_learning"


def _learning_status(r: RoomResult, c: VentilationCoordinator, s: str) -> str | None:
    """Learning of the room's time constants: needs window sensors and a few usable airings.

    Cooling can only be learned when it is cold outside, so outside the heating season
    the humidity exchange alone decides.
    """
    if not c.rooms[s].get(CONF_WINDOWS):
        return NOT_LEARNING
    if s not in c.runtime:
        return None
    learned = c.runtime[s].learned
    season = bool(c.data and c.data.heating_season)
    if learned.samples_humidity >= LEARNED_SAMPLES and (
        learned.samples_temperature >= LEARNED_SAMPLES or not season
    ):
        return LEARNED
    return LEARNING


def _advice(attr: str) -> Callable[[RoomResult, VentilationCoordinator, str], Any]:
    return lambda r, c, s: getattr(r.advice, attr) if r.advice else None


ROOM_SENSORS: tuple[RoomSensorDescription, ...] = (
    RoomSensorDescription(
        key="need",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_advice("need"),
    ),
    RoomSensorDescription(
        key="duration",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        value_fn=_advice("duration"),
    ),
    RoomSensorDescription(
        key="absolute_humidity",
        native_unit_of_measurement=ABS_HUMIDITY_UNIT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_advice("abs_hum_in"),
    ),
    RoomSensorDescription(
        key="dew_point",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_advice("dew_point"),
    ),
    RoomSensorDescription(
        key="mould_risk",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_advice("surface_rh"),
    ),
    RoomSensorDescription(
        key="last_ventilated",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda r, c, s: c.runtime[s].last_vented if s in c.runtime else None,
    ),
    RoomSensorDescription(
        key="airing_time_today",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=0,
        value_fn=lambda r, c, s: round(c.runtime[s].airing_minutes_today, 1) if s in c.runtime else None,
    ),
    RoomSensorDescription(
        key="airings_today",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda r, c, s: c.runtime[s].airings_today if s in c.runtime else None,
    ),
    RoomSensorDescription(
        key="next_ventilation",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda r, c, s: r.next_ventilation,
    ),
    RoomSensorDescription(
        key="aired_via",
        value_fn=lambda r, c, s: ", ".join(r.aired_via) or None,
        exists_fn=lambda c, s: bool(c.rooms[s].get(CONF_AIRED_VIA)),
    ),
    RoomSensorDescription(
        key="also_airs",
        value_fn=lambda r, c, s: ", ".join(c.room_label(o) for o in c.aired_through(s)) or None,
        exists_fn=lambda c, s: bool(c.aired_through(s)),
    ),
    RoomSensorDescription(
        key="learning_status",
        device_class=SensorDeviceClass.ENUM,
        options=[LEARNING, LEARNED, NOT_LEARNING],
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_learning_status,
    ),
    RoomSensorDescription(
        key="tau_humidity",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
        value_fn=lambda r, c, s: c.runtime[s].learned.tau_humidity if s in c.runtime else None,
    ),
    RoomSensorDescription(
        key="tau_temperature",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
        value_fn=lambda r, c, s: c.runtime[s].learned.tau_temperature if s in c.runtime else None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VentilationConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [OutdoorAbsHumiditySensor(coordinator), AdviceSensor(coordinator), UsualDepartureSensor(coordinator)]
    )
    for sid in coordinator.rooms:
        async_add_entities(
            [RoomSensor(coordinator, sid, d) for d in ROOM_SENSORS if d.exists_fn(coordinator, sid)],
            config_subentry_id=sid,
        )


class RoomSensor(RoomEntity, SensorEntity):
    """Per-room sensor."""

    entity_description: RoomSensorDescription

    def __init__(
        self, coordinator: VentilationCoordinator, sid: str, description: RoomSensorDescription
    ) -> None:
        super().__init__(coordinator, sid, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        room = self.room
        if room is None:
            return None
        return self.entity_description.value_fn(room, self.coordinator, self.subentry_id)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        room = self.room
        key = self.entity_description.key
        if room is None:
            return None
        rt = self.coordinator.runtime.get(self.subentry_id)
        if key == "need":
            a = room.advice
            attrs: dict[str, Any] = {
                "recommended": room.recommended,
                "window_open": room.window_open,
                "heating": room.heating,
                "occupied": room.occupied,
                "aired_via": room.aired_via,
                "also_airs": room.via_rooms,
                "reasons": a.reasons if a else [],
                "reasons_text": room.reasons_text,
                "snoozed_until": room.snoozed_until,
                "deferred_until": room.deferred_until,
                "deferred_reason": room.deferred_reason,
                "deferred_text": room.deferred_text,
                "deferred_humidity_change": room.deferred_ah_change,
                "deferred_temperature_change": room.deferred_t_change,
                "before_leaving": room.before_leaving,
                "leaving_at": room.leaving_at,
                "back_at": room.back_at,
                "occupied_minutes_since_airing": round(rt.occupied_minutes) if rt else None,
                "device": room.device,
                "device_until": room.device_until,
            }
            if a:
                attrs |= {
                    "humidity_score": a.humidity_score,
                    "mould_score": a.mould_score,
                    "air_score": a.air_score,
                    "cooling_score": a.cooling_score,
                    "effective_for_humidity": a.effective_for_humidity,
                    "abs_humidity_outdoor": a.abs_hum_out,
                }
            return attrs
        if key == "next_ventilation":
            return {
                "reason": room.next_reason,
                "reason_text": room.next_reason_text,
                "stale_air_at": _minute(room.stale_air_at),
                "humidity_at": _minute(room.humidity_at),
                "humidity_forecast": room.humidity_forecast,
            }
        if key == "duration" and room.advice:
            return {
                "expected_temperature_drop": room.advice.expected_temp_drop,
                "expected_humidity_after": room.advice.expected_rh_after,
                "limited_by": room.advice.limited_by,
                "window_open_minutes": round(room.window_open_minutes, 1),
            }
        if key == "airing_time_today" and rt:
            return {
                "last_airing_minutes": rt.last_airing_minutes,
                "window_open_minutes": round(room.window_open_minutes, 1),
                "estimated": not self.coordinator.rooms[self.subentry_id].get("windows"),
            }
        if key == "learning_status" and rt:
            learned = rt.learned
            h = min(learned.samples_humidity, LEARNED_SAMPLES)
            t = min(learned.samples_temperature, LEARNED_SAMPLES)
            season = bool(self.coordinator.data and self.coordinator.data.heating_season)
            progress = (h + t) / (2 * LEARNED_SAMPLES) if season else h / LEARNED_SAMPLES
            last = learned.last_airing or {}
            return {
                "humidity_airings": learned.samples_humidity,
                "temperature_airings": learned.samples_temperature,
                "airings_needed": LEARNED_SAMPLES,
                "progress": round(progress * 100),
                "last_airing_at": last.get("at"),
                "last_airing_minutes": last.get("minutes"),
                "last_airing_humidity": last.get("humidity")
                if last.get("humidity") in LEARN_RESULTS
                else None,
                "last_airing_temperature": last.get("temperature")
                if last.get("temperature") in LEARN_RESULTS
                else None,
            }
        if key in ("tau_humidity", "tau_temperature") and rt:
            learned = rt.learned
            return {
                "samples": learned.samples_humidity if key == "tau_humidity" else learned.samples_temperature,
                "moisture_rate_g_m3_h": round(learned.moisture_rate, 3)
                if learned.moisture_rate is not None
                else None,
                "recent_airings": learned.events[-5:],
            }
        return None


class OutdoorAbsHumiditySensor(AdvisorEntity, SensorEntity):
    """Outdoor absolute humidity."""

    _attr_native_unit_of_measurement = ABS_HUMIDITY_UNIT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: VentilationCoordinator) -> None:
        super().__init__(coordinator, "outdoor_absolute_humidity")

    @property
    def native_value(self) -> float | None:
        data: AdvisorData | None = self.coordinator.data
        return data.outdoor_abs_humidity if data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        data = self.coordinator.data
        if data is None:
            return None
        return {
            "outdoor_temperature": data.outdoor_temperature,
            "outdoor_humidity": data.outdoor_humidity,
            "someone_home": data.occupied,
            "heating_season": data.heating_season,
            "forecast": data.forecast,
            "raining": data.raining,
        }


class AdviceSensor(AdvisorEntity, SensorEntity):
    """Last advice text (built-in or AI generated)."""

    def __init__(self, coordinator: VentilationCoordinator) -> None:
        super().__init__(coordinator, "advice")

    @property
    def native_value(self) -> str | None:
        data = self.coordinator.data
        if data is None:
            return None
        due = [r for r in data.rooms.values() if r.recommended and r.advice]
        if not due:
            return "ok"
        text = ", ".join(f"{r.name} {r.advice.duration} min" for r in due)  # type: ignore[union-attr]
        return text[:250]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        data = self.coordinator.data
        if data is None:
            return None
        return {"title": data.advice_title, "message": data.advice_text}


class UsualDepartureSensor(AdvisorEntity, SensorEntity):
    """Next usual departure of the household, learned from the presence history."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: VentilationCoordinator) -> None:
        super().__init__(coordinator, "usual_departure")

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.usual_departure()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        routine = self.coordinator.routine()
        attrs: dict[str, Any] = {"status": self.coordinator.routine_status}
        for kind in ("workday", "other"):
            usual = getattr(routine, kind) if routine else None
            attrs[f"{kind}_departure"] = usual.departure.strftime("%H:%M") if usual else None
            attrs[f"{kind}_return"] = usual.arrival.strftime("%H:%M") if usual and usual.arrival else None
            attrs[f"{kind}_days"] = f"{usual.days}/{usual.of_days}" if usual else None
        return attrs


def _minute(when: datetime | None) -> datetime | None:
    return when.replace(second=0, microsecond=0) if when else None
