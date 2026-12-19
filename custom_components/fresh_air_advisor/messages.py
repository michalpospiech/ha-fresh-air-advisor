"""Built-in (non-AI) notification texts."""

from __future__ import annotations

from typing import Any

LANGUAGES = ("cs", "sk", "pl", "de", "hu", "it", "en")

REASONS: dict[str, dict[str, str]] = {
    "humidity_high": {
        "cs": "vysoká vlhkost",
        "sk": "vysoká vlhkosť",
        "pl": "wysoka wilgotność",
        "de": "hohe Luftfeuchtigkeit",
        "hu": "magas páratartalom",
        "it": "umidità alta",
        "en": "high humidity",
    },
    "mould_risk": {
        "cs": "riziko plísně u studených stěn",
        "sk": "riziko plesne pri studených stenách",
        "pl": "ryzyko pleśni przy zimnych ścianach",
        "de": "Schimmelrisiko an kalten Wänden",
        "hu": "penészkockázat a hideg falaknál",
        "it": "rischio di muffa sulle pareti fredde",
        "en": "mould risk on cold surfaces",
    },
    "co2_high": {
        "cs": "vysoké CO₂",
        "sk": "vysoké CO₂",
        "pl": "wysokie CO₂",
        "de": "hohes CO₂",
        "hu": "magas CO₂",
        "it": "CO₂ alta",
        "en": "high CO₂",
    },
    "stale_air": {
        "cs": "dlouho nevětráno",
        "sk": "dlho nevetrané",
        "pl": "dawno nie wietrzono",
        "de": "lange nicht gelüftet",
        "hu": "régóta nem volt szellőztetve",
        "it": "non si arieggia da tempo",
        "en": "not aired for a long time",
    },
    "before_leaving": {
        "cs": "než odejdeš",
        "sk": "kým odídeš",
        "pl": "zanim wyjdziesz",
        "de": "bevor du gehst",
        "hu": "mielőtt elmész",
        "it": "prima di uscire",
        "en": "before you leave",
    },
    "cooling": {
        "cs": "venku je chladněji, ochladíš byt",
        "sk": "vonku je chladnejšie, ochladíš byt",
        "pl": "na zewnątrz jest chłodniej, schłodzisz mieszkanie",
        "de": "draußen ist es kühler, die Wohnung kühlt ab",
        "hu": "kint hűvösebb van, lehűtheted a lakást",
        "it": "fuori è più fresco, rinfreschi la casa",
        "en": "free cooling, it is cooler outside",
    },
    "air_dry_keep_short": {
        "cs": "vzduch je suchý, větrej krátce",
        "sk": "vzduch je suchý, vetraj krátko",
        "pl": "powietrze jest suche, wietrz krótko",
        "de": "die Luft ist trocken, kurz lüften",
        "hu": "száraz a levegő, szellőztess röviden",
        "it": "l'aria è secca, arieggia poco",
        "en": "air is dry, keep it short",
    },
    "outside_too_humid": {
        "cs": "venku je vlhčeji, větrání nepomůže",
        "sk": "vonku je vlhkejšie, vetranie nepomôže",
        "pl": "na zewnątrz jest wilgotniej, wietrzenie nie pomoże",
        "de": "draußen ist es feuchter, Lüften hilft nicht",
        "hu": "kint párásabb van, a szellőztetés nem segít",
        "it": "fuori è più umido, arieggiare non serve",
        "en": "outside is more humid, airing won't help",
    },
}

