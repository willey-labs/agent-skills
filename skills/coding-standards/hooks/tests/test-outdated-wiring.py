#!/usr/bin/env python3
"""Regression test: files updated without a bootstrap are noticed and repaired.

A wiring from another version can name every registered script and still use an old
matcher or command form, so `--verify` has to compare the entries themselves.

    python3 hooks/tests/test-outdated-wiring.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bootstrap_sandbox import REPO_SKILL, reuse_venv  # noqa: E402
from harness import report_failures  # noqa: E402

CODING_BOOTSTRAP = "coding-standards/bootstrap.py"
WRITING_BOOTSTRAP = "writing-standards/bootstrap.py"
HEALTH_CHECK = "coding-standards/hooks/session-health-check.py"
CURRENT_MATCHER = "startup|clear|compact"
CASES = 14


def install_both(root: Path) -> Path:
    home = root / "home"
    skills = home / ".claude" / "skills"
    skills.mkdir(parents=True)
    for name in ("coding-standards", "writing-standards"):
        (skills / name).symlink_to(REPO_SKILL.parent / name)
    return home


def run_script(home: Path, script: str, *flags: str) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "HOME": str(home),
        "XDG_DATA_HOME": str(home / "data"),
        "CODING_STANDARDS_VENV": reuse_venv() or "",
        "CODING_STANDARDS_NO_UPDATE_CHECK": "1",
    }
    return subprocess.run(
        ["python3", str(home / ".claude" / "skills" / script), *flags],
        input="{}", env=env, cwd=home, capture_output=True, text=True, timeout=300,
    )


def edit_entries(home: Path, change: Callable[[dict], None]) -> None:
    path = home / ".claude" / "settings.json"
    settings = json.loads(path.read_text(encoding="utf-8"))
    for entries in settings["hooks"].values():
        for entry in entries:
            change(entry)
    path.write_text(json.dumps(settings), encoding="utf-8")


def add_user_timeout(entry: dict) -> None:
    for hook in entry["hooks"]:
        hook["timeout"] = 30


def age_entry(entry: dict) -> None:
    """Rewrite one entry the way an older version wired it."""
    if entry.get("matcher") == CURRENT_MATCHER:
        entry["matcher"] = "startup"
    for hook in entry["hooks"]:
        hook["command"] = hook["command"].removesuffix("; exit 0")


def session_matchers(home: Path, script: str) -> list[str]:
    settings = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    return [
        entry["matcher"]
        for entry in settings["hooks"]["SessionStart"]
        if any(script in hook["command"] for hook in entry["hooks"])
    ]


def check_current_install(home: Path) -> list[str]:
    """Return failures unless an absent install reports as such and a user-added timeout still verifies as fresh."""
    failures: list[str] = []
    bootstraps = (CODING_BOOTSTRAP, WRITING_BOOTSTRAP)
    for script in bootstraps:
        if "not installed" not in run_script(home, script, "--verify").stdout:
            failures.append(f"{script}: an absent install was not reported as `not installed`")
        run_script(home, script)
    for script in bootstraps:
        if run_script(home, script, "--verify").returncode != 0:
            failures.append(f"{script}: a fresh install did not verify")
    edit_entries(home, add_user_timeout)
    for script in bootstraps:
        if run_script(home, script, "--verify").returncode != 0:
            failures.append(f"{script}: a timeout the user added read as an outdated wiring")
    return failures


def check_outdated_install(home: Path) -> list[str]:
    """The session-start check repairs coding-standards; a bootstrap run repairs writing-standards."""
    failures: list[str] = []
    repairs = (
        (CODING_BOOTSTRAP, HEALTH_CHECK, "session-health-check.py", "another version"),
        (WRITING_BOOTSTRAP, WRITING_BOOTSTRAP, "inject-writing-standards.py", "writing-standards: outdated"),
    )
    for bootstrap, repair, wired_script, reason in repairs:
        stale = run_script(home, bootstrap, "--verify")
        if stale.returncode == 0 or reason not in stale.stdout:
            failures.append(f"{bootstrap}: an outdated wiring was not reported: {stale.stdout!r}")
        if "wired" not in run_script(home, repair).stdout:
            failures.append(f"{repair}: did not report the repair")
        if session_matchers(home, wired_script) != [CURRENT_MATCHER]:
            failures.append(f"{repair}: the entry is duplicated or keeps the old matcher")
        if run_script(home, bootstrap, "--verify").returncode != 0:
            failures.append(f"{bootstrap}: the repaired wiring does not verify")
    return failures


def main() -> int:
    if reuse_venv() is None:
        print("SKIP outdated-wiring: tree-sitter not importable here (run with the venv python).")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        home = install_both(Path(tmp))
        failures = check_current_install(home)
        edit_entries(home, age_entry)
        failures += check_outdated_install(home)
    return report_failures("outdated-wiring", failures, CASES)


if __name__ == "__main__":
    sys.exit(main())
