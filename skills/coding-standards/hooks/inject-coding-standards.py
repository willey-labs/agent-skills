#!/usr/bin/env python3
"""Print the coding-standards reminder on SessionStart only; every path exits 0 because
a non-zero UserPromptSubmit exit blocks the user's prompt."""

from __future__ import annotations

import json
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).parent.parent
COMMON_REFS = SKILL_DIR / "references" / "common"

REMINDER = f"""\
[coding-standards] Applies to CODE you write or edit.

Comments — the default is NONE (CM-001..CM-007). Say it in the name and the shape of the code.
  - A comment earns its place only by carrying what the code cannot: a constraint, a sharp edge,
    an external reference. Never narrate the code, the edit, or your own reasoning.
  - ONE sentence, or none (CM-007). The sentence may wrap across lines; a block carrying a second
    sentence is refused at write time. Past one sentence you have stopped stating the constraint
    and started arguing the decision to a reviewer — keep the fact the next reader needs, cut the
    case for the choice. Exempt: a file-header
    docstring, and a doc comment (/** */, ///, Go doc, Python docstring) on the declaration below.
  - Nothing addressed to a person, no first-person deliberation, no weighed alternatives, no
    untracked TODO, no emoji, no `Note:` preamble. If a thought belongs in the reply, put it there.

Author code ONLY through Write/Edit/MultiEdit — never shell redirection (`>`, `tee`, `sed -i`,
heredoc). The enforcement hooks fire on those tools alone; a shell-written file bypasses every one.

Before writing or reviewing code, read the full rules in:
  {COMMON_REFS}
"""


def main() -> int:
    if json.load(sys.stdin).get("hook_event_name") != "UserPromptSubmit":
        sys.stdout.write(REMINDER)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # never block a prompt — fail open, note on stderr
        sys.stderr.write(f"coding-standards: inject reminder skipped ({exc})\n")
        sys.exit(0)
