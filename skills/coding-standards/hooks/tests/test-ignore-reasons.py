#!/usr/bin/env python3
"""Regression test: the ignore-file loader must strip a same-line `# reason:` (required
by the write gate) before matching."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import Case, report_failures, run_cases  # noqa: E402

H = "block-py-violations.py"
VIOLATION = "def f(a, b, c, d, e): pass\n"
IGNORE_FILE = (
    "# exemptions\n"
    "legacy/**  # reason: replaced by the billing service\n"
    "parser.py # reason: matches issue #42 upstream\n"
    "bare/**\n"
)


def project_cases(root: Path) -> list[Case]:
    return [
        Case("directory pattern with reason exempts", H,
             str(root / "legacy" / "a.py"), VIOLATION, block=False),
        Case("filename pattern with reason exempts", H,
             str(root / "src" / "parser.py"), VIOLATION, block=False),
        Case("pattern without reason exempts", H,
             str(root / "bare" / "a.py"), VIOLATION, block=False),
        Case("unlisted path still blocks", H,
             str(root / "src" / "a.py"), VIOLATION, block=True, rule="FN-005"),
    ]


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".coding-standards-ignore").write_text(IGNORE_FILE, encoding="utf-8")
        cases = project_cases(root)
        return report_failures("ignore-reasons", run_cases(cases), len(cases))


if __name__ == "__main__":
    sys.exit(main())
