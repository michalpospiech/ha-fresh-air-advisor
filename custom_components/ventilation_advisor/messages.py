"""Built-in (non-AI) notification texts in Czech and English."""

from __future__ import annotations

from typing import Any

REASONS: dict[str, dict[str, str]] = {
    "humidity_high": {"cs": "vysoká vlhkost", "en": "high humidity"},
    "mould_risk": {"cs": "riziko plísně u studených stěn", "en": "mould risk on cold surfaces"},
    "co2_high": {"cs": "vysoké CO₂", "en": "high CO₂"},
    "stale_air": {"cs": "dlouho nevětráno", "en": "not aired for a long time"},
    "cooling": {"cs": "venku je chladněji, ochladíš byt", "en": "free cooling, it is cooler outside"},
    "air_dry_keep_short": {"cs": "vzduch je suchý, větrej krátce", "en": "air is dry, keep it short"},
    "outside_too_humid": {
        "cs": "venku je vlhčeji, větrání nepomůže",
        "en": "outside is more humid, airing won't help",
    },
}


def reason_text(reason: str, lang: str) -> str:
    return REASONS.get(reason, {}).get(lang, reason)


def _fmt(value: Any, digits: int = 0) -> str:
    if value is None:
        return "?"
    return f"{value:.{digits}f}".replace("-", "−")


def build_recommendation_message(
    rooms: list[dict[str, Any]], t_out: float | None, lang: str
) -> tuple[str, str]:
    if lang == "cs":
        title = "Čas vyvětrat 🌬️"
        lines = []
        for r in rooms:
            why = ", ".join(r["reasons_text"]) or "výměna vzduchu"
            lines.append(f"{r['room']}: {r['duration_min']} min dokořán ({why})")
        footer = f"Venku {_fmt(t_out, 1)} °C."
        if any(r["heating"] for r in rooms):
            drop = max(r["expected_temp_drop"] for r in rooms)
            footer += f" Teplota by měla klesnout jen asi o {_fmt(drop, 1)} °C."
        return title, "\n".join(lines) + "\n" + footer

    title = "Time to air out 🌬️"
    lines = []
    for r in rooms:
        why = ", ".join(r["reasons_text"]) or "fresh air"
        lines.append(f"{r['room']}: {r['duration_min']} min wide open ({why})")
    footer = f"Outside {_fmt(t_out, 1)} °C."
    if any(r["heating"] for r in rooms):
        drop = max(r["expected_temp_drop"] for r in rooms)
        footer += f" Expected temperature drop about {_fmt(drop, 1)} °C."
    return title, "\n".join(lines) + "\n" + footer


def build_close_message(room: dict[str, Any], t_out: float | None, lang: str) -> tuple[str, str]:
    if lang == "cs":
        return (
            "Zavři okno 🪟",
            f"{room['room']}: okno je otevřené {room['open_minutes']} min "
            f"(stačilo {room['recommended_minutes']} min). Venku {_fmt(t_out, 1)} °C.",
        )
    return (
        "Close the window 🪟",
        f"{room['room']}: window open for {room['open_minutes']} min "
        f"(recommended {room['recommended_minutes']} min). Outside {_fmt(t_out, 1)} °C.",
    )
