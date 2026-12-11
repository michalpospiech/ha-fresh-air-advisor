"""Integration tests against a real Home Assistant core."""

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.fresh_air_advisor.const import (
    ACTION_SNOOZE,
    CONF_HUMIDITY,
    CONF_NOTIFY_SERVICES,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_PERSONS,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_TEMPERATURE,
    CONF_WINDOWS,
    DEFAULTS,
    DOMAIN,
    SUBENTRY_ROOM,
)

OPTIONS = {
    **DEFAULTS,
    CONF_OUTDOOR_TEMPERATURE: "sensor.out_t",
    CONF_OUTDOOR_HUMIDITY: "sensor.out_h",
    CONF_PERSONS: ["person.michal"],
    CONF_NOTIFY_SERVICES: ["notify.family"],
    CONF_QUIET_START: "00:00:00",
    CONF_QUIET_END: "00:00:00",
    "notify_batch_minutes": 0,  # send right away; batching has its own test
    "notify_persistent": False,
}


def _serialize(schema):
    """Serialize a form schema the way Home Assistant sends it to the frontend."""
    from homeassistant.helpers import config_validation as cv

    try:  # Home Assistant 2026.x replaced voluptuous-serialize with probatio
        from probatio import to_field_list
    except ImportError:
        from voluptuous_serialize import convert as to_field_list
    return to_field_list(schema, custom_serializer=cv.custom_serializer)


def _set_climate(hass: HomeAssistant, rh_in: float = 68, t_in: float = 22, t_out: float = -2) -> None:
    hass.states.async_set("sensor.out_t", str(t_out), {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.out_h", "90", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.bed_t", str(t_in), {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.bed_h", str(rh_in), {"unit_of_measurement": "%"})


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_WINDOWS: ["binary_sensor.bed_window"],
                },
            )
        ],
    )
    entry.add_to_hass(hass)
    return entry


