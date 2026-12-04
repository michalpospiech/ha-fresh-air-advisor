"""Write the mutation test result to the GitHub job summary.

  python .github/scripts/mutation_summary.py <minimum score in %>

Run after `mutmut run`. Lists every surviving mutant with its diff and fails when the
share of killed mutants is lower than the minimum.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def _mutmut(*args: str) -> str:
    return subprocess.run(["mutmut", *args], capture_output=True, text=True, check=False).stdout


def main(minimum: float) -> int:
    _mutmut("export-cicd-stats")
    stats = json.loads(Path("mutants/mutmut-cicd-stats.json").read_text(encoding="utf-8"))
    total = stats["total"] - stats["skipped"]
    score = 100.0 * stats["killed"] / total if total else 100.0
    survivors = [line.split(":")[0].strip() for line in _mutmut("results").splitlines() if ":" in line]

    lines = [
        "## Mutation tests",
        "",
        f"**{score:.1f} %** of {total} mutants killed (minimum {minimum:.0f} %).",
        "",
        "| killed | survived | timeout | suspicious | no tests |",
        "| -----: | -------: | ------: | ---------: | -------: |",
        f"| {stats['killed']} | {stats['survived']} | {stats['timeout']} | {stats['suspicious']} "
        f"| {stats['no_tests']} |",
        "",
        "A surviving mutant is a small change of the code (`>=` to `>`, `0.5` to `1.5`, ...) that no test",
        "noticed. Either add a test that fails for it, or leave it when the change does not matter",
        "(for example a threshold that a float never hits exactly).",
        "",
    ]
    if survivors:
        lines += ["<details><summary>Surviving mutants</summary>", ""]
        for name in survivors:
            diff = "\n".join(
                line
                for line in _mutmut("show", name).splitlines()
                if line[:1] in "+-" and line[:3] not in "+++---"
            )
            lines += [f"`{name}`", "", "```diff", diff, "```", ""]
        lines += ["</details>", ""]

    text = "\n".join(lines)
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    if score < minimum:
        print(f"::error::Mutation score {score:.1f} % is below the minimum {minimum:.0f} %.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.0))
