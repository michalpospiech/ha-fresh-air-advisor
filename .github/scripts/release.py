"""Release helper for CI.

  python .github/scripts/release.py check
      Compares the version in manifest.json with the latest release tag and
      writes to $GITHUB_OUTPUT (or prints):
        version=<manifest version>
        release=true|false     version is higher than the latest tag
        prerelease=true|false  version is a beta / release candidate (e.g. 0.2.0b1)
      Exits with an error when the version is lower than the latest tag
      (protection against an accidental downgrade).

  python .github/scripts/release.py notes <version>
      Prints the "## [<version>]" section of CHANGELOG.md (without its heading).

Versions are compared the same way HACS and Home Assistant compare them
(AwesomeVersion), so what CI calls "newer" is what HA offers as an update.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from awesomeversion import AwesomeVersion, AwesomeVersionStrategy

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "custom_components" / "ventilation_advisor" / "manifest.json"
CHANGELOG = ROOT / "CHANGELOG.md"
STRATEGIES = [AwesomeVersionStrategy.SEMVER, AwesomeVersionStrategy.PEP440]


def _tags() -> list[AwesomeVersion]:
    out = subprocess.run(["git", "tag", "--list"], capture_output=True, text=True, check=True, cwd=ROOT)
    tags = []
    for tag in out.stdout.split():
        try:
            tags.append(AwesomeVersion(tag, ensure_strategy=STRATEGIES))
        except Exception:  # noqa: BLE001 - ignore tags that are not versions
            continue
    return tags


def _output(**values: str) -> None:
    lines = "".join(f"{key}={value}\n" for key, value in values.items())
    if path := os.environ.get("GITHUB_OUTPUT"):
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(lines)
    print(lines, end="")


def check() -> int:
    raw = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    try:
        version = AwesomeVersion(raw, ensure_strategy=STRATEGIES)
    except Exception as err:  # noqa: BLE001
        print(f"::error::manifest.json version {raw!r} is not a valid version: {err}")
        return 1
    prerelease = "true" if (version.beta or version.release_candidate or version.alpha) else "false"
    tags = _tags()
    if raw in {str(t) for t in tags}:
        print(f"Tag {raw} already exists - nothing to release.")
        _output(version=raw, release="false", prerelease=prerelease)
        return 0
    latest = max(tags) if tags else None
    if latest is not None and version < latest:
        print(
            f"::error::manifest.json version ({raw}) is lower than the latest tag ({latest}). "
            "This looks like an accidental downgrade."
        )
        return 1
    print(f"manifest.json version: {raw}, latest tag: {latest or '-'} -> release")
    _output(version=raw, release="true", prerelease=prerelease)
    return 0


def notes(version: str) -> int:
    if not CHANGELOG.exists():
        return 0
    lines = CHANGELOG.read_text(encoding="utf-8").splitlines()
    found, section = False, []
    for line in lines:
        if line.startswith(f"## [{version}]"):
            found = True
            continue
        if found and line.startswith("## ["):
            break
        if found:
            section.append(line)
    print("\n".join(section).strip())
    return 0


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "check"
    if command == "check":
        sys.exit(check())
    if command == "notes" and len(sys.argv) == 3:
        sys.exit(notes(sys.argv[2]))
    print(__doc__)
    sys.exit(2)
