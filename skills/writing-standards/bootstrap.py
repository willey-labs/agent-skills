#!/usr/bin/env python3
"""Wire the writing-standards hooks idempotently (`--verify`: read-only, exit 0 if
already wired); stays at the skill root because SKILL.md invokes this path and scope
detection anchors on it."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _bootstrap.paths import HOOKS_DIR
from _bootstrap.scope import detect_scope_and_targets
from _bootstrap.settings import (
    INJECT_SCRIPT,
    build_session_start_entry,
    build_userprompt_entry,
    load_settings,
    merge_entry,
    wiring_state,
    write_settings,
)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="bootstrap.py",
        description="writing-standards skill bootstrap — wire the reminder hooks.",
    )
    parser.add_argument(
        "--verify", action="store_true",
        help="Read-only: exit 0 if already wired for this scope, non-zero if not.",
    )
    return parser.parse_args(argv)


def verify_already_set_up() -> int:
    """0 only if this version's hooks are wired for this scope AND the hook script exists on
    disk (a moved/renamed skill dir leaves wiring intact but the command would exit
    127 — read that as not-ready so a real run rebuilds it). Read-only."""
    if not (HOOKS_DIR / INJECT_SCRIPT).exists():
        return 1
    try:
        scope, settings_path = detect_scope_and_targets()
        settings = load_settings(settings_path)
    except SystemExit:
        return 1
    state = wiring_state(settings, scope)
    if state == "current":
        print(f"writing-standards: already wired ({scope}) — no bootstrap needed.")
        return 0
    if state == "outdated":
        print(f"writing-standards: outdated — the wiring is from another version ({scope}).")
    else:
        print(f"writing-standards: not installed ({scope}).")
    return 1


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    if args.verify:
        return verify_already_set_up()

    scope, settings_path = detect_scope_and_targets()
    settings = load_settings(settings_path)
    session_action = merge_entry(settings, "SessionStart", build_session_start_entry(scope))
    prompt_action = merge_entry(settings, "UserPromptSubmit", build_userprompt_entry(scope))

    if session_action == "noop" and prompt_action == "noop":
        print(f"writing-standards: already installed — {settings_path} ({scope}). No changes.")
        return 0

    write_settings(settings_path, settings)
    print(
        f"writing-standards: wired the reminder hooks into {settings_path} ({scope}).\n"
        f"  SessionStart: {session_action}; UserPromptSubmit: {prompt_action}.\n"
        f"  Hook script: {HOOKS_DIR / INJECT_SCRIPT}\n"
        "  Restart your agent so the hooks activate on the next session/prompt."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
