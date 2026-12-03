# CLAUDE.md

`ventilation_advisor` is a Home Assistant custom integration distributed through the Home Assistant Marketplace (built into HA 2026.11+, successor of HACS; same `hacs.json` and catalog `hacs/default`) from `michalpospiech/ha-ventilation-advisor`. It advises when, where and how long to air out rooms. User-facing docs: `README.md` (English, full) and `README.cs.md` (Czech, short); keep them and `CHANGELOG.md` (Keep a Changelog + SemVer) in sync with behavior changes.

## Layout

- `custom_components/ventilation_advisor/physics.py` - pure model (absolute humidity, mould risk, need score, duration). No HA imports.
- `learning.py` - per-room runtime state and online learning (window sessions, time constants, moisture rate, airing detection). No HA imports.
- `coordinator.py` - reads states every 60 s and on window changes, evaluates rooms, persists runtime in `.storage/ventilation_advisor.<entry_id>`, sends notifications (persons at home → their `mobile_app` notify services, extra notify services, fallback persistent notification), optional AI text via `ai_task.generate_data`.
- Rooms are **config subentries** (`room`); entities of a room are added with `config_subentry_id`. Options use form sections; `_flatten()` stores them flat.
- Brand images: `custom_components/ventilation_advisor/brand/icon.png` (256 px) and `icon@2x.png` (512 px), shown by HA 2026.3+ and the Marketplace; required by the HACS action `brands` check.
- `strings.json` is the source; `translations/en.json` is a copy of it, `translations/cs.json` the Czech translation - change all three together.

## Checks

```bash
pip install -r requirements_test.txt ruff
ruff check custom_components tests .github/scripts --select E,F,W,I,B,UP --ignore E501
ruff format --check custom_components tests .github/scripts
pytest
```

CI (`.github/workflows/ci.yml`) also runs hassfest and the HACS action without `ignore` (the catalog requires both to pass).

## Releases

The `version` field in `custom_components/ventilation_advisor/manifest.json` drives releases: after hassfest and tests pass on a push to `master`, CI creates a git tag when it is higher than the latest version tag (compared with AwesomeVersion, like HACS/HA), skips when equal, and **fails when lower**. It then builds `ventilation_advisor.zip` (the integration folder contents) and publishes a GitHub Release titled with the version, whose notes are the matching `## [X.Y.Z]` section of `CHANGELOG.md` (generated notes when missing). Versions with `b`/`rc` (e.g. `0.2.0b1`) become GitHub pre-releases. The Marketplace installs the zip asset (`zip_release` in `hacs.json`) and shows the update in Home Assistant. A release = bump the manifest version + move `[Unreleased]` in `CHANGELOG.md` to `## [X.Y.Z] - YYYY-MM-DD` in the same commit. Tags have no `v` prefix.