async def _setup(hass: HomeAssistant, entry: MockConfigEntry, **climate: float) -> None:
    await async_setup_component(hass, "persistent_notification", {})
    hass.states.async_set("person.michal", "home", {"device_trackers": [_TRACKERS.get("person.michal", "")]})
    hass.states.async_set("binary_sensor.bed_window", "off")
    _set_climate(hass, **climate)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_config_flow(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Dům"})
    assert result["errors"] == {"base": "outdoor_source_required"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Dům", "weather": "weather.home"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["weather"] == "weather.home"
    assert result["options"]["rh_target"] == 50.0


async def test_room_subentry_and_options(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await _setup(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "Pracovna", CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert len(entry.subentries) == 2
    assert hass.states.get("binary_sensor.pracovna_airing_recommended") is not None

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    new = {
        "sources": {CONF_OUTDOOR_TEMPERATURE: "sensor.out_t", CONF_OUTDOOR_HUMIDITY: "sensor.out_h"},
        "presence": {CONF_PERSONS: ["person.michal"], "heating_outdoor_threshold": 14},
        "notifications": {
            "notify_persons_at_home": True,
            "notify_cooldown": 60,
            "quiet_start": "22:00:00",
            "quiet_end": "07:00:00",
            "notify_types": ["recommendation"],
            "actionable_notifications": True,
        },
        "ai": {},
        "tuning": {
            k: DEFAULTS[k]
            for k in (
                "rh_target",
                "rh_high",
                "rh_low",
                "vent_interval",
                "need_threshold",
                "max_temp_drop",
                "min_duration",
                "max_duration",
                "max_duration_heating",
                "f_rsi",
                "comfort_max",
                "cooling_enabled",
                "auto_detect",
            )
        },
    }
    result = await hass.config_entries.options.async_configure(result["flow_id"], new)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["notify_cooldown"] == 60
    assert entry.options["notify_types"] == ["recommendation"]


async def test_entities_and_recommendation(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    calls = async_mock_service(hass, "notify", "family")
    await _setup(hass, entry)

    need = hass.states.get("sensor.loznice_airing_need")
    assert need is not None and float(need.state) >= 70
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"
    duration = hass.states.get("sensor.loznice_recommended_airing_time")
    assert 3 <= float(duration.state) <= 10
    assert hass.states.get("binary_sensor.vetrani_airing_recommended_somewhere").state == "on"
    assert len(calls) == 1
    assert "Ložnice" in calls[0].data["message"]

    # cooldown: no second notification on the next tick
    await hass.services.async_call(DOMAIN, "evaluate", {}, blocking=True)
    assert len(calls) == 1
    # forced
    await hass.services.async_call(DOMAIN, "evaluate", {"notify": True}, blocking=True)
    assert len(calls) == 2


async def test_nobody_home_no_recommendation_notification(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    calls = async_mock_service(hass, "notify", "family")
    await async_setup_component(hass, "persistent_notification", {})
    hass.states.async_set("person.michal", "not_home")
    hass.states.async_set("binary_sensor.bed_window", "off")
    _set_climate(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"
    assert calls == []


async def test_window_learning_and_close_reminder(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    calls = async_mock_service(hass, "notify", "family")
    await _setup(hass, entry)
    calls.clear()

    hass.states.async_set("binary_sensor.bed_window", "on")
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "off"
    t, rh = 22.0, 68.0
    for _ in range(20):
        freezer.tick(timedelta(minutes=1))
        t -= 0.25
        rh -= 1.5
        _set_climate(hass, rh_in=rh, t_in=t)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    titles = [c.data["title"] for c in calls]
    assert any(title.startswith(("Vyvětráno", "Aired enough")) for title in titles)
    assert any(title.startswith(("Zavři okno", "Close the window")) for title in titles)
    # "aired enough" comes first, "close it" clearly later
    assert titles.index(next(t for t in titles if t.startswith(("Vyvětráno", "Aired")))) < titles.index(
        next(t for t in titles if t.startswith(("Zavři", "Close")))
    )

    hass.states.async_set("binary_sensor.bed_window", "off")
    await hass.async_block_till_done()
    for _ in range(7):
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert float(hass.states.get("sensor.loznice_airing_time_today").state) == pytest.approx(20, abs=1.5)
    assert hass.states.get("sensor.loznice_airings_today").state == "1"
    tau = hass.states.get("sensor.loznice_learned_humidity_exchange_time")
    assert tau.attributes["samples"] == 1
    status = hass.states.get("sensor.loznice_learning_status")
    assert status.state == "learning"
    assert status.attributes["humidity_airings"] == 1
    assert status.attributes["last_airing_humidity"] == "learned"
    assert 0 < status.attributes["progress"] < 100
    assert hass.states.get("sensor.loznice_last_aired").state not in ("unknown", "unavailable")


async def test_mobile_snooze_action_and_services(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    phone = async_mock_service(hass, "notify", "mobile_app_michal_iphone")
    calls = async_mock_service(hass, "notify", "family")
    _add_phone(hass, "person.michal", "Michal iPhone")
    await _setup(hass, entry)
    assert len(calls) == 1 and len(phone) == 1
    snooze_action = phone[0].data["data"]["actions"][1]["action"]
    hass.bus.async_fire("mobile_app_notification_action", {"action": snooze_action})
    await hass.async_block_till_done()
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["snoozed_until"] is not None
    await hass.services.async_call(DOMAIN, "evaluate", {"notify": True}, blocking=True)
    assert len(calls) == 1

    await hass.services.async_call(
        DOMAIN, "snooze", {"entity_id": ["sensor.loznice_airing_need"], "minutes": 0}, blocking=True
    )
    await hass.services.async_call(DOMAIN, "mark_ventilated", {}, blocking=True)
    await hass.services.async_call(DOMAIN, "reset_learning", {}, blocking=True)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.loznice_mark_as_aired"}, blocking=True
    )
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.vetrani_notifications"}, blocking=True
    )
    assert hass.states.get("switch.vetrani_notifications").state == "off"


def _add_phone(hass: HomeAssistant, person: str, device_name: str) -> None:
    """Register a Companion app phone for a person (person state is set later by _setup or the test)."""
    phone_entry = MockConfigEntry(domain="mobile_app")
    phone_entry.add_to_hass(hass)
    slug = device_name.lower().replace(" ", "_")
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=phone_entry.entry_id, identifiers={("mobile_app", slug)}, name=device_name
    )
    er.async_get(hass).async_get_or_create(
        "device_tracker",
        "mobile_app",
        slug,
        device_id=device.id,
        suggested_object_id=slug,
        config_entry=phone_entry,
    )
    _TRACKERS[person] = f"device_tracker.{slug}"


_TRACKERS: dict[str, str] = {}


@pytest.fixture(autouse=True)
def _reset_trackers() -> None:
    _TRACKERS.clear()


async def test_floors_notify_only_their_people(hass: HomeAssistant) -> None:
    """Upstairs rooms go to Michal, downstairs rooms to Renáta, extra services get everything."""
    michal = async_mock_service(hass, "notify", "mobile_app_michal_iphone")
    renata = async_mock_service(hass, "notify", "mobile_app_renata_iphone")
    family = async_mock_service(hass, "notify", "family")
    _add_phone(hass, "person.michal", "Michal iPhone")
    _add_phone(hass, "person.renata", "Renata iPhone")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options={**OPTIONS, CONF_PERSONS: ["person.michal", "person.renata"]},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_PERSONS: ["person.michal"],
                },
            ),
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Obývák přízemí",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_PERSONS: ["person.renata"],
                },
            ),
        ],
    )
    entry.add_to_hass(hass)
    await async_setup_component(hass, "persistent_notification", {})
    for person in ("person.michal", "person.renata"):
        hass.states.async_set(person, "home", {"device_trackers": [_TRACKERS[person]]})
    _set_climate(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert len(michal) == 1 and "Ložnice" in michal[0].data["message"]
    assert "Obývák přízemí" not in michal[0].data["message"]
    assert len(renata) == 1 and "Obývák přízemí" in renata[0].data["message"]
    assert "Ložnice" not in renata[0].data["message"]
    assert (
        len(family) == 1 and "Ložnice" in family[0].data["message"] and "Obývák" in family[0].data["message"]
    )

    # Renáta's "Done" marks only her room as aired
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": renata[0].data["data"]["actions"][0]["action"]}
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.obyvak_prizemi_last_aired").state not in ("unknown", "unavailable")
    assert hass.states.get("sensor.loznice_last_aired").state == "unknown"
    # no window sensor -> the airing is counted with the recommended time as an estimate
    assert hass.states.get("sensor.obyvak_prizemi_airings_today").state == "1"
    today = hass.states.get("sensor.obyvak_prizemi_airing_time_today")
    assert float(today.state) > 0 and today.attributes["estimated"] is True


async def test_person_phone_resolution(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    phone = async_mock_service(hass, "notify", "mobile_app_michal_iphone")
    async_mock_service(hass, "notify", "family")
    _add_phone(hass, "person.michal", "Michal iPhone")
    await _setup(hass, entry)
    assert len(phone) == 1
    assert phone[0].data["data"]["actions"][1]["action"].startswith(ACTION_SNOOZE)


async def test_unload(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    async_mock_service(hass, "notify", "family")
    await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_forms_serialize_for_frontend(hass: HomeAssistant, entry: MockConfigEntry) -> None:

    async_mock_service(hass, "notify", "family")
    await _setup(hass, entry)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    serialized = _serialize(result["data_schema"])
    names = [field["name"] for field in serialized]
    assert names == ["sources", "presence", "notifications", "ai", "tuning"]
    notify = next(f for f in serialized if f["name"] == "notifications")
    services = next(f for f in notify["schema"] if f["name"] == "notify_services")
    assert "notify.family" in services["selector"]["select"]["options"]
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_ROOM),
        context={"source": config_entries.SOURCE_RECONFIGURE, "subentry_id": next(iter(entry.subentries))},
    )
    serialized = _serialize(result["data_schema"])
    assert serialized[0]["default"] == "Ložnice"


async def test_room_persons_override(hass: HomeAssistant) -> None:
    calls = async_mock_service(hass, "notify", "family")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Dětský pokoj",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_PERSONS: ["person.kid"],
                },
            )
        ],
    )
    entry.add_to_hass(hass)
    hass.states.async_set("person.kid", "school")
    await _setup(hass, entry)
    state = hass.states.get("sensor.detsky_pokoj_airing_need")
    assert state.attributes["occupied"] is False
    assert calls == []