TEXTS: dict[str, dict[str, str]] = {
    "cs": {
        "rec_title": "Čas vyvětrat 🌬️",
        "via": " + nech otevřené dveře: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "Když už větráš: {rooms}",
        "rec_default_why": "výměna vzduchu",
        "outside": "Okna dokořán, venku {t}.",
        "drop": " Teplota by měla klesnout jen asi o {drop}.",
        "close_title": "Zavři okno 🪟",
        "close_body": "{room}: okno je otevřené {open} min (stačilo {rec} min). Venku {t}.",
        "enough_title": "Vyvětráno ✅",
        "enough_body": "{room}: okno je otevřené {open} min, to stačí. Můžeš zavřít.",
        "rain_title": "Prší, zavři okno 🌧️",
        "rain_body": "{room}: okno je otevřené {open} min.",
        "done": "Vyvětráno",
        "snooze": "Odložit 1 h",
        "ai_language": "in Czech",
        "leave_title": "Vyvětrej, než odejdeš 🚪",
        "wait_quiet_hours": "Počká do {time}: noční klid",
        "wait_rain": "Počká do {time}: teď prší",
        "wait_drier": "Počká do {time}: venku bude sušeji ({ah} g/m³)",
        "wait_warmer": "Počká do {time}: venku bude tepleji ({t})",
        "wait_cooler": "Počká do {time}: venku bude chladněji ({t})",
        "next_due": "Potřebuje vyvětrat teď",
        "next_before_leaving": "Než obvykle odejdete",
        "next_stale_air": "Vzduch se vydýchá, dokud je někdo doma",
        "next_humidity": "Přibývá vlhkost ({rate} g/m³ za hodinu)",
        "next_none": "Bez odhadu",
        "hint_co2": "vydýchaný vzduch hlídá CO₂ čidlo",
        "hint_not_learned": "tempo přibývání vlhkosti se teprve učí",
        "hint_slow": "vlhkost přibývá jen pomalu",
        "hint_not_effective": "větrání by teď nevysušilo",
    },
    "sk": {
        "rec_title": "Čas vyvetrať 🌬️",
        "via": " + nechaj otvorené dvere: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "Keď už vetráš: {rooms}",
        "rec_default_why": "výmena vzduchu",
        "outside": "Okná dokorán, vonku {t}.",
        "drop": " Teplota by mala klesnúť len asi o {drop}.",
        "close_title": "Zatvor okno 🪟",
        "close_body": "{room}: okno je otvorené {open} min (stačilo {rec} min). Vonku {t}.",
        "enough_title": "Vyvetrané ✅",
        "enough_body": "{room}: okno je otvorené {open} min, to stačí. Môžeš zatvoriť.",
        "rain_title": "Prší, zatvor okno 🌧️",
        "rain_body": "{room}: okno je otvorené {open} min.",
        "done": "Vyvetrané",
        "snooze": "Odložiť 1 h",
        "ai_language": "in Slovak",
        "leave_title": "Vyvetraj, kým odídeš 🚪",
        "wait_quiet_hours": "Počká do {time}: nočný kľud",
        "wait_rain": "Počká do {time}: teraz prší",
        "wait_drier": "Počká do {time}: vonku bude sušejšie ({ah} g/m³)",
        "wait_warmer": "Počká do {time}: vonku bude teplejšie ({t})",
        "wait_cooler": "Počká do {time}: vonku bude chladnejšie ({t})",
        "next_due": "Potrebuje vyvetrať teraz",
        "next_before_leaving": "Kým zvyčajne odídete",
        "next_stale_air": "Vzduch sa vydýcha, kým je niekto doma",
        "next_humidity": "Pribúda vlhkosť ({rate} g/m³ za hodinu)",
        "next_none": "Bez odhadu",
        "hint_co2": "vydýchaný vzduch stráži CO₂ snímač",
        "hint_not_learned": "tempo pribúdania vlhkosti sa ešte učí",
        "hint_slow": "vlhkosť pribúda len pomaly",
        "hint_not_effective": "vetranie by teraz nevysušilo",
    },
    "pl": {
        "rec_title": "Czas wywietrzyć 🌬️",
        "via": " + zostaw otwarte drzwi: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "Przy okazji: {rooms}",
        "rec_default_why": "wymiana powietrza",
        "outside": "Okna na oścież, na zewnątrz {t}.",
        "drop": " Temperatura powinna spaść tylko o ok. {drop}.",
        "close_title": "Zamknij okno 🪟",
        "close_body": "{room}: okno jest otwarte od {open} min (wystarczyło {rec} min). Na zewnątrz {t}.",
        "enough_title": "Wywietrzone ✅",
        "enough_body": "{room}: okno jest otwarte od {open} min, to wystarczy. Możesz zamknąć.",
        "rain_title": "Pada deszcz, zamknij okno 🌧️",
        "rain_body": "{room}: okno jest otwarte od {open} min.",
        "done": "Zrobione",
        "snooze": "Odłóż o 1 h",
        "ai_language": "in Polish",
        "leave_title": "Wywietrz, zanim wyjdziesz 🚪",
        "wait_quiet_hours": "Poczeka do {time}: cisza nocna",
        "wait_rain": "Poczeka do {time}: teraz pada",
        "wait_drier": "Poczeka do {time}: na zewnątrz będzie suszej ({ah} g/m³)",
        "wait_warmer": "Poczeka do {time}: na zewnątrz będzie cieplej ({t})",
        "wait_cooler": "Poczeka do {time}: na zewnątrz będzie chłodniej ({t})",
        "next_due": "Trzeba przewietrzyć teraz",
        "next_before_leaving": "Zanim zwykle wyjdziecie",
        "next_stale_air": "Powietrze zużywa się, gdy ktoś jest w domu",
        "next_humidity": "Przybywa wilgoci ({rate} g/m³ na godzinę)",
        "next_none": "Brak prognozy",
        "hint_co2": "zużyte powietrze mierzy czujnik CO₂",
        "hint_not_learned": "tempo przybywania wilgoci jeszcze się uczy",
        "hint_slow": "wilgoci przybywa tylko powoli",
        "hint_not_effective": "wietrzenie nie osuszyłoby teraz",
    },
    "de": {
        "rec_title": "Zeit zu lüften 🌬️",
        "via": " + Tür offen lassen: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "Wenn du schon dabei bist: {rooms}",
        "rec_default_why": "Luftaustausch",
        "outside": "Fenster weit öffnen, draußen {t}.",
        "drop": " Die Temperatur sollte nur um etwa {drop} sinken.",
        "close_title": "Fenster schließen 🪟",
        "close_body": "{room}: Das Fenster ist seit {open} min offen (empfohlen {rec} min). Draußen {t}.",
        "enough_title": "Genug gelüftet ✅",
        "enough_body": "{room}: Das Fenster ist seit {open} min offen, das reicht. Du kannst es schließen.",
        "rain_title": "Es regnet, Fenster schließen 🌧️",
        "rain_body": "{room}: Das Fenster ist seit {open} min offen.",
        "done": "Erledigt",
        "snooze": "1 h später",
        "ai_language": "in German",
        "leave_title": "Lüfte, bevor du gehst 🚪",
        "wait_quiet_hours": "Wartet bis {time}: Ruhezeit",
        "wait_rain": "Wartet bis {time}: es regnet gerade",
        "wait_drier": "Wartet bis {time}: draußen wird es trockener ({ah} g/m³)",
        "wait_warmer": "Wartet bis {time}: draußen wird es wärmer ({t})",
        "wait_cooler": "Wartet bis {time}: draußen wird es kühler ({t})",
        "next_due": "Muss jetzt gelüftet werden",
        "next_before_leaving": "Bevor ihr üblicherweise geht",
        "next_stale_air": "Die Luft wird verbraucht, solange jemand zu Hause ist",
        "next_humidity": "Die Feuchte steigt ({rate} g/m³ pro Stunde)",
        "next_none": "Keine Prognose",
        "hint_co2": "verbrauchte Luft misst der CO₂-Sensor",
        "hint_not_learned": "die Feuchtezunahme wird noch gelernt",
        "hint_slow": "die Feuchte steigt nur langsam",
        "hint_not_effective": "Lüften würde jetzt nicht trocknen",
    },
    "hu": {
        "rec_title": "Ideje szellőztetni 🌬️",
        "via": " + hagyd nyitva az ajtót: {rooms}",
        "rec_line": "{room}: {minutes} perc ({why})",
        "also": "Ha már szellőztetsz: {rooms}",
        "rec_default_why": "levegőcsere",
        "outside": "Tárd ki az ablakot, kint {t} van.",
        "drop": " A hőmérséklet várhatóan csak kb. {drop}-kal csökken.",
        "close_title": "Csukd be az ablakot 🪟",
        "close_body": "{room}: az ablak {open} perce van nyitva (elég lett volna {rec} perc). Kint {t} van.",
        "enough_title": "Kiszellőztetve ✅",
        "enough_body": "{room}: az ablak {open} perce van nyitva, ez elég. Becsukhatod.",
        "rain_title": "Esik az eső, csukd be az ablakot 🌧️",
        "rain_body": "{room}: az ablak {open} perce van nyitva.",
        "done": "Kész",
        "snooze": "Halasztás 1 órára",
        "ai_language": "in Hungarian",
        "leave_title": "Szellőztess, mielőtt elmész 🚪",
        "wait_quiet_hours": "Vár {time}-ig: csendes időszak",
        "wait_rain": "Vár {time}-ig: most esik az eső",
        "wait_drier": "Vár {time}-ig: kint szárazabb lesz ({ah} g/m³)",
        "wait_warmer": "Vár {time}-ig: kint melegebb lesz ({t})",
        "wait_cooler": "Vár {time}-ig: kint hűvösebb lesz ({t})",
        "next_due": "Most kell szellőztetni",
        "next_before_leaving": "Mielőtt szokás szerint elmentek",
        "next_stale_air": "A levegő elhasználódik, amíg valaki otthon van",
        "next_humidity": "Nő a páratartalom ({rate} g/m³ óránként)",
        "next_none": "Nincs előrejelzés",
        "hint_co2": "az elhasznált levegőt a CO₂-érzékelő méri",
        "hint_not_learned": "a páranövekedés üteme még tanulás alatt",
        "hint_slow": "a pára csak lassan nő",
        "hint_not_effective": "a szellőztetés most nem szárítana",
    },
    "it": {
        "rec_title": "È ora di arieggiare 🌬️",
        "via": " + lascia la porta aperta: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "Già che ci sei: {rooms}",
        "rec_default_why": "ricambio d'aria",
        "outside": "Finestre spalancate, fuori {t}.",
        "drop": " La temperatura dovrebbe scendere solo di circa {drop}.",
        "close_title": "Chiudi la finestra 🪟",
        "close_body": "{room}: la finestra è aperta da {open} min (ne bastavano {rec}). Fuori {t}.",
        "enough_title": "Arieggiato ✅",
        "enough_body": "{room}: la finestra è aperta da {open} min, basta così. Puoi chiuderla.",
        "rain_title": "Piove, chiudi la finestra 🌧️",
        "rain_body": "{room}: la finestra è aperta da {open} min.",
        "done": "Fatto",
        "snooze": "Rimanda di 1 h",
        "ai_language": "in Italian",
        "leave_title": "Arieggia prima di uscire 🚪",
        "wait_quiet_hours": "Attende fino alle {time}: ore di silenzio",
        "wait_rain": "Attende fino alle {time}: ora piove",
        "wait_drier": "Attende fino alle {time}: fuori sarà più secco ({ah} g/m³)",
        "wait_warmer": "Attende fino alle {time}: fuori sarà più caldo ({t})",
        "wait_cooler": "Attende fino alle {time}: fuori sarà più fresco ({t})",
        "next_due": "Va aerata ora",
        "next_before_leaving": "Prima della solita uscita",
        "next_stale_air": "L'aria si consuma finché qualcuno è in casa",
        "next_humidity": "L'umidità aumenta ({rate} g/m³ all'ora)",
        "next_none": "Nessuna previsione",
        "hint_co2": "l'aria viziata la misura il sensore di CO₂",
        "hint_not_learned": "il ritmo dell'umidità è ancora in apprendimento",
        "hint_slow": "l'umidità aumenta solo lentamente",
        "hint_not_effective": "aerare ora non asciugherebbe",
    },
    "en": {
        "rec_title": "Time to air out 🌬️",
        "via": " + keep the door open: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "While you're at it: {rooms}",
        "rec_default_why": "fresh air",
        "outside": "Windows wide open, outside {t}.",
        "drop": " Expected temperature drop about {drop}.",
        "close_title": "Close the window 🪟",
        "close_body": "{room}: window open for {open} min (recommended {rec} min). Outside {t}.",
        "enough_title": "Aired enough ✅",
        "enough_body": "{room}: the window has been open for {open} min, that's enough. You can close it.",
        "rain_title": "It's raining, close the window 🌧️",
        "rain_body": "{room}: window open for {open} min.",
        "done": "Done",
        "snooze": "Snooze 1 h",
        "ai_language": "in English",
        "leave_title": "Air out before you leave 🚪",
        "wait_quiet_hours": "Waits until {time}: quiet hours",
        "wait_rain": "Waits until {time}: raining now",
        "wait_drier": "Waits until {time}: drier outside then ({ah} g/m³)",
        "wait_warmer": "Waits until {time}: warmer outside then ({t})",
        "wait_cooler": "Waits until {time}: cooler outside then ({t})",
        "next_due": "Needs airing now",
        "next_before_leaving": "Before you usually leave",
        "next_stale_air": "Stale air builds up while someone is home",
        "next_humidity": "Humidity builds up ({rate} g/m³ per hour)",
        "next_none": "No forecast",
        "hint_co2": "stale air is measured by the CO₂ sensor",
        "hint_not_learned": "the moisture rate is still being learned",
        "hint_slow": "humidity builds up only slowly",
        "hint_not_effective": "airing would not dry the room now",
    },
}


