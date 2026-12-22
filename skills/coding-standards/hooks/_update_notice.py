#!/usr/bin/env python3
"""Tells the session when a newer version of the skill is published.

Reads the version line of the published SKILL.md at most once a day. The request
carries nothing about the user or the project, and only a plain `N.N.N` version from the
response is ever used. Every failure (offline, blocked, unwritable data folder) means no
notice. `CODING_STANDARDS_NO_UPDATE_CHECK=1` turns the check off.

Stdlib only.
"""

from __future__ import annotations

import os
import re
import time
import urllib.request
from pathlib import Path

PUBLISHED_SKILL_URL = (
    "https://raw.githubusercontent.com/willey-labs/agent-skills/main/skills/coding-standards/SKILL.md"
)
INSTALLED_SKILL = Path(__file__).parent.parent / "SKILL.md"
OPT_OUT_VARIABLE = "CODING_STANDARDS_NO_UPDATE_CHECK"
CHECK_INTERVAL_SECONDS = 24 * 60 * 60
FETCH_TIMEOUT_SECONDS = 3
FRONTMATTER_BYTES = 8192
VERSION_LINE = re.compile(r'^\s*version:\s*"?(\d{1,4})\.(\d{1,4})\.(\d{1,4})"?\s*$', re.MULTILINE)

Version = tuple[int, ...]


def parse_version(skill_text: str) -> Version | None:
    match = VERSION_LINE.search(skill_text)
    return tuple(int(part) for part in match.groups()) if match else None


def claim_daily_check(data_dir: Path) -> bool:
    """True once a day; the claim is recorded before the fetch so an offline machine
    waits a day too."""
    stamp = data_dir / "update-checked"
    try:
        if stamp.exists() and 0 <= time.time() - stamp.stat().st_mtime < CHECK_INTERVAL_SECONDS:
            return False
        data_dir.mkdir(parents=True, exist_ok=True)
        stamp.touch()
    except OSError:
        return False
    return True


def fetch_published_version() -> Version | None:
    try:
        with urllib.request.urlopen(PUBLISHED_SKILL_URL, timeout=FETCH_TIMEOUT_SECONDS) as response:
            return parse_version(response.read(FRONTMATTER_BYTES).decode("utf-8", "replace"))
    except (OSError, ValueError):
        return None


def update_notice(data_dir: Path) -> str | None:
    """The notice to print, or None when there is nothing newer or no check is due."""
    if os.environ.get(OPT_OUT_VARIABLE) or not claim_daily_check(data_dir):
        return None
    installed = parse_version(INSTALLED_SKILL.read_text(encoding="utf-8"))
    published = fetch_published_version()
    if installed is None or published is None or published <= installed:
        return None
    return (
        f"coding-standards: version {'.'.join(map(str, published))} is available "
        f"(installed: {'.'.join(map(str, installed))}). Tell the user once: `npx skills update` "
        "updates it (`git pull` for a cloned install), then restart the session. "
        "Do not run the update unless they ask."
    )
