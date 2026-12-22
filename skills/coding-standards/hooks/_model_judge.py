#!/usr/bin/env python3
"""Asking a separate model for a JSON verdict.

The judge runs as its own process with no tools, no MCP servers, no hooks and one
turn: it receives the rules and the material to judge as text and answers with JSON.
Being a separate call is the point — the pass that wrote the code is the worst judge
of it.

Every failure path returns None. A judge that cannot answer must leave the turn alone
rather than guess.

Stdlib only; the model is reached through the installed CLI.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile

GUARD_ENV = "CODING_STANDARDS_COMMENT_JUDGE"
MODEL_ENV = "CODING_STANDARDS_JUDGE_MODEL"
DEFAULT_MODEL = "sonnet"
TIMEOUT_SECONDS = 120


def ask_judge(prompt: str) -> dict | None:
    """Run the separate model call. None on any failure — the judge fails open."""
    cli = shutil.which("claude")
    if not cli:
        return None
    env = dict(os.environ)
    env[GUARD_ENV] = "running"
    try:
        with tempfile.TemporaryDirectory() as workdir:
            proc = subprocess.run(
                _command(cli),
                input=prompt,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
                env=env,
                cwd=workdir,
            )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return _extract_json(proc.stdout)


def _command(cli: str) -> list[str]:
    return [
        cli,
        "-p",
        "--model",
        os.environ.get(MODEL_ENV) or DEFAULT_MODEL,
        "--disallowedTools",
        "*",
        "--max-turns",
        "1",
        "--strict-mcp-config",
        "--settings",
        '{"hooks":{}}',
    ]


def _extract_json(text: str) -> dict | None:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        parsed = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None
