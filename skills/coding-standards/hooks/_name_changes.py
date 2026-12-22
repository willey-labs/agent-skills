#!/usr/bin/env python3
"""Which names a turn is answerable for.

The name judge must look at what this turn introduced and nothing else: a legacy
file's existing names were never this turn's choice. So it collects, per written
file, the lines the turn added — measured by `_turn_diff`, which sees through commits
and moves made inside the turn. A new file is sent whole, since its path is itself a
set of new names (its folders and its file name). A moved file is sent with its old
path beside the new one, so the judge weighs the path segments the move changed and
only the lines the turn added.

Where the added lines can't be determined — no git, not a repo — the file is
skipped. Precision over recall: a missed name is cheaper than
a turn held open over code its author never touched.

Stdlib only.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _languages import SOURCE_EXTENSIONS
from _touched_ledger import TouchedFile
from _turn_diff import changed_lines, is_new_since, moved_from, repo_relative_path

MAX_LINES_PER_FILE = 200
MAX_TOTAL_LINES = 800


@dataclass(frozen=True)
class FileChange:
    file_path: str
    display_path: str
    is_new: bool
    added_lines: list[tuple[int, str]]
    moved_from: str = ""


def collect_changes(files: list[TouchedFile]) -> list[FileChange]:
    changes: list[FileChange] = []
    budget = MAX_TOTAL_LINES
    for touched_file in files:
        if budget <= 0:
            break
        if Path(touched_file.path).suffix not in SOURCE_EXTENSIONS:
            continue
        change = _change_for_file(touched_file, budget)
        if change and (change.added_lines or change.moved_from):
            changes.append(change)
            budget -= len(change.added_lines)
    return changes


def _change_for_file(touched_file: TouchedFile, budget: int) -> FileChange | None:
    file_path, base_commit = touched_file.path, touched_file.base_commit
    try:
        source_lines = Path(file_path).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    repo_path = repo_relative_path(file_path)
    if repo_path is None:
        return None
    old_path = moved_from(file_path, base_commit) or ""
    is_new = not old_path and is_new_since(file_path, base_commit)
    if is_new:
        wanted = set(range(1, len(source_lines) + 1))
    else:
        wanted = changed_lines(file_path, base_commit) or set()
    if not wanted and not old_path:
        return None
    limit = min(MAX_LINES_PER_FILE, budget)
    added = [
        (lineno, text)
        for lineno, text in enumerate(source_lines, start=1)
        if lineno in wanted and text.strip()
    ][:limit]
    return FileChange(file_path, repo_path, is_new, added, old_path)
