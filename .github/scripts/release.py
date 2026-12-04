"""Release helper for CI.

  python .github/scripts/release.py check
      Compares the version in manifest.json with the latest release tag and
      writes to $GITHUB_OUTPUT (or prints):
        version=<manifest version>
        release=true|false     version is higher than the latest tag
        prerelease=true|false  version is a beta / release candidate (e.g. 0.2.0b1)
        latest=true|false      a stable version higher than every stable release ("Latest" on GitHub)
      Exits with an error when the version is lower than the latest tag
      (protection against an accidental downgrade). On a maintenance branch release/X.Y
      ($GITHUB_REF_NAME) only the tags X.Y.* count and the version must be X.Y.*, so a fix
      like 0.5.1 can come out after 0.6.0b1.

  python .github/scripts/release.py notes <version>
      Prints the "## [<version>]" section of CHANGELOG.md (without its heading).

  python .github/scripts/release.py pr <base-ref>
      Pull request check against the target branch:
        - a change in custom_components/ needs a CHANGELOG.md entry
          (skipped when $PR_LABELS contains "skip-changelog"),
        - without a version bump the entry belongs under "## [Unreleased]",
        - a version bump must be higher than the latest tag and CHANGELOG.md must
          have a "## [X.Y.Z] - YYYY-MM-DD" section for it.
      So a mistake in a release is caught before merging, not after it.

Versions are compared the same way HACS and Home Assistant compare them
(AwesomeVersion), so what CI calls "newer" is what HA offers as an update.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from awesomeversion import AwesomeVersion, AwesomeVersionStrategy

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "custom_components" / "fresh_air_advisor" / "manifest.json"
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


def _line() -> str | None:
    """ "0.5" on a maintenance branch release/0.5, None on master."""
    ref = os.environ.get("GITHUB_REF_NAME", "")
    return ref.removeprefix("release/") if ref.startswith("release/") else None


def _is_prerelease(version: AwesomeVersion) -> bool:
    return bool(version.beta or version.release_candidate or version.alpha)


def check() -> int:
    raw = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    try:
        version = AwesomeVersion(raw, ensure_strategy=STRATEGIES)
    except Exception as err:  # noqa: BLE001
        print(f"::error::manifest.json version {raw!r} is not a valid version: {err}")
        return 1
    prerelease = "true" if _is_prerelease(version) else "false"
    tags = _tags()
    if raw in {str(t) for t in tags}:
        print(f"Tag {raw} already exists - nothing to release.")
        _output(version=raw, release="false", prerelease=prerelease, latest="false")
        return 0
    line = _line()
    if line is not None:
        # a maintenance branch: only its own MAJOR.MINOR line counts (0.5.1 after 0.6.0b1 is fine)
        if f"{version.major}.{version.minor}" != line:
            print(f"::error::manifest.json version {raw} does not belong to the branch release/{line}.")
            return 1
        tags = [t for t in tags if f"{t.major}.{t.minor}" == line]
    latest = max(tags) if tags else None
    if latest is not None and version < latest:
        print(
            f"::error::manifest.json version ({raw}) is lower than the latest tag ({latest}). "
            "This looks like an accidental downgrade."
        )
        return 1
    # "Latest" on GitHub: a stable release higher than every stable release so far
    stable = [t for t in _tags() if not _is_prerelease(t)]
    newest = "true" if not _is_prerelease(version) and all(version > t for t in stable) else "false"
    print(f"manifest.json version: {raw}, latest tag: {latest or '-'} -> release (latest: {newest})")
    _output(version=raw, release="true", prerelease=prerelease, latest=newest)
    return 0


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True, cwd=ROOT).stdout


def _section(text: str, heading: str) -> str | None:
    """Body of the CHANGELOG section whose heading starts with `heading`, or None."""
    match = re.search(
        rf"^{re.escape(heading)}[^\n]*\n(.*?)(?=^## \[|\Z)", text, flags=re.MULTILINE | re.DOTALL
    )
    return match.group(1).strip() if match else None


def pr(base: str) -> int:
    merge_base = _git("merge-base", base, "HEAD").strip()
    changed = _git("diff", "--name-only", merge_base, "HEAD").split()
    labels = {label.strip() for label in os.environ.get("PR_LABELS", "").split(",") if label.strip()}
    manifest_path = MANIFEST.relative_to(ROOT).as_posix()
    raw = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    old = json.loads(_git("show", f"{merge_base}:{manifest_path}"))["version"]
    changelog = CHANGELOG.read_text(encoding="utf-8")
    errors: list[str] = []

    code_changed = [path for path in changed if path.startswith("custom_components/")]
    if code_changed and "CHANGELOG.md" not in changed:
        if "skip-changelog" in labels:
            print("CHANGELOG.md not changed - allowed by the skip-changelog label.")
        else:
            errors.append(
                "custom_components/ changed but CHANGELOG.md did not. Add a line under "
                "'## [Unreleased]' (or add the 'skip-changelog' label for a change users do not notice)."
            )

    if raw == old:
        print(f"Version unchanged ({raw}).")
        if "CHANGELOG.md" in changed and not _section(changelog, "## [Unreleased]"):
            errors.append(
                "CHANGELOG.md changed but '## [Unreleased]' is empty or missing - without a version "
                "bump in manifest.json new entries belong there."
            )
    else:
        print(f"Version bump: {old} -> {raw}")
        if raw in {str(tag) for tag in _tags()}:
            errors.append(f"Tag {raw} already exists - choose a higher version.")
        elif check() != 0:
            errors.append(f"manifest.json version {raw} cannot be released (see above).")
        if not re.search(rf"^## \[{re.escape(raw)}\] - \d{{4}}-\d{{2}}-\d{{2}}\s*$", changelog, re.MULTILINE):
            errors.append(f"CHANGELOG.md has no '## [{raw}] - YYYY-MM-DD' section for the new version.")
        elif not _section(changelog, f"## [{raw}]"):
            errors.append(f"The CHANGELOG.md section for {raw} is empty.")

    for error in errors:
        print(f"::error::{error}")
    if not errors:
        print("Version and CHANGELOG OK.")
    return 1 if errors else 0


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
    if command == "pr" and len(sys.argv) == 3:
        sys.exit(pr(sys.argv[2]))
    print(__doc__)
    sys.exit(2)