def normalize_language(lang: str | None) -> str:
    """Map a HA language code (e.g. 'de-CH') to a supported notification language."""
    code = (lang or "en").split("-")[0].split("_")[0].lower()
    return code if code in LANGUAGES else "en"


def text(lang: str, key: str) -> str:
    return TEXTS.get(lang, TEXTS["en"])[key]


def reason_text(reason: str, lang: str) -> str:
    return REASONS.get(reason, {}).get(lang) or REASONS.get(reason, {}).get("en", reason)


def _fmt(value: Any, digits: int = 0) -> str:
    if value is None:
        return "?"
    return f"{value:.{digits}f}".replace("-", "−")


CELSIUS = "°C"
FAHRENHEIT = "°F"


def format_temperature(celsius: float | None, unit: str = CELSIUS) -> str:
    """A temperature (°C inside the integration) in the unit of Home Assistant, e.g. "−2.0 °C" or "28.4 °F"."""
    if celsius is None:
        return "?"
    value = celsius * 1.8 + 32 if unit == FAHRENHEIT else celsius
    return f"{_fmt(value, 1)} {unit}"


def format_temperature_change(celsius: float | None, unit: str = CELSIUS, signed: bool = False) -> str:
    """A difference of temperatures: 2 °C is 3.6 °F (not 35.6 °F)."""
    if celsius is None:
        return "?"
    value = celsius * 1.8 if unit == FAHRENHEIT else celsius
    sign = "+" if signed and value > 0 else ""
    return f"{sign}{_fmt(value, 1)} {unit}"


