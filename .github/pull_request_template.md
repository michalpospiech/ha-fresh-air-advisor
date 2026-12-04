<!-- Thank you for the pull request! A short description is enough - what changes and why. -->

## What and why



## Checklist

- [ ] Tests pass locally (`pytest`) and ruff is happy (see *Development* in README.md)
- [ ] `CHANGELOG.md` has a line under `## [Unreleased]` (or the change is invisible to users - then the maintainer adds the `skip-changelog` label)
- [ ] A new or changed text is in `strings.json`, `translations/en.json` (a copy of it) and every other `translations/*.json`; notification texts in `messages.py` for every language
- [ ] A change of behaviour is described in the documentation - `docs/en` and `docs/cs` (the Czech part can be left to the maintainer)
- [ ] A change of the model (`physics.py`, `learning.py`) is intended - updated snapshot reviewed (`pytest tests/test_model_snapshot.py --snapshot-update`)

<!-- Translation only? Then just the translations/<language>.json file (and messages.py) is enough. -->