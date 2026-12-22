#!/usr/bin/env python3
"""Stop hook — a second reader judges the names a turn introduced, and holds it open.

Whether a name is the field's established term (NM-010) is knowledge, not syntax: no
regex knows that a field already has a word for the concept. The judgement needs a
reader who knows the field, and it has to be a *different* reader than the one that
coined the name — the pass that picked a word is the one least likely to see it as odd.

So when a turn tries to end, the lines it added and the paths of the files it created
go to a separate model call with the naming standard, and any rename verdict exits 2 —
which the hook contract turns into "prevents Claude from stopping", with the renames
fed back as the instruction to apply.

Bounds, because a judge that keeps disagreeing must not trap a session: an active Stop
hook or a nested judge call exits at once; a session is held open at most MAX_ROUNDS
times, after which findings are reported and the turn ends; every failure — no CLI,
timeout, unparseable answer, missing rules file — exits 0 in silence.

Exit 2 holds the turn open, 0 lets it end.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _hook_run import read_payload  # noqa: E402
from _model_judge import GUARD_ENV, ask_judge  # noqa: E402
from _name_changes import collect_changes  # noqa: E402
from _name_judge import build_prompt, parse_findings, render  # noqa: E402
from _touched_ledger import NAMES_LEDGER, drain, rounds_spent, session_key, spend_round  # noqa: E402

MAX_ROUNDS = 2


def main() -> int:
    payload = read_payload()
    if payload is None or payload.get("stop_hook_active") or os.environ.get(GUARD_ENV):
        return 0

    key = session_key(payload)
    changes = collect_changes(drain(key, NAMES_LEDGER))
    if not changes:
        return 0

    prompt = build_prompt(changes)
    answer = ask_judge(prompt) if prompt else None
    if answer is None:
        return 0
    findings = parse_findings(answer, changes)
    if not findings:
        return 0

    if rounds_spent(key, NAMES_LEDGER) >= MAX_ROUNDS:
        sys.stdout.write(
            "coding-standards name judge still reports names to change, and has already "
            f"held this session open {MAX_ROUNDS} times — reporting instead of blocking:\n"
            + render(findings)
        )
        return 0

    spend_round(key, NAMES_LEDGER)
    sys.stderr.write(render(findings))
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        sys.stderr.write(f"coding-standards: judge-names skipped ({exc})\n")
        sys.exit(0)
