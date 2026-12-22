#!/usr/bin/env python3
"""Regression test — the comment judge sees exactly the lines the turn added.

The Stop-time judges diff against the commit that was current when the turn wrote
each file, and follow a file the turn moved back to its old path. What each case pins
down:

- a comment the turn wrote and then committed is still judged
- a file the turn only moved brings none of its older comments to the judge

    python3 hooks/tests/test-comment-judge-turn-diff.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
HOOKS_DIR = TESTS_DIR.parent
sys.path.insert(0, str(TESTS_DIR))
sys.path.insert(0, str(HOOKS_DIR))

from harness import report_failures  # noqa: E402

JUDGE = HOOKS_DIR / "judge-comments.py"
SESSION = "turn-diff"
BLOATED = """export function withdraw() {
  // I switched this to a lookup as you asked — let me know if the loop reads
  // better. Not sure the empty case can even happen here?
  return validate();
}
"""
DELETE_VERDICT = '{"findings":[{"id":1,"verdict":"delete","why":"chat left in the file"}]}'
OLDER_COMMENTED_SOURCE = "".join(
    f"// Rate limit {index} comes from the provider contract.\nexport const limit{index} = {index};\n\n"
    for index in range(12)
)


def committed_in_turn_failure() -> str | None:
    with tempfile.TemporaryDirectory() as raw:
        workdir = Path(raw)
        repo = _create_repo(workdir, OLDER_COMMENTED_SOURCE)
        target = repo / "src" / "withdraw.ts"
        target.write_text(OLDER_COMMENTED_SOURCE + BLOATED)
        env = _judge_env(workdir)

        _record(env, target)
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "turn")
        exit_code = _run_judge(env)
        if exit_code != 2:
            return f"committed in turn: expected exit 2, got {exit_code}"
    return None


def moved_file_failure() -> str | None:
    with tempfile.TemporaryDirectory() as raw:
        workdir = Path(raw)
        repo = _create_repo(workdir, OLDER_COMMENTED_SOURCE + BLOATED)
        (repo / "src" / "payments").mkdir()
        _git(repo, "mv", "src/withdraw.ts", "src/payments/withdraw.ts")
        env = _judge_env(workdir)

        _record(env, repo / "src" / "payments" / "withdraw.ts")
        exit_code = _run_judge(env)
        if exit_code != 0:
            return f"moved file: expected exit 0 (no new comments), got {exit_code}"
    return None


def _create_repo(workdir: Path, source: str) -> Path:
    repo = workdir / "repo"
    (repo / "src").mkdir(parents=True)
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / "src" / "withdraw.ts").write_text(source)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    return repo


def _judge_env(workdir: Path) -> dict:
    bin_dir = workdir / "bin"
    bin_dir.mkdir()
    fake_cli = bin_dir / "claude"
    fake_cli.write_text(f"#!/bin/sh\ncat > /dev/null\nprintf '%s' '{DELETE_VERDICT}'\n")
    fake_cli.chmod(0o755)
    env = dict(os.environ)
    env["XDG_DATA_HOME"] = str(workdir / "data")
    env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
    env.pop("CODING_STANDARDS_COMMENT_JUDGE", None)
    return env


def _record(env: dict, target: Path) -> None:
    os.environ["XDG_DATA_HOME"] = env["XDG_DATA_HOME"]
    from _touched_ledger import record  # noqa: PLC0415

    record(SESSION, str(target))


def _run_judge(env: dict) -> int:
    proc = subprocess.run(
        [sys.executable, str(JUDGE)],
        input=json.dumps({"session_id": SESSION, "transcript_path": "/tmp/t.jsonl"}),
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode


def _git(repo: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=repo, check=True, capture_output=True)


def main() -> int:
    failures = [
        failure
        for failure in (committed_in_turn_failure(), moved_file_failure())
        if failure
    ]
    return report_failures("comment-judge-turn-diff", failures, 2)


if __name__ == "__main__":
    sys.exit(main())
