#!/usr/bin/env python3
"""Per-session record of the source files a turn wrote.

`record-touched-files.py` appends to it on every Write/Edit; each Stop-time judge
drains its own copy when the turn tries to end, so a judge reads exactly the files
this turn touched instead of parsing the transcript (which the hook docs warn lags
the live conversation). One ledger per judge, because Stop hooks run in parallel and
a shared ledger would go to whichever judge drained it first.

Each entry also records the commit that was current when the file was first written.
The judges diff against that commit, not against the working tree's HEAD, so a commit
made inside the turn cannot hide the turn's own lines from them.

The ledger lives outside every project — a session writes into the user's data dir,
never into the repo under review. A round counter sits beside it so a judge that
keeps disagreeing with the author cannot trap a session in a loop.

Stdlib only.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

_SAFE_KEY = re.compile(r"[^A-Za-z0-9_.-]")

COMMENTS_LEDGER = "paths"
NAMES_LEDGER = "names"
_LEDGERS = (COMMENTS_LEDGER, NAMES_LEDGER)


@dataclass(frozen=True)
class TouchedFile:
    """A file the turn wrote, and the commit it was diffed from ("" outside git)."""

    path: str
    base_commit: str


def ledger_dir() -> Path:
    """The directory holding every session's ledger."""
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "coding-standards" / "touched"


def session_key(payload: dict) -> str:
    """A filesystem-safe key for this session, from whichever identifier the hook
    event carried."""
    raw = payload.get("session_id") or Path(payload.get("transcript_path") or "").stem or "default"
    return _SAFE_KEY.sub("_", str(raw))[:120]


def _ledger_path(key: str, ledger: str) -> Path:
    return ledger_dir() / f"{key}.{ledger}"


def _rounds_path(key: str, ledger: str) -> Path:
    suffix = "rounds" if ledger == COMMENTS_LEDGER else f"{ledger}-rounds"
    return ledger_dir() / f"{key}.{suffix}"


def record(key: str, file_path: str) -> None:
    base_commit = head_commit(file_path)
    for ledger in _LEDGERS:
        path = _ledger_path(key, ledger)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(f"{file_path}\t{base_commit}\n")


def drain(key: str, ledger: str = COMMENTS_LEDGER) -> list[TouchedFile]:
    """Every file the turn wrote, once each, with the commit of its first write."""
    path = _ledger_path(key, ledger)
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    path.unlink(missing_ok=True)
    base_by_path: dict[str, str] = {}
    for line in lines:
        file_path, _tab, base_commit = line.strip().partition("\t")
        if file_path:
            base_by_path.setdefault(file_path, base_commit)
    return [TouchedFile(file_path, base) for file_path, base in base_by_path.items()]


def head_commit(file_path: str) -> str:
    """The commit HEAD points at in the file's repository, or "" outside git."""
    if not shutil.which("git"):
        return ""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--verify", "-q", "HEAD"],
            cwd=Path(file_path).parent,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return proc.stdout.strip() if proc.returncode == 0 else ""


def rounds_spent(key: str, ledger: str = COMMENTS_LEDGER) -> int:
    path = _rounds_path(key, ledger)
    if not path.exists():
        return 0
    try:
        return int(path.read_text(encoding="utf-8").strip() or "0")
    except ValueError:
        return 0


def spend_round(key: str, ledger: str = COMMENTS_LEDGER) -> int:
    path = _rounds_path(key, ledger)
    path.parent.mkdir(parents=True, exist_ok=True)
    total = rounds_spent(key, ledger) + 1
    path.write_text(f"{total}\n", encoding="utf-8")
    return total
