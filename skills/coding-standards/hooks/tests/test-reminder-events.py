#!/usr/bin/env python3
"""Regression test: the reminder prints on SessionStart, including after `clear` and
`compact` drop it, and never on UserPromptSubmit."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import report_failures  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent.parent
WRITING_SKILL = SKILL.parent / "writing-standards"
SCRIPTS = {
    "[coding-standards]": SKILL / "hooks" / "inject-coding-standards.py",
    "[writing-standards]": WRITING_SKILL / "hooks" / "inject-writing-standards.py",
}
EXAMPLES = [root / "hooks" / "settings.example.json" for root in (SKILL, WRITING_SKILL)]
NEW_CONTEXT_SOURCES = {"startup", "clear", "compact"}


def run_script(script: Path, stdin: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(script)], input=stdin, capture_output=True, text=True)


def check_script(tag: str, script: Path) -> list[str]:
    failures: list[str] = []
    started = run_script(script, json.dumps({"hook_event_name": "SessionStart"}))
    if started.returncode != 0 or not started.stdout.startswith(tag):
        failures.append(f"{script.name}: SessionStart did not print the reminder")
    prompted = run_script(script, json.dumps({"hook_event_name": "UserPromptSubmit"}))
    if prompted.returncode != 0 or prompted.stdout:
        failures.append(f"{script.name}: UserPromptSubmit was not silent")
    if run_script(script, "").returncode != 0:
        failures.append(f"{script.name}: unreadable input exited non-zero")
    return failures


def check_matcher(example: Path) -> list[str]:
    entries = json.loads(example.read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    sources = {source for entry in entries for source in entry["matcher"].split("|")}
    missing = sorted(NEW_CONTEXT_SOURCES - sources)
    return [f"{example}: SessionStart matcher misses {missing}"] if missing else []


def main() -> int:
    failures = [failure for tag, script in SCRIPTS.items() for failure in check_script(tag, script)]
    failures += [failure for example in EXAMPLES for failure in check_matcher(example)]
    return report_failures("reminder-events", failures, len(SCRIPTS) * 3 + len(EXAMPLES))


if __name__ == "__main__":
    sys.exit(main())