async def test_ai_text(hass: HomeAssistant) -> None:
    from homeassistant.core import SupportsResponse

    calls = async_mock_service(hass, "notify", "family")
    ai = async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"data": "Otevři ložnici na 5 minut, je tam vlhko."},
        supports_response=SupportsResponse.ONLY,
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options={**OPTIONS, "ai_task_entity": "ai_task.openai"},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h"},
            )
        ],
    )
    entry.add_to_hass(hass)
    await _setup(hass, entry)
    assert len(ai) == 1 and ai[0].data["entity_id"] == "ai_task.openai"
    assert calls[0].data["message"] == "Otevři ložnici na 5 minut, je tam vlhko."
    assert hass.states.get("sensor.vetrani_advice").attributes["message"].startswith("Otevři")


@pytest.mark.parametrize(
    "options",
    [{"notify_types": ["recommendation"]}, {"close_reminder": False, "notify_types": None}],
)
async def test_notify_types_filter(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, options: dict
) -> None:
    calls = async_mock_service(hass, "notify", "family")
    opts = {**OPTIONS, **{k: v for k, v in options.items() if v is not None}}
    if options.get("notify_types") is None:
        opts.pop("notify_types", None)  # options saved by 0.3 and older
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=opts,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_WINDOWS: ["binary_sensor.bed_window"],
                },
            )
        ],
    )
    entry.add_to_hass(hass)
    await _setup(hass, entry)
    calls.clear()
    hass.states.async_set("binary_sensor.bed_window", "on")
    await hass.async_block_till_done()
    for _ in range(25):
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    titles = [c.data["title"] for c in calls]
    if "close_reminder" in options:  # legacy switch off: "aired enough" yes, "close" no
        assert any(t.startswith("Aired") or t.startswith("Vyvětráno") for t in titles)
        assert not any(t.startswith(("Zavři", "Close")) for t in titles)
    else:
        assert titles == []


