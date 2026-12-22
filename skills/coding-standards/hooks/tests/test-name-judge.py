#!/usr/bin/env python3
"""Regression test — the Stop-time name judge and its wiring.

Offline: `name_judge_sandbox` puts a fake `claude` on PATH, so the plumbing is tested
without a network call or a bill. What each case pins down:

- a rename verdict holds the turn open (exit 2) and names the rename; no findings,
  an unknown file, or a no-op rename let it end
- every failure path fails OPEN — a failing CLI, unparseable output, the recursion
  guard, an already-active Stop hook
- the round cap: a session cannot be held open forever
- a new file is sent whole under its repository path; a changed file sends only the
  lines the working tree added; a file with no change is not sent at all
- a turn that commits what it wrote is still judged on the lines it added
- a moved file is sent under its new path with only the lines the turn added
- the comment judge draining its ledger leaves the name judge's ledger intact
- the wired Stop entry runs both judges

    python3 hooks/tests/test-name-judge.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
HOOKS_DIR = TESTS_DIR.parent
sys.path.insert(0, str(TESTS_DIR))
sys.path.insert(0, str(HOOKS_DIR))
sys.path.insert(0, str(HOOKS_DIR.parent))

from _bootstrap.hook_entries import build_stop_entry  # noqa: E402
from harness import report_failures  # noqa: E402
from name_judge_sandbox import (  # noqa: E402
    NEW_FILE,
    PROMPT_FILE,
    JudgeRun,
    commit_all,
    create_new_file,
    create_repo,
    move_file,
    record_touched,
    run_judge,
)

RENAME_VERDICT = json.dumps(
    {
        "findings": [
            {
                "file": NEW_FILE,
                "line": 1,
                "name": "boxGoneAt",
                "rename": "shippedAt",
                "rule": "NM-010",
                "why": "shipping calls this the ship date",
            }
        ]
    }
)
NO_FINDINGS = '{"findings":[]}'
UNKNOWN_FILE_VERDICT = RENAME_VERDICT.replace(NEW_FILE, "src/elsewhere.ts")
SAME_NAME_VERDICT = RENAME_VERDICT.replace("shippedAt", "boxGoneAt")
GUARD = {"CODING_STANDARDS_COMMENT_JUDGE": "running"}


def verdict_failures() -> list[str]:
    """Every verdict and fail-open case, each in its own sandbox."""
    failures: list[str] = []
    cases = [
        ("rename verdict holds the turn open", JudgeRun(RENAME_VERDICT), 2, "boxGoneAt → shippedAt"),
        ("no findings lets the turn end", JudgeRun(NO_FINDINGS), 0, ""),
        ("a verdict for an unsent file is ignored", JudgeRun(UNKNOWN_FILE_VERDICT), 0, ""),
        ("a rename to the same name is ignored", JudgeRun(SAME_NAME_VERDICT), 0, ""),
        ("unparseable answer fails open", JudgeRun("not json at all"), 0, ""),
        ("failing CLI fails open", JudgeRun(RENAME_VERDICT, cli_exit_code=1), 0, ""),
        ("recursion guard exits at once", JudgeRun(RENAME_VERDICT, extra_env=GUARD), 0, ""),
        ("active stop hook exits at once",
         JudgeRun(RENAME_VERDICT, payload_extra={"stop_hook_active": True}), 0, ""),
    ]
    for name, run, expected_code, expected_text in cases:
        with tempfile.TemporaryDirectory() as raw:
            workdir = Path(raw)
            code, output = run_judge(workdir, [create_new_file(create_repo(workdir))], run)
            if code != expected_code:
                failures.append(f"{name}: expected exit {expected_code}, got {code}: {output.strip()}")
            elif expected_text and expected_text not in output:
                failures.append(f"{name}: expected {expected_text!r} in message, got {output.strip()!r}")
    return failures


def round_cap_failure() -> str | None:
    """After the cap, findings are reported instead of holding the turn open."""
    with tempfile.TemporaryDirectory() as raw:
        workdir = Path(raw)
        target = create_new_file(create_repo(workdir))
        run = JudgeRun(RENAME_VERDICT, session="capped")
        codes = [run_judge(workdir, [target], run)[0] for _ in range(3)]
        if codes != [2, 2, 0]:
            return f"round cap: expected exits [2, 2, 0], got {codes}"
    return None


def prompt_failures() -> list[str]:
    """New files go whole under their repo path; changed files send only added lines."""
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as raw:
        workdir = Path(raw)
        repo = create_repo(workdir)
        target = create_new_file(repo)
        changed = repo / "src" / "base.ts"
        changed.write_text("export const base = 1;\nexport const addedLater = 2;\n")
        run_judge(workdir, [target, changed], JudgeRun(NO_FINDINGS))
        prompt = (workdir / PROMPT_FILE).read_text()
        expectations = {
            "new file labelled with its repo path": f"NEW FILE: {NEW_FILE}",
            "new file sent whole": "1: export type Parcel",
            "changed file labelled": "CHANGED FILE (added lines only): src/base.ts",
            "added line sent": "2: export const addedLater = 2;",
            "naming standard included": "NM-010",
        }
        for label, text in expectations.items():
            if text not in prompt:
                failures.append(f"prompt: {label} — {text!r} missing")
        if "1: export const base = 1;" in prompt:
            failures.append("prompt: an unchanged line of a tracked file was sent")
    return failures


def committed_in_turn_failures() -> list[str]:
    """A turn that commits what it wrote is still judged on what it added."""
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as raw:
        workdir = Path(raw)
        repo = create_repo(workdir)
        target = create_new_file(repo)
        changed = repo / "src" / "base.ts"
        changed.write_text("export const base = 1;\nexport const addedLater = 2;\n")
        run = JudgeRun(NO_FINDINGS, session="committed-in-turn")
        record_touched(workdir, run.session, [target, changed])
        commit_all(repo)
        run_judge(workdir, [], run)
        prompt_file = workdir / PROMPT_FILE
        prompt = prompt_file.read_text() if prompt_file.exists() else ""
        expectations = {
            "committed new file sent whole": f"NEW FILE: {NEW_FILE}",
            "committed added line sent": "2: export const addedLater = 2;",
        }
        for label, text in expectations.items():
            if text not in prompt:
                failures.append(f"committed in turn: {label} — {text!r} missing")
        if "1: export const base = 1;" in prompt:
            failures.append("committed in turn: a line older than the turn was sent")
    return failures


def moved_file_failures() -> list[str]:
    """A moved file sends its new path and only the lines the turn added."""
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as raw:
        workdir = Path(raw)
        repo = create_repo(workdir)
        carried_over = "".join(f"export const base{index} = {index};\n" for index in range(8))
        (repo / "src" / "base.ts").write_text(carried_over)
        commit_all(repo)
        (repo / "src" / "ledger").mkdir()
        move_file(repo, "src/base.ts", "src/ledger/base.ts")
        moved = repo / "src" / "ledger" / "base.ts"
        moved.write_text(carried_over + "export const addedLater = 2;\n")
        run_judge(workdir, [moved], JudgeRun(NO_FINDINGS, session="moved"))
        prompt_file = workdir / PROMPT_FILE
        prompt = prompt_file.read_text() if prompt_file.exists() else ""
        expectations = {
            "moved file labelled with both paths": "MOVED FILE from src/base.ts: src/ledger/base.ts",
            "added line sent": "9: export const addedLater = 2;",
        }
        for label, text in expectations.items():
            if text not in prompt:
                failures.append(f"moved file: {label} — {text!r} missing")
        if "1: export const base0 = 0;" in prompt:
            failures.append("moved file: a line the move only carried over was sent")
    return failures


def unchanged_file_failure() -> str | None:
    """A tracked file the working tree did not change makes no model call."""
    with tempfile.TemporaryDirectory() as raw:
        workdir = Path(raw)
        repo = create_repo(workdir)
        run = JudgeRun(RENAME_VERDICT, session="clean")
        code, output = run_judge(workdir, [repo / "src" / "base.ts"], run)
        if code != 0 or (workdir / PROMPT_FILE).exists():
            return f"unchanged file: expected exit 0 and no call, got {code}: {output.strip()}"
    return None


def ledger_isolation_failure() -> str | None:
    """The comment judge draining its ledger leaves the name judge's ledger intact."""
    with tempfile.TemporaryDirectory() as raw:
        os.environ["XDG_DATA_HOME"] = str(Path(raw) / "data")
        from _touched_ledger import NAMES_LEDGER, drain, record  # noqa: PLC0415

        record("both", "/tmp/a.ts")
        comments = [touched.path for touched in drain("both")]
        names = [touched.path for touched in drain("both", NAMES_LEDGER)]
        if comments != ["/tmp/a.ts"] or names != ["/tmp/a.ts"]:
            return f"ledger isolation: comments={comments} names={names}"
    return None


def wiring_failure() -> str | None:
    """The wired Stop entry runs both judges."""
    commands = [hook["command"] for hook in build_stop_entry("global")["hooks"]]
    runs_both = any("judge-comments.py" in c for c in commands) and any(
        "judge-names.py" in c for c in commands
    )
    return None if runs_both else f"Stop entry must run both judges, got {commands}"


def main() -> int:
    failures = (
        verdict_failures()
        + prompt_failures()
        + committed_in_turn_failures()
        + moved_file_failures()
    )
    for check in (
        round_cap_failure(),
        unchanged_file_failure(),
        ledger_isolation_failure(),
        wiring_failure(),
    ):
        if check:
            failures.append(check)
    return report_failures("name-judge", failures, 17)


if __name__ == "__main__":
    sys.exit(main())
