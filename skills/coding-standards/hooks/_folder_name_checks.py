#!/usr/bin/env python3
"""NM-011 for a new TS/JS or Python file that takes the name of the folder it sits in.

Go, Java, Kotlin and C# are out: a package or class fixes the file name there. A near
match (`refunds/refund.ts`) is left to the name judge and review. An existing file passes.
"""

from __future__ import annotations

from pathlib import Path

from _exclusions import find_project_root

CHECKED_EXTENSIONS = {".ts", ".mts", ".cts", ".js", ".mjs", ".cjs", ".py"}
ENTRY_STEMS = {"app", "main", "index"}
TEMPLATE_EXTENSIONS = (".html", ".xml")
COMPONENT_MARKERS = ("@Component(", "@nativescript/")


def check_folder_name_repeated(file_path: str, content: str) -> list[str]:
    path = Path(file_path)
    if path.suffix.lower() not in CHECKED_EXTENSIONS or path.exists():
        return []
    if _comparable(path.stem) != _comparable(path.parent.name):
        return []
    if _is_expected_name(path, content):
        return []
    return [
        f"{file_path} — NM-011: `{path.name}` repeats its folder `{path.parent.name}/`; "
        f"name the part of the folder this file holds, or drop the folder if this is its only file. "
        f"Not index, main, core, service or types"
    ]


def _is_expected_name(path: Path, content: str) -> bool:
    if path.stem.lower() in ENTRY_STEMS or path.stem[:1].isupper():
        return True
    if any(marker in content for marker in COMPONENT_MARKERS):
        return True
    if any(path.with_suffix(extension).exists() for extension in TEMPLATE_EXTENSIONS):
        return True
    return path.parent == find_project_root(path)


def _comparable(name: str) -> str:
    return name.lower().replace("-", "").replace("_", "")
