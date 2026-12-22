#!/usr/bin/env python3
"""NM-011 folder-name regression test: python3 hooks/tests/test-folder-name-repeated.py"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import Case, report_failures, run_cases  # noqa: E402

PATH_HOOK = "block-junk-paths.py"
SOURCE = "export const rate = 1\n"
ANGULAR_SOURCE = "@Component({ selector: 'app-item' })\nexport class Item {}\n"

CASES: list[Case] = [
    Case("typescript file named like its folder", PATH_HOOK, "/t/src/refunds/refunds.ts", SOURCE,
         block=True, rule="NM-011"),
    Case("python file named like its folder", PATH_HOOK, "/t/src/refunds/refunds.py", "rate = 1\n",
         block=True, rule="NM-011"),
    Case("casing and separators do not hide it", PATH_HOOK, "/t/src/tax_rates/tax-rates.ts", SOURCE,
         block=True, rule="NM-011"),
    Case("file named by its part", PATH_HOOK, "/t/src/refunds/approval.ts", SOURCE, block=False),
    Case("file without its own folder", PATH_HOOK, "/t/src/refunds.ts", SOURCE, block=False),
    Case("component in its component folder", PATH_HOOK, "/t/src/ui/button/button.tsx", SOURCE, block=False),
    Case("pascal case component in javascript", PATH_HOOK, "/t/src/ui/Button/Button.js", SOURCE, block=False),
    Case("angular component", PATH_HOOK, "/t/src/item/item.ts", ANGULAR_SOURCE, block=False),
    Case("application entry", PATH_HOOK, "/t/app/app.ts", SOURCE, block=False),
    Case("go package file", PATH_HOOK, "/t/render/render.go", "package render\n", block=False),
    Case("java class file", PATH_HOOK, "/t/owner/Owner.java", "class Owner {}\n", block=False),
    Case("suffixed framework file", PATH_HOOK, "/t/src/orders/orders.service.ts", SOURCE, block=False),
]


def disk_cases(root: Path) -> list[Case]:
    project = root / "ledger"
    (project / ".git").mkdir(parents=True)
    existing = project / "src" / "refunds" / "refunds.ts"
    page = project / "src" / "home-page" / "home-page.ts"
    for path in (existing, page.with_suffix(".xml")):
        path.parent.mkdir(parents=True)
        path.write_text(SOURCE)
    return [
        Case("existing file stays editable", PATH_HOOK, str(existing), SOURCE, block=False),
        Case("page beside its template", PATH_HOOK, str(page), SOURCE, block=False),
        Case("script at the project root", PATH_HOOK, str(project / "ledger.py"), "rate = 1\n", block=False),
    ]


def main() -> int:
    with tempfile.TemporaryDirectory() as raw:
        cases = CASES + disk_cases(Path(raw))
        return report_failures("folder-name-repeated", run_cases(cases), len(cases))


if __name__ == "__main__":
    sys.exit(main())