async def test_window_already_open_before_setup(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """After a restart/reload the open time counts from when the window really opened."""
    calls = async_mock_service(hass, "notify", "family")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_WINDOWS: ["binary_sensor.bed_window"],
                },
            )
        ],
    )
    entry.add_to_hass(hass)
    await async_setup_component(hass, "persistent_notification", {})
    hass.states.async_set("person.michal", "home")
    _set_climate(hass, rh_in=45)
    hass.states.async_set("binary_sensor.bed_window", "on")
    freezer.tick(timedelta(minutes=8))  # window open for 8 minutes before HA (re)started the integration
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    titles = [c.data["title"] for c in calls]
    assert any(t.startswith(("Vyvětráno", "Aired enough")) for t in titles)

    hass.states.async_set("binary_sensor.bed_window", "off")
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.loznice_airings_today").state == "1"
    assert hass.states.get("sensor.loznice_last_aired").state not in ("unknown", "unavailable")
    # the session started before we watched it: it must not be used for learning
    assert hass.states.get("sensor.loznice_learned_humidity_exchange_time").attributes["samples"] == 0


async def test_generic_room_names_use_area(hass: HomeAssistant) -> None:
    """Rooms all called like the integration are shown by their area in notifications."""
    from homeassistant.helpers import area_registry as ar

    calls = async_mock_service(hass, "notify", "family")
    areas = ar.async_get(hass)
    bedroom = areas.async_create("Ložnice")
    kitchen = areas.async_create("Kuchyně")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Větrání",
                unique_id=None,
                data={CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h", "area": bedroom.id},
            ),
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Větrání",
                unique_id=None,
                data={CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h", "area": kitchen.id},
            ),
        ],
    )
    entry.add_to_hass(hass)
    await _setup(hass, entry)
    message = calls[0].data["message"]
    assert "Ložnice:" in message and "Kuchyně:" in message and "Větrání:" not in message


def _hall_entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                subentry_id="bedroom",
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_WINDOWS: ["binary_sensor.bed_window"],
                },
            ),
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Chodba",
                unique_id=None,
                subentry_id="hall",
                data={
                    CONF_TEMPERATURE: "sensor.hall_t",
                    CONF_HUMIDITY: "sensor.hall_h",
                    "aired_via": ["bedroom"],
                },
            ),
        ],
    )
    entry.add_to_hass(hass)
    return entry


async def test_room_aired_through_neighbour(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    calls = async_mock_service(hass, "notify", "family")
    entry = _hall_entry(hass)
    hass.states.async_set("sensor.hall_t", "22", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.hall_h", "70", {"unit_of_measurement": "%"})
    await async_setup_component(hass, "persistent_notification", {})
    hass.states.async_set("person.michal", "home")
    hass.states.async_set("binary_sensor.bed_window", "off")
    _set_climate(hass, rh_in=45)  # the bedroom itself is fine
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # the hall needs air, but the reminder names the bedroom and asks to keep the door open
    assert hass.states.get("binary_sensor.chodba_airing_recommended").state == "on"
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"
    message = calls[0].data["message"]
    assert message.startswith("Ložnice:") and "Chodba" in message and "\nChodba:" not in message
    assert hass.states.get("sensor.chodba_airing_need").attributes["aired_via"] == ["Ložnice"]
    assert hass.states.get("sensor.chodba_aired_through").state == "Ložnice"
    assert hass.states.get("sensor.loznice_also_airs").state == "Chodba"
    assert hass.states.get("sensor.loznice_aired_through") is None
    assert hass.states.get("sensor.chodba_also_airs") is None

    # "next airing" of a due room stays put instead of moving to "now" every minute
    due_since = hass.states.get("sensor.chodba_next_airing").state
    for _ in range(3):
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert hass.states.get("sensor.chodba_next_airing").state == due_since

    # airing the bedroom airs the hall too
    hass.states.async_set("binary_sensor.bed_window", "on")
    await hass.async_block_till_done()
    for _ in range(6):
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    hass.states.async_set("binary_sensor.bed_window", "off")
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.chodba_last_aired").state not in ("unknown", "unavailable")
    assert hass.states.get("sensor.chodba_airings_today").state == "1"
    assert float(hass.states.get("sensor.chodba_airing_time_today").state) >= 5


async def test_manual_airing_of_neighbour_counts(hass: HomeAssistant) -> None:
    async_mock_service(hass, "notify", "family")
    entry = _hall_entry(hass)
    hass.states.async_set("sensor.hall_t", "22", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.hall_h", "45", {"unit_of_measurement": "%"})
    await _setup(hass, entry)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.loznice_mark_as_aired"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.chodba_last_aired").state not in ("unknown", "unavailable")
    assert hass.states.get("sensor.chodba_airings_today").state == "1"


async def test_aired_via_options_in_room_form(hass: HomeAssistant) -> None:
    async_mock_service(hass, "notify", "family")
    entry = _hall_entry(hass)
    hass.states.async_set("sensor.hall_t", "22", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.hall_h", "45", {"unit_of_measurement": "%"})
    await _setup(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_ROOM),
        context={"source": config_entries.SOURCE_RECONFIGURE, "subentry_id": "hall"},
    )

    fields = _serialize(result["data_schema"])
    via = next(f for f in fields if f["name"] == "aired_via")
    assert via["selector"]["select"]["options"] == [{"value": "bedroom", "label": "Ložnice"}]
    assert via["description"]["suggested_value"] == ["bedroom"]


async def test_quiet_hours_postpone_non_urgent_airing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to("2026-12-03 20:00:00+00:00")  # midday in the test time zone
    calls = async_mock_service(hass, "notify", "family")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS | {"quiet_start": "00:00:00", "quiet_end": "23:59:00", "need_threshold": 30},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_WINDOWS: ["binary_sensor.bed_window"],
                },
            )
        ],
    )
    entry.add_to_hass(hass)
    await _setup(hass, entry)
    _set_climate(hass, rh_in=55, t_out=8)  # needs air, far from the mould limit
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=1))
    await hass.async_block_till_done()

    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "off"
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["deferred_reason"] == "quiet_hours"
    end = dt_util.as_utc(dt_util.now().replace(hour=23, minute=59, second=0, microsecond=0))
    assert need.attributes["deferred_until"] == end
    assert hass.states.get("sensor.loznice_next_airing").state == end.isoformat()

    # close to the mould limit: recommended even at night (the notification still waits)
    _set_climate(hass, rh_in=75, t_out=8)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=2))
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"
    assert hass.states.get("sensor.loznice_airing_need").attributes["deferred_until"] is None
    assert not calls

    # switched off: quiet hours only hold back notifications, as before
    hass.config_entries.async_update_entry(entry, options=entry.options | {"quiet_defer": False})
    await hass.async_block_till_done()
    _set_climate(hass, rh_in=55, t_out=8)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=3))
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"


