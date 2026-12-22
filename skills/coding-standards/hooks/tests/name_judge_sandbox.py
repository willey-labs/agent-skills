#!/usr/bin/env python3
"""A throwaway git repo and a fake model, for running the name judge offline.

Each run gets a stand-in `claude` on PATH that saves the prompt it was sent to
`prompt.txt` in the work dir and prints a fixed answer, so the judge's plumbing is
tested without a network call or a bill.

Stdlib only.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent.parent
JUDGE = HOOKS_DIR / "judge-names.py"
NEW_FILE = "src/parcels/parcel-thing.ts"
NEW_SOURCE = "export type Parcel = { boxGoneAt: Date };\n"
PROMPT_FILE = "prompt.txt"


@dataclass(frozen=True)
class JudgeRun:
    answer: str
    extra_env: dict = field(default_factory=dict)
    payload_extra: dict = field(default_factory=dict)
    session: str = "names-session"
    cli_exit_code: int = 0


def create_repo(workdir: Path) -> Path:
    repo = workdir / "repo"
    (repo / "src").mkdir(parents=True)
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / "src" / "base.ts").write_text("export const base = 1;\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    return repo


def create_new_file(repo: Path) -> Path:
    target = repo / NEW_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(NEW_SOURCE)
    return target


def move_file(repo: Path, source: str, destination: str) -> None:
    _git(repo, "mv", source, destination)


def commit_all(repo: Path) -> None:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "turn")


def record_touched(workdir: Path, session: str, targets: list[Path]) -> None:
    os.environ["XDG_DATA_HOME"] = str(workdir / "data")
    sys.path.insert(0, str(HOOKS_DIR))
    from _touched_ledger import record  # noqa: PLC0415

    for target in targets:
        record(session, str(target))


def run_judge(workdir: Path, targets: list[Path], run: JudgeRun) -> tuple[int, str]:
    env = dict(os.environ)
    env["XDG_DATA_HOME"] = str(workdir / "data")
    env["PATH"] = f"{_fake_cli(workdir, run)}{os.pathsep}{env['PATH']}"
    env.pop("CODING_STANDARDS_COMMENT_JUDGE", None)
    env.update(run.extra_env)
    payload = {"session_id": run.session, "transcript_path": "/tmp/t.jsonl", **run.payload_extra}

    record_touched(workdir, run.session, targets)
    proc = subprocess.run(
        [sys.executable, str(JUDGE)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode, proc.stderr + proc.stdout


def _fake_cli(workdir: Path, run: JudgeRun) -> Path:
    bin_dir = workdir / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    script = bin_dir / "claude"
    script.write_text(
        f"#!/bin/sh\ncat > '{workdir / PROMPT_FILE}'\nprintf '%s' '{run.answer}'\n"
        f"exit {run.cli_exit_code}\n"
    )
    script.chmod(0o755)
    return bin_dir


def _git(repo: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=repo, check=True, capture_output=True)
