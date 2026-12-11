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
        "outside": "Okna dokořán, venku {t} °C.",
        "drop": " Teplota by měla klesnout jen asi o {drop} °C.",
        "close_title": "Zavři okno 🪟",
        "close_body": "{room}: okno je otevřené {open} min (stačilo {rec} min). Venku {t} °C.",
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
        "wait_warmer": "Počká do {time}: venku bude tepleji ({t} °C)",
        "wait_cooler": "Počká do {time}: venku bude chladněji ({t} °C)",
    },
    "sk": {
        "rec_title": "Čas vyvetrať 🌬️",
        "via": " + nechaj otvorené dvere: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "Keď už vetráš: {rooms}",
        "rec_default_why": "výmena vzduchu",
        "outside": "Okná dokorán, vonku {t} °C.",
        "drop": " Teplota by mala klesnúť len asi o {drop} °C.",
        "close_title": "Zatvor okno 🪟",
        "close_body": "{room}: okno je otvorené {open} min (stačilo {rec} min). Vonku {t} °C.",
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
        "wait_warmer": "Počká do {time}: vonku bude teplejšie ({t} °C)",
        "wait_cooler": "Počká do {time}: vonku bude chladnejšie ({t} °C)",
    },
    "pl": {
        "rec_title": "Czas wywietrzyć 🌬️",
        "via": " + zostaw otwarte drzwi: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "Przy okazji: {rooms}",
        "rec_default_why": "wymiana powietrza",
        "outside": "Okna na oścież, na zewnątrz {t} °C.",
        "drop": " Temperatura powinna spaść tylko o ok. {drop} °C.",
        "close_title": "Zamknij okno 🪟",
        "close_body": "{room}: okno jest otwarte od {open} min (wystarczyło {rec} min). Na zewnątrz {t} °C.",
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
        "wait_warmer": "Poczeka do {time}: na zewnątrz będzie cieplej ({t} °C)",
        "wait_cooler": "Poczeka do {time}: na zewnątrz będzie chłodniej ({t} °C)",
    },
    "de": {
        "rec_title": "Zeit zu lüften 🌬️",
        "via": " + Tür offen lassen: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "Wenn du schon dabei bist: {rooms}",
        "rec_default_why": "Luftaustausch",
        "outside": "Fenster weit öffnen, draußen {t} °C.",
        "drop": " Die Temperatur sollte nur um etwa {drop} °C sinken.",
        "close_title": "Fenster schließen 🪟",
        "close_body": "{room}: Das Fenster ist seit {open} min offen (empfohlen {rec} min). Draußen {t} °C.",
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
        "wait_warmer": "Wartet bis {time}: draußen wird es wärmer ({t} °C)",
        "wait_cooler": "Wartet bis {time}: draußen wird es kühler ({t} °C)",
    },
    "hu": {
        "rec_title": "Ideje szellőztetni 🌬️",
        "via": " + hagyd nyitva az ajtót: {rooms}",
        "rec_line": "{room}: {minutes} perc ({why})",
        "also": "Ha már szellőztetsz: {rooms}",
        "rec_default_why": "levegőcsere",
        "outside": "Tárd ki az ablakot, kint {t} °C van.",
        "drop": " A hőmérséklet várhatóan csak kb. {drop} °C-kal csökken.",
        "close_title": "Csukd be az ablakot 🪟",
        "close_body": "{room}: az ablak {open} perce van nyitva (elég lett volna {rec} perc). Kint {t} °C van.",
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
        "wait_warmer": "Vár {time}-ig: kint melegebb lesz ({t} °C)",
        "wait_cooler": "Vár {time}-ig: kint hűvösebb lesz ({t} °C)",
    },
    "it": {
        "rec_title": "È ora di arieggiare 🌬️",
        "via": " + lascia la porta aperta: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "Già che ci sei: {rooms}",
        "rec_default_why": "ricambio d'aria",
        "outside": "Finestre spalancate, fuori {t} °C.",
        "drop": " La temperatura dovrebbe scendere solo di circa {drop} °C.",
        "close_title": "Chiudi la finestra 🪟",
        "close_body": "{room}: la finestra è aperta da {open} min (ne bastavano {rec}). Fuori {t} °C.",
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
        "wait_warmer": "Attende fino alle {time}: fuori sarà più caldo ({t} °C)",
        "wait_cooler": "Attende fino alle {time}: fuori sarà più fresco ({t} °C)",
    },
    "en": {
        "rec_title": "Time to air out 🌬️",
        "via": " + keep the door open: {rooms}",
        "rec_line": "{room}: {minutes} min ({why})",
        "also": "While you're at it: {rooms}",
        "rec_default_why": "fresh air",
        "outside": "Windows wide open, outside {t} °C.",
        "drop": " Expected temperature drop about {drop} °C.",
        "close_title": "Close the window 🪟",
        "close_body": "{room}: window open for {open} min (recommended {rec} min). Outside {t} °C.",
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
        "wait_warmer": "Waits until {time}: warmer outside then ({t} °C)",
        "wait_cooler": "Waits until {time}: cooler outside then ({t} °C)",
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


def build_recommendation_message(
    rooms: list[dict[str, Any]],
    t_out: float | None,
    lang: str,
    also: list[dict[str, Any]] | None = None,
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
    footer = t["outside"].format(t=_fmt(t_out, 1))
    heated = [r for r in rooms + (also or []) if r["heating"]]
    if heated:
        footer += t["drop"].format(drop=_fmt(max(r["expected_temp_drop"] for r in heated), 1))
    # only rooms to air before the usual departure: "Air out before you leave"
    leaving = bool(rooms) and all(r.get("before_leaving") for r in rooms)
    return t["leave_title" if leaving else "rec_title"], "\n".join(lines) + "\n" + footer


def build_wait_text(
    reason: str | None,
    until: str,
    lang: str,
    ah_change: float | None = None,
    t_change: float | None = None,
) -> str | None:
    """Why an airing waits, e.g. "Waits until 14:00: drier outside then (−1.4 g/m³)".

    `until` is the local time already formatted (HH:MM)."""
    t = TEXTS.get(lang, TEXTS["en"])
    template = t.get(f"wait_{reason}")
    if template is None:
        return None
    signed = None if t_change is None else ("+" if t_change > 0 else "") + _fmt(t_change, 1)
    return template.format(time=until, ah=_fmt(ah_change, 1), t=signed or "?")


def build_close_message(room: dict[str, Any], t_out: float | None, lang: str) -> tuple[str, str]:
    t = TEXTS.get(lang, TEXTS["en"])
    return t["close_title"], t["close_body"].format(
        room=room["room"], open=room["open_minutes"], rec=room["recommended_minutes"], t=_fmt(t_out, 1)
    )


def build_rain_message(room: dict[str, Any], lang: str) -> tuple[str, str]:
    t = TEXTS.get(lang, TEXTS["en"])
    return t["rain_title"], t["rain_body"].format(room=room["room"], open=room["open_minutes"])


def build_aired_enough_message(room: dict[str, Any], t_out: float | None, lang: str) -> tuple[str, str]:
    t = TEXTS.get(lang, TEXTS["en"])
    return t["enough_title"], t["enough_body"].format(room=room["room"], open=room["open_minutes"])