def _two_rooms(hass: HomeAssistant, options: dict) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options={**OPTIONS, **options},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_WINDOWS: ["binary_sensor.bed_window"],
                },
            ),
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Kuchyň",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.kit_t",
                    CONF_HUMIDITY: "sensor.kit_h",
                    CONF_WINDOWS: ["binary_sensor.kit_window"],
                },
            ),
        ],
    )
    entry.add_to_hass(hass)
    return entry


def _kitchen(hass: HomeAssistant, rh: float) -> None:
    hass.states.async_set("sensor.kit_t", "22", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.kit_h", str(rh), {"unit_of_measurement": "%"})


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: int = 1) -> None:
    for _ in range(minutes):
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()


async def test_reminders_are_gathered_into_one_message(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    from homeassistant.components import persistent_notification as pn

    calls = async_mock_service(hass, "notify", "family")
    phone = async_mock_service(hass, "notify", "mobile_app_michal_iphone")
    _add_phone(hass, "person.michal", "Michal iPhone")
    entry = _two_rooms(
        hass, {"notify_batch_minutes": 3, "notify_persistent": True, "notify_url": "/dashboard-vetrani"}
    )
    hass.states.async_set("binary_sensor.kit_window", "off")
    _kitchen(hass, 45)
    await _setup(hass, entry, rh_in=62, t_out=8)  # the bedroom needs air now, the kitchen does not
    assert not calls  # gathering

    _kitchen(hass, 68)  # the kitchen becomes due a minute later, with a higher need
    await _tick(hass, freezer, 3)
    assert len(calls) == 1 and len(phone) == 1
    message = calls[0].data["message"]
    assert "Ložnice" in message and "Kuchyň" in message
    # most needed first
    assert message.index("Kuchyň") < message.index("Ložnice")
    data = phone[0].data["data"]
    assert data["tag"].startswith(DOMAIN) and data["url"] == data["clickAction"] == "/dashboard-vetrani"
    shown = pn._async_get_or_create_notifications(hass)
    assert f"{DOMAIN}_{entry.entry_id}" in shown
    assert "Kuchyň" in shown[f"{DOMAIN}_{entry.entry_id}"]["message"]

    # both aired -> nothing recommended -> the copy in Home Assistant goes away
    await hass.services.async_call(
        DOMAIN, "mark_ventilated", {"entity_id": "button.loznice_mark_as_aired"}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN, "mark_ventilated", {"entity_id": "button.kuchyn_mark_as_aired"}, blocking=True
    )
    _set_climate(hass, rh_in=45, t_out=8)
    _kitchen(hass, 45)
    await _tick(hass, freezer)
    assert f"{DOMAIN}_{entry.entry_id}" not in pn._async_get_or_create_notifications(hass)


async def test_rooms_near_the_threshold_join(hass: HomeAssistant) -> None:
    calls = async_mock_service(hass, "notify", "family")
    entry = _two_rooms(hass, {})
    hass.states.async_set("binary_sensor.kit_window", "off")
    _kitchen(hass, 59)  # need a little below the threshold of 70
    await _setup(hass, entry, t_out=8)
    kitchen_need = float(hass.states.get("sensor.kuchyn_airing_need").state)
    assert 55 <= kitchen_need < 70
    assert hass.states.get("binary_sensor.kuchyn_airing_recommended").state == "off"
    message = calls[0].data["message"]
    assert message.startswith("Ložnice:")
    assert "While you're at it: Kuchyň" in message


async def test_hourly_limit(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    calls = async_mock_service(hass, "notify", "family")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options={**OPTIONS, "notify_max_per_hour": 1, "notify_cooldown": 10},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h"},
            )
        ],
    )
    entry.add_to_hass(hass)
    await _setup(hass, entry)
    assert len(calls) == 1
    await _tick(hass, freezer, 15)  # past the 10 min cooldown, still within the hour
    assert len(calls) == 1
    await _tick(hass, freezer, 50)  # an hour later
    assert len(calls) == 2


