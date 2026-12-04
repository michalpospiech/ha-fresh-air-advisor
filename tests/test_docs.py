"""The documentation: every link and anchor works, and English and Czech stay in step."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PAGES = sorted([*DOCS.glob("*/*.md"), *ROOT.glob("README*.md"), ROOT / "CHANGELOG.md"])
LINK = re.compile(r"\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#{1,6} (.+)$", re.MULTILINE)
FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)


def _slug(heading: str) -> str:
    """GitHub's anchor for a heading."""
    heading = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return heading.replace(" ", "-")


def _anchors(path: Path) -> set[str]:
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    return {_slug(h) for h in HEADING.findall(text)}


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_links_and_anchors_exist(page: Path) -> None:
    text = FENCE.sub("", page.read_text(encoding="utf-8"))
    broken = []
    for link in LINK.findall(text):
        if link.startswith(("http://", "https://", "mailto:")):
            continue
        path, _, anchor = link.partition("#")
        target = (page.parent / path).resolve() if path else page
        if not target.exists():
            broken.append(f"{link} (missing file)")
        elif anchor and target.suffix == ".md" and anchor not in _anchors(target):
            broken.append(f"{link} (missing heading)")
    assert broken == []


def test_english_and_czech_have_the_same_chapters() -> None:
    en = {p.name for p in (DOCS / "en").glob("*.md")}
    cs = {p.name for p in (DOCS / "cs").glob("*.md")}
    assert en == cs, "docs/en and docs/cs must have the same files"


@pytest.mark.parametrize("name", sorted(p.name for p in (DOCS / "en").glob("*.md")))
def test_english_and_czech_have_the_same_structure(name: str) -> None:
    def levels(path: Path) -> list[int]:
        text = FENCE.sub("", path.read_text(encoding="utf-8"))
        return [len(m.group(1)) for m in re.finditer(r"^(#{1,6}) ", text, flags=re.MULTILINE)]

    assert levels(DOCS / "en" / name) == levels(DOCS / "cs" / name), (
        f"{name}: the headings of the English and Czech version differ - update both languages"
    )


def test_every_chapter_is_in_the_contents() -> None:
    for lang in ("en", "cs"):
        contents = (DOCS / lang / "README.md").read_text(encoding="utf-8")
        missing = [
            p.name
            for p in (DOCS / lang).glob("*.md")
            if p.name != "README.md" and f"]({p.name})" not in contents
        ]
        assert missing == [], f"docs/{lang}/README.md does not link {missing}"
