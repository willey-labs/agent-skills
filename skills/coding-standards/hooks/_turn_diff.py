#!/usr/bin/env python3
"""What a turn changed in one file, as git sees it.

Every answer is measured from the commit that was current when the turn first wrote
the file, so a commit made inside the turn hides nothing. A file the turn moved is
followed back to its old path through git's rename detection, so the lines the move
only carried over are not counted as the turn's own. Git finds a rename by content
similarity, so a move made outside git, or one that rewrites most of the file, counts
as a new file.

Every git failure answers None or the cautious default — the judges fail open.

Stdlib only.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def changed_lines(file_path: str, base_commit: str = "") -> set[int] | None:
    """Lines added since `base_commit` (HEAD when empty); None when unknowable."""
    path = Path(file_path)
    old_path = moved_from(file_path, base_commit)
    if old_path is None:
        diff = _git(["diff", "-U0", "--no-color", *_since(base_commit), "--", path.name], path.parent)
    else:
        diff = _rename_diff(file_path, base_commit, old_path)
    if diff is None:
        return None
    lines: set[int] = set()
    for row in diff.splitlines():
        match = _HUNK.match(row)
        if match:
            start = int(match.group(1))
            lines.update(range(start, start + int(match.group(2) or "1")))
    return lines if old_path is not None else lines or None


def moved_from(file_path: str, base_commit: str) -> str | None:
    """This file's repository path at `base_commit` when git detects a rename, else None."""
    root = _repo_root(file_path)
    current = repo_relative_path(file_path)
    if not base_commit or root is None or current is None:
        return None
    status = _git(["diff", "-M", "--name-status", "-z", base_commit], root)
    if status is None:
        return None
    fields = status.split("\0")
    index = 0
    while index < len(fields) - 1:
        code = fields[index]
        if code.startswith(("R", "C")):
            if fields[index + 2] == current and code.startswith("R"):
                return fields[index + 1]
            index += 3
        else:
            index += 2
    return None


def is_new_since(file_path: str, base_commit: str) -> bool:
    """True when the file did not exist at `base_commit` under this path or a moved one."""
    path = Path(file_path)
    if _git(["ls-files", "--error-unmatch", "--", path.name], path.parent) is None:
        return True
    if not base_commit or moved_from(file_path, base_commit) is not None:
        return False
    return _git(["cat-file", "-e", f"{base_commit}:./{path.name}"], path.parent) is None


def repo_relative_path(file_path: str) -> str | None:
    """The path from the repository root, or None outside a git repository."""
    root = _repo_root(file_path)
    if root is None:
        return None
    try:
        return str(Path(file_path).resolve().relative_to(root.resolve()))
    except ValueError:
        return None


def _rename_diff(file_path: str, base_commit: str, old_path: str) -> str | None:
    root = _repo_root(file_path)
    current = repo_relative_path(file_path)
    if root is None or current is None:
        return None
    return _git(["diff", "-U0", "--no-color", "-M", base_commit, "--", old_path, current], root)


def _since(base_commit: str) -> list[str]:
    return [base_commit] if base_commit else []


def _repo_root(file_path: str) -> Path | None:
    root = _git(["rev-parse", "--show-toplevel"], Path(file_path).parent)
    return Path(root.strip()) if root else None


def _git(arguments: list[str], cwd: Path) -> str | None:
    """One git command's stdout, or None when it fails or git is missing."""
    if not shutil.which("git"):
        return None
    try:
        proc = subprocess.run(
            ["git", *arguments], cwd=cwd, capture_output=True, text=True, timeout=20
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None