async def test_open_window_messages_are_merged(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    calls = async_mock_service(hass, "notify", "family")
    entry = _two_rooms(hass, {"notify_types": ["aired_enough"]})
    hass.states.async_set("binary_sensor.kit_window", "off")
    _kitchen(hass, 68)
    await _setup(hass, entry)
    hass.states.async_set("binary_sensor.bed_window", "on")
    hass.states.async_set("binary_sensor.kit_window", "on")
    await hass.async_block_till_done()
    await _tick(hass, freezer, 12)
    enough = [c for c in calls if c.data["title"].startswith("Aired enough")]
    assert len(enough) == 1
    assert "Ložnice" in enough[0].data["message"] and "Kuchyň" in enough[0].data["message"]


def _weather(
    hass: HomeAssistant, hours: list[tuple[float, float, str]], *, state: str = "cloudy", features: int = 2
):
    """A weather entity with an hourly forecast from the current hour: (temperature, humidity, condition)."""
    from homeassistant.core import ServiceCall, SupportsResponse

    hass.states.async_set("weather.home", state, {"supported_features": features, "temperature_unit": "°C"})
    start = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    forecast = [
        {
            "datetime": (start + timedelta(hours=i)).isoformat(),
            "temperature": t,
            "humidity": rh,
            "condition": c,
        }
        for i, (t, rh, c) in enumerate(hours)
    ]
    calls: list[ServiceCall] = []

    async def get_forecasts(call: ServiceCall) -> dict:
        calls.append(call)
        return {"weather.home": {"forecast": forecast}}

    hass.services.async_register(
        "weather", "get_forecasts", get_forecasts, supports_response=SupportsResponse.ONLY
    )
    return start, calls


def _weather_entry(hass: HomeAssistant, **options) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS | {"weather": "weather.home", "need_threshold": 30} | options,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={
                    CONF_TEMPERATURE: "sensor.bed_t",
                    CONF_HUMIDITY: "sensor.bed_h",
                    CONF_WINDOWS: ["binary_sensor.bed_window"],
                },
            )
        ],
    )
    entry.add_to_hass(hass)
    return entry