def build_recommendation_message(
    rooms: list[dict[str, Any]],
    t_out: float | None,
    lang: str,
    also: list[dict[str, Any]] | None = None,
    unit: str = CELSIUS,
) -> tuple[str, str]:
    """One line per room (most needed first, as the caller orders them), then rooms just
    below the threshold on one "while you're at it" line, then the outdoor temperature."""
    t = TEXTS.get(lang, TEXTS["en"])
    lines = [
        t["rec_line"].format(
            room=r["room"],
            minutes=r["duration_min"],
            why=", ".join(r["reasons_text"]) or t["rec_default_why"],
        )
        + (t["via"].format(rooms=", ".join(r["via_rooms"])) if r.get("via_rooms") else "")
        for r in rooms
    ]
    if also:
        lines.append(t["also"].format(rooms=", ".join(f"{r['room']} {r['duration_min']} min" for r in also)))
    footer = t["outside"].format(t=format_temperature(t_out, unit))
    heated = [r for r in rooms + (also or []) if r["heating"]]
    if heated:
        footer += t["drop"].format(
            drop=format_temperature_change(max(r["expected_temp_drop"] for r in heated), unit)
        )
    # only rooms to air before the usual departure: "Air out before you leave"
    leaving = bool(rooms) and all(r.get("before_leaving") for r in rooms)
    return t["leave_title" if leaving else "rec_title"], "\n".join(lines) + "\n" + footer


