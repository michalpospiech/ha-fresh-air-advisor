# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

`fresh_air_advisor` is a Home Assistant custom integration distributed through the Home Assistant Marketplace (built into HA 2026.11+, successor of HACS; same `hacs.json` and catalog `hacs/default`) from `michalpospiech/ha-fresh-air-advisor`. It advises when, where and how long to air out rooms. No external requirements; minimum HA version is in `hacs.json`.

## Checks

```bash
pip install -r requirements_test.txt ruff      # a ready venv is in .venv/
ruff check custom_components tests .github/scripts --select E,F,W,I,B,UP --ignore E501
ruff format --check custom_components tests .github/scripts
pytest                                          # asyncio_mode = auto (pyproject.toml)
pytest tests/test_physics.py                    # one file
pytest tests/test_integration.py::test_ai_text  # one test
```

CI (`.github/workflows/ci.yml`) also runs hassfest and the HACS action without `ignore` (the catalog requires both to pass). Ruff config in `pyproject.toml` mirrors CI (py313, line length 110).

## Architecture

Code lives in `custom_components/fresh_air_advisor/`. The layers, from pure to HA-bound:

- `physics.py` - pure model (absolute humidity, surface RH / mould risk, need score, duration, time-constant fit). `evaluate(RoomInput, Settings) -> Advice` is the core decision. No HA imports.
- `learning.py` - per-room runtime state `RoomRuntime` (window sessions, learned time constants τₕ/τₜ, moisture rate, daily counters, airing detection without window sensors), serialized with `as_dict`/`from_dict`. No HA imports.
- `messages.py` - built-in (non-AI) notification texts for all languages (`LANGUAGES`), separate from HA translations.
- `coordinator.py` - `VentilationCoordinator` (`entry.runtime_data`): reads states every 60 s and on window changes, feeds `RoomRuntime` + `physics.evaluate` per room, persists runtime in `.storage/fresh_air_advisor.<entry_id>` (delayed save), sends notifications (persons at home → their `mobile_app` notify services, extra notify services, fallback persistent notification), fires `fresh_air_advisor_*` events, handles `mobile_app_notification_action` (Done / Snooze), optional AI text via `ai_task.generate_data`.
- `__init__.py` - services (`snooze`, `mark_ventilated`, `reset_learning`, `evaluate`) resolve targeted entities to rooms via the entity registry's `config_subentry_id`; a whole-house entity targets every room. Any options or subentry change reloads the entry.
- `entity.py` - `AdvisorEntity` (whole house) and `RoomEntity` (per room) base classes for the platform files.

Config model:

- Global settings live in the entry **options**; `coordinator.opts` merges `DEFAULTS` + data + options. The options form uses sections; `_flatten()` in `config_flow.py` stores them flat.
- Rooms are **config subentries** (`room`); entities of a room are added with `config_subentry_id`, runtime state is keyed by subentry id. A room can override the global people (`room_persons`), which decides who gets its notifications.
- Keep old options working when renaming or replacing one (e.g. `notify_types` falls back to the pre-0.4 close-reminder switch).

Tests: `test_physics.py` and `test_learning.py` are plain unit tests; `test_integration.py` runs against a real HA core (`pytest-homeassistant-custom-component`) with a `MockConfigEntry` carrying room subentries, fake sensor states and `async_mock_service` for notify.

## Texts and docs

- `strings.json` is the source; `translations/en.json` is a copy of it, the other `translations/*.json` (cs, sk, pl, de, hu, it) are translations - change all of them together. Notification texts in `messages.py` must cover the same languages.
- **Detailed documentation** lives in `docs/en/` (English, the default) and `docs/cs/` (Czech), with the same files in both: `README.md` (contents), `getting-started.md`, `configuration.md`, `how-it-works.md`, `learning.md`, `notifications.md`, `entities.md`, `troubleshooting.md`. **Every change of behavior, a setting, an entity, an attribute, a service or an event must update both languages in the same change**, in full detail: numbers, defaults, thresholds and formulas exactly as in the code. Write English first, then Czech, using the UI labels of `translations/cs.json` (e.g. *Noční klid*, *Osoby pro tuto místnost*).
- `README.md` (English, full overview) and short `README.cs.md`, `.sk`, `.pl`, `.de`, `.hu`, `.it` link to each other and to the documentation. Keep them and `CHANGELOG.md` (Keep a Changelog + SemVer, entries under `[Unreleased]`) in sync with behavior changes.
- Brand images: `brand/icon.png` (256 px) and `icon@2x.png` (512 px), shown by HA 2026.3+ and the Marketplace; required by the HACS action `brands` check.

## Releases

The `version` field in `custom_components/fresh_air_advisor/manifest.json` drives releases: after hassfest and tests pass on a push to `master`, CI (`.github/scripts/release.py`) creates a git tag when it is higher than the latest version tag (compared with AwesomeVersion, like HACS/HA), skips when equal, and **fails when lower**. It then builds `fresh_air_advisor.zip` (the integration folder contents) and publishes a GitHub Release titled with the version, whose notes are the matching `## [X.Y.Z]` section of `CHANGELOG.md` (generated notes when missing). Versions with `b`/`rc` (e.g. `0.2.0b1`) become GitHub pre-releases. The Marketplace installs the zip asset (`zip_release` in `hacs.json`) and shows the update in Home Assistant. A release = bump the manifest version + move `[Unreleased]` in `CHANGELOG.md` to `## [X.Y.Z] - YYYY-MM-DD` in the same commit. Tags have no `v` prefix.