async def test_waits_for_drier_weather(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to("2026-12-03 20:20:00+00:00")  # 12:20 in the test time zone
    notify = async_mock_service(hass, "notify", "family")
    start, forecasts = _weather(
        hass, [(8, 90, "cloudy"), (8, 90, "cloudy"), (8, 60, "sunny"), (8, 60, "sunny")]
    )
    entry = _weather_entry(hass)
    await _setup(hass, entry, rh_in=58, t_out=8)  # needs drying, not urgent

    need = hass.states.get("sensor.loznice_airing_need")
    until = start + timedelta(hours=2)
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "off"
    assert need.attributes["deferred_reason"] == "drier"
    assert need.attributes["deferred_until"] == until
    assert need.attributes["deferred_humidity_change"] == pytest.approx(-2.47, abs=0.01)
    assert need.attributes["deferred_text"] == "Waits until 14:00: drier outside then (−2.5 g/m³)"
    assert hass.states.get("sensor.loznice_next_airing").state == until.isoformat()
    outdoor = hass.states.get("sensor.vetrani_outdoor_absolute_humidity")
    assert outdoor.attributes["forecast"] == "ok"
    assert forecasts[0].data["type"] == "hourly"
    assert not notify

    # the forecast is read every 30 minutes, not every minute
    await _tick(hass, freezer, 20)
    assert len(forecasts) == 1
    await _tick(hass, freezer, 10)
    assert len(forecasts) == 2

    # the planned time comes: airing is recommended and not postponed again
    freezer.move_to(until)
    await _tick(hass, freezer)
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"
    assert hass.states.get("sensor.loznice_airing_need").attributes["deferred_until"] is None
    assert len(notify) == 1


async def test_waits_for_the_rain_to_stop(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to("2026-12-03 20:20:00+00:00")
    start, _ = _weather(hass, [(8, 95, "rainy"), (8, 95, "pouring"), (8, 90, "cloudy")], state="rainy")
    entry = _weather_entry(hass)
    await _setup(hass, entry, rh_in=55, t_out=8)  # stale air only, no drying needed

    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["deferred_reason"] == "rain"
    assert need.attributes["deferred_until"] == start + timedelta(hours=2)
    assert hass.states.get("sensor.vetrani_outdoor_absolute_humidity").attributes["raining"] is True

    # the rain stopped earlier than forecast
    hass.states.async_set("weather.home", "cloudy", {"supported_features": 2, "temperature_unit": "°C"})
    await _tick(hass, freezer)
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"


async def test_urgent_airing_and_waiting_turned_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to("2026-12-03 20:20:00+00:00")
    _weather(hass, [(8, 90, "cloudy"), (8, 40, "sunny"), (8, 40, "sunny")])
    entry = _weather_entry(hass)
    await _setup(hass, entry, rh_in=75, t_out=8)  # close to the mould limit
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"

    hass.config_entries.async_update_entry(entry, options=entry.options | {"forecast_max_wait": 0})
    await hass.async_block_till_done()
    _set_climate(hass, rh_in=58, t_out=8)
    await _tick(hass, freezer)
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"
    assert hass.states.get("sensor.vetrani_outdoor_absolute_humidity").attributes["forecast"] == "off"


async def test_weather_without_hourly_forecast(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to("2026-12-03 20:20:00+00:00")
    _, forecasts = _weather(hass, [(8, 90, "cloudy"), (8, 40, "sunny")], features=1)  # daily only
    entry = _weather_entry(hass)
    await _setup(hass, entry, rh_in=58, t_out=8)
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"
    assert (
        hass.states.get("sensor.vetrani_outdoor_absolute_humidity").attributes["forecast"] == "not_supported"
    )
    assert not forecasts


async def test_maximum_wait(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to("2026-12-03 20:20:00+00:00")
    start, _ = _weather(hass, [(8, 90, "cloudy")] * 3 + [(8, 40, "sunny")] * 3)
    entry = _weather_entry(hass, forecast_max_wait=2)
    await _setup(hass, entry, rh_in=58, t_out=8)
    # 15:00 is after the deadline (12:20 + 2 h)
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"

    hass.config_entries.async_update_entry(entry, options=entry.options | {"forecast_max_wait": 3})
    await hass.async_block_till_done()
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["deferred_until"] == start + timedelta(hours=3)


async def test_rain_sensor_without_weather(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to("2026-12-03 20:20:00+00:00")
    hass.states.async_set("binary_sensor.rain", "on")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS | {"rain_sensor": "binary_sensor.rain", "need_threshold": 30},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title="Ložnice",
                unique_id=None,
                data={CONF_TEMPERATURE: "sensor.bed_t", CONF_HUMIDITY: "sensor.bed_h"},
            )
        ],
    )
    entry.add_to_hass(hass)
    await _setup(hass, entry, rh_in=55, t_out=8)

    # no forecast: waits while it rains, at most until the maximum wait
    need = hass.states.get("sensor.loznice_airing_need")
    assert need.attributes["deferred_reason"] == "rain"
    assert need.attributes["deferred_until"] == dt_util.utcnow() + timedelta(hours=3)
    assert hass.states.get("sensor.vetrani_outdoor_absolute_humidity").attributes["raining"] is True

    hass.states.async_set("binary_sensor.rain", "off")
    await _tick(hass, freezer)
    assert hass.states.get("binary_sensor.loznice_airing_recommended").state == "on"

    # wet for more than an hour without the weather agreeing: the sensor is drying, not raining
    hass.states.async_set("binary_sensor.rain", "on")
    await _tick(hass, freezer, 59)
    assert hass.states.get("sensor.vetrani_outdoor_absolute_humidity").attributes["raining"] is True
    await _tick(hass, freezer, 2)
    assert hass.states.get("sensor.vetrani_outdoor_absolute_humidity").attributes["raining"] is False


@pytest.mark.parametrize(
    ("mode", "weather", "sensor", "raining"),
    [
        ("either", "rainy", "off", True),
        ("either", "cloudy", "on", True),
        ("either", "cloudy", "off", False),
        ("confirm", "cloudy", "on", False),
        ("confirm", "rainy", "off", False),
        ("confirm", "rainy", "on", True),
        ("sensor_only", "rainy", "off", False),
        ("sensor_only", "cloudy", "on", True),
        ("confirm", "rainy", "unavailable", True),  # an unavailable sensor is left out
        ("sensor_only", "rainy", "unknown", True),
        ("confirm", "unavailable", "on", True),  # so is an unavailable weather entity
    ],
)
async def test_rain_sensor_modes(
    hass: HomeAssistant, mode: str, weather: str, sensor: str, raining: bool
) -> None:
    hass.states.async_set("binary_sensor.rain", sensor)
    hass.states.async_set("weather.home", weather, {"supported_features": 0})
    entry = _weather_entry(hass, rain_sensor="binary_sensor.rain", rain_sensor_mode=mode)
    await _setup(hass, entry)
    assert hass.states.get("sensor.vetrani_outdoor_absolute_humidity").attributes["raining"] is raining


async def test_old_wet_sensor_counts_when_the_weather_agrees(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to("2026-12-03 20:20:00+00:00")
    hass.states.async_set("binary_sensor.rain", "on")
    hass.states.async_set("weather.home", "rainy", {"supported_features": 0})
    entry = _weather_entry(hass, rain_sensor="binary_sensor.rain", rain_sensor_mode="confirm")
    await _setup(hass, entry)
    await _tick(hass, freezer, 90)
    assert hass.states.get("sensor.vetrani_outdoor_absolute_humidity").attributes["raining"] is True


async def test_neighbours_aired_at_once_count_once(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    async_mock_service(hass, "notify", "family")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        options=OPTIONS,
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_ROOM,
                title=title,
                unique_id=None,
                subentry_id=sid,
                data={CONF_TEMPERATURE: f"sensor.{sid}_t", CONF_HUMIDITY: f"sensor.{sid}_h"}
                | (
                    {CONF_WINDOWS: [f"binary_sensor.{sid}_window"]}
                    if sid != "hall"
                    else {"aired_via": ["bed", "kit"]}
                ),
            )
            for sid, title in (("bed", "Ložnice"), ("kit", "Kuchyň"), ("hall", "Chodba"))
        ],
    )
    entry.add_to_hass(hass)
    for sid in ("bed", "kit", "hall"):
        hass.states.async_set(f"sensor.{sid}_t", "22", {"unit_of_measurement": "°C"})
        hass.states.async_set(f"sensor.{sid}_h", "45", {"unit_of_measurement": "%"})
    hass.states.async_set("binary_sensor.bed_window", "off")
    hass.states.async_set("binary_sensor.kit_window", "off")
    await _setup(hass, entry)

    async def minutes(count: int) -> None:
        for _ in range(count):
            freezer.tick(timedelta(minutes=1))
            async_fire_time_changed(hass)
            await hass.async_block_till_done()

    # both windows open at once, closed one after another
    hass.states.async_set("binary_sensor.bed_window", "on")
    hass.states.async_set("binary_sensor.kit_window", "on")
    await minutes(6)
    hass.states.async_set("binary_sensor.bed_window", "off")
    await minutes(2)
    hass.states.async_set("binary_sensor.kit_window", "off")
    await minutes(1)
    assert hass.states.get("sensor.chodba_airings_today").state == "1"
    assert float(hass.states.get("sensor.chodba_airing_time_today").state) == pytest.approx(8, abs=1)

    # later, one window again: a second airing
    await minutes(10)
    hass.states.async_set("binary_sensor.bed_window", "on")
    await minutes(5)
    hass.states.async_set("binary_sensor.bed_window", "off")
    await minutes(1)
    assert hass.states.get("sensor.chodba_airings_today").state == "2"


async def test_migration_adds_before_leaving(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Větrání",
        version=1,
        minor_version=1,
        options=OPTIONS | {"notify_types": ["recommendation", "close_window"]},
    )
    entry.add_to_hass(hass)
    await _setup(hass, entry)
    assert entry.minor_version == 3
    assert entry.options["notify_types"] == ["recommendation", "close_window", "before_leaving", "rain"]

    other = MockConfigEntry(
        domain=DOMAIN,
        title="Jiný",
        version=1,
        minor_version=1,
        options=OPTIONS | {"notify_types": ["close_window"]},
    )
    other.add_to_hass(hass)
    assert await hass.config_entries.async_setup(other.entry_id)
    assert other.options["notify_types"] == ["close_window", "rain"]


async def test_usual_departure_without_recorder(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await _setup(hass, entry)
    departure = hass.states.get("sensor.vetrani_usual_departure")
    assert departure.state == "unknown"
    assert departure.attributes["status"] == "no_history"

    hass.config_entries.async_update_entry(entry, options=entry.options | {"leave_lead_minutes": 0})
    await hass.async_block_till_done()
    assert hass.states.get("sensor.vetrani_usual_departure").attributes["status"] == "off"


async def test_rooms_hang_under_the_house_device(
    hass: HomeAssistant, entry: MockConfigEntry, caplog: pytest.LogCaptureFixture
) -> None:
    await _setup(hass, entry)
    devices = dr.async_get(hass)
    house = devices.async_get(entry.runtime_data.hub_device_id)
    assert house is not None
    assert (DOMAIN, entry.entry_id) in house.identifiers
    rooms = [d for d in dr.async_entries_for_config_entry(devices, entry.entry_id) if d.id != house.id]
    assert rooms
    assert all(room.via_device_id == house.id for room in rooms)
    assert "via_device" not in caplog.text
