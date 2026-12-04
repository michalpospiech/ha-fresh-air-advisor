"""Consistency of the translations and the notification texts.

These checks catch the usual mistakes of a translation pull request: a missing or
extra key, an empty text, a translated placeholder ({room} -> {místnost}) that would
break a notification only on the user's phone, or a README that is not linked.
"""

from __future__ import annotations

import json
import re
import string
from pathlib import Path

import pytest

from custom_components.fresh_air_advisor.messages import LANGUAGES, REASONS, TEXTS

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT / "custom_components" / "fresh_air_advisor"
STRINGS = json.loads((INTEGRATION / "strings.json").read_text(encoding="utf-8"))
TRANSLATIONS = sorted((INTEGRATION / "translations").glob("*.json"))


def _flatten(data: object, prefix: str = "") -> dict[str, str]:
    if isinstance(data, dict):
        out: dict[str, str] = {}
        for key, value in data.items():
            out |= _flatten(value, f"{prefix}/{key}" if prefix else str(key))
        return out
    assert isinstance(data, str), f"{prefix}: expected text, got {type(data).__name__}"
    return {prefix: data}


def _placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def test_english_translation_is_a_copy_of_strings() -> None:
    en = json.loads((INTEGRATION / "translations" / "en.json").read_text(encoding="utf-8"))
    assert en == STRINGS, "translations/en.json must be an exact copy of strings.json"


@pytest.mark.parametrize("path", TRANSLATIONS, ids=lambda p: p.name)
def test_translation_has_the_same_keys_and_no_empty_text(path: Path) -> None:
    source = _flatten(STRINGS)
    translated = _flatten(json.loads(path.read_text(encoding="utf-8")))
    assert set(translated) - set(source) == set(), "keys that are not in strings.json"
    assert set(source) - set(translated) == set(), "keys missing from the translation"
    assert [key for key, value in translated.items() if not value.strip()] == []


@pytest.mark.parametrize("path", TRANSLATIONS, ids=lambda p: p.name)
def test_translation_keeps_placeholders(path: Path) -> None:
    source = _flatten(STRINGS)
    translated = _flatten(json.loads(path.read_text(encoding="utf-8")))
    wrong = {
        key: (_placeholders(source[key]), _placeholders(value))
        for key, value in translated.items()
        if _placeholders(source[key]) != _placeholders(value)
    }
    assert wrong == {}


def test_every_notification_language_has_a_translation_file() -> None:
    files = {p.stem for p in TRANSLATIONS}
    assert set(LANGUAGES) <= files, "a language in messages.LANGUAGES has no translations/<lang>.json"
    assert files <= set(LANGUAGES), "a translations/<lang>.json has no notification texts in messages.py"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_notification_texts_are_complete(lang: str) -> None:
    assert set(TEXTS[lang]) == set(TEXTS["en"]), f"TEXTS[{lang!r}] has different keys than English"
    for key, value in TEXTS[lang].items():
        assert value.strip(), f"TEXTS[{lang!r}][{key!r}] is empty"
        assert _placeholders(value) == _placeholders(TEXTS["en"][key]), (
            f"TEXTS[{lang!r}][{key!r}]: placeholders {_placeholders(value)} "
            f"differ from English {_placeholders(TEXTS['en'][key])}"
        )
    for reason, texts in REASONS.items():
        assert texts.get(lang, "").strip(), f"REASONS[{reason!r}] has no {lang!r} text"


def test_no_unknown_languages_in_texts() -> None:
    assert set(TEXTS) == set(LANGUAGES)
    for reason, texts in REASONS.items():
        assert set(texts) == set(LANGUAGES), f"REASONS[{reason!r}] languages differ from LANGUAGES"


READMES = sorted(ROOT.glob("README*.md"))


@pytest.mark.parametrize("path", READMES, ids=lambda p: p.name)
def test_every_readme_links_all_languages(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    line = next((ln for ln in text.splitlines() if ln.startswith("🇬🇧")), None)
    assert line is not None, "the language line (starting with 🇬🇧) is missing"
    linked = set(re.findall(r"\((README(?:\.[a-z]{2})?\.md)\)", line))
    others = {p.name for p in READMES} - {path.name}
    assert linked == others, f"the language line should link {sorted(others)}"