def build_wait_text(
    reason: str | None,
    until: str,
    lang: str,
    ah_change: float | None = None,
    t_change: float | None = None,
    unit: str = CELSIUS,
) -> str | None:
    """Why an airing waits, e.g. "Waits until 14:00: drier outside then (−1.4 g/m³)".

    `until` is the local time already formatted (HH:MM)."""
    t = TEXTS.get(lang, TEXTS["en"])
    template = t.get(f"wait_{reason}")
    if template is None:
        return None
    return template.format(
        time=until, ah=_fmt(ah_change, 1), t=format_temperature_change(t_change, unit, signed=True)
    )


def build_next_text(main: str, lang: str, hints: list[str] | None = None, rate: float | None = None) -> str:
    """Why *Next airing* says what it says, e.g. "Stale air builds up while someone is home (the moisture
    rate is still being learned)". `main` is a next_* key, `hints` are hint_* keys."""
    t = TEXTS.get(lang, TEXTS["en"])
    line = t[f"next_{main}"].format(rate=_fmt(rate, 2))
    if hints:
        line += " (" + "; ".join(t[f"hint_{h}"] for h in hints) + ")"
    return line


def build_close_message(
    room: dict[str, Any], t_out: float | None, lang: str, unit: str = CELSIUS
) -> tuple[str, str]:
    t = TEXTS.get(lang, TEXTS["en"])
    return t["close_title"], t["close_body"].format(
        room=room["room"],
        open=room["open_minutes"],
        rec=room["recommended_minutes"],
        t=format_temperature(t_out, unit),
    )


def build_rain_message(room: dict[str, Any], lang: str) -> tuple[str, str]:
    t = TEXTS.get(lang, TEXTS["en"])
    return t["rain_title"], t["rain_body"].format(room=room["room"], open=room["open_minutes"])


def build_aired_enough_message(room: dict[str, Any], t_out: float | None, lang: str) -> tuple[str, str]:
    t = TEXTS.get(lang, TEXTS["en"])
    return t["enough_title"], t["enough_body"].format(room=room["room"], open=room["open_minutes"])
