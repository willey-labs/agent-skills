#!/usr/bin/env python3
"""The comment-prose rules a separate model judges against, and rendering its verdicts.

The model call itself lives in `_model_judge`. Every failure path returns an empty
list: a judge that cannot answer must leave the turn alone rather than guess.

Stdlib only.
"""

from __future__ import annotations

from dataclasses import dataclass

from _comment_blocks import CommentBlock
from _model_judge import GUARD_ENV, ask_judge

__all__ = ["GUARD_ENV", "Finding", "ask_judge", "build_prompt", "findings_from", "render"]

RULES = """You are reviewing COMMENT PROSE in source code against a standard whose
default is: write no comment.

A comment earns its place ONLY by carrying what the code itself cannot say:
- a constraint or invariant that is not visible in the syntax
- the reason a non-obvious choice was made
- a link to an external spec, ticket, or bug
- a warning about a sharp edge
- an API doc on a public surface that adds information the signature does not

Everything else goes. Flag:
- narration: the comment restates what the lines below it plainly do
- naming failures: it explains WHAT a value or function is (the fix is the name)
- redundant docstrings that restate the signature; banner or divider comments
- filler preambles (Note:, Important:, Basically, Here's how this works)
- narration of the edit or of history (updated to..., was X now Y, used to be...)
- chat left in the file: text addressed to a person, first-person deliberation,
  alternatives weighed inline, questions left in place, TODO with nothing tracking it
- length: several sentences where one carries the only fact the reader needs, or where
  the rest argues the author's case to a reviewer

Be strict, and judge line by line. The bar is not "does this contain something
true" — it is "does every line carry a fact the next reader cannot get from the
code". CM-007: a comment that earns its place states one fact in ONE sentence, which
may wrap across lines. A block carrying a second sentence is a defect, and the verdict
is "shorten" to the one sentence that carries the fact however correct the rest is.
Two shapes are exempt from the sentence limit: a file-header
docstring, and a doc comment (/** */, ///, a Go doc comment, a Python docstring)
directly above the declaration it documents. Judge each line of a doc comment by
the other rules: it must state the contract a caller relies on (parameters, return
value, errors, units), not restate the signature or argue the design.

Two things that look like rationale but are not: explaining the change to a reviewer,
and arguing that a branch is justified. Keep the fact a reader needs to avoid
breaking the code; cut the argument for the author's decision.

Verdicts: "delete" (carries nothing the code cannot say), "shorten" (a fact is worth
keeping — give the one replacement sentence), "keep" (every line earns its place as
written). Judge only the prose you are shown; assume the code is correct.

Reply with JSON only, no prose and no code fence:
{"findings":[{"id":<block id>,"verdict":"delete|shorten|keep","why":"<one short line>","replacement":"<single comment sentence, only for shorten>"}]}
Return one entry per block id you were given."""


@dataclass(frozen=True)
class Finding:
    """One judged block that has to change."""

    file_path: str
    line: int
    verdict: str
    why: str
    replacement: str


def build_prompt(blocks: list[CommentBlock]) -> str:
    """The rules plus every block, as one prompt."""
    parts = [RULES, ""]
    for block in blocks:
        parts.append(f"--- BLOCK {block.block_id} — {block.file_path}:{block.line}")
        parts.append("COMMENT:")
        parts.append(block.comment)
        parts.append("CODE BELOW IT:")
        parts.append(block.code or "(end of file)")
        parts.append("")
    return "\n".join(parts)


def findings_from(answer: dict, blocks: list[CommentBlock]) -> list[Finding]:
    """The delete/shorten verdicts, matched back to the blocks that were sent."""
    by_id = {block.block_id: block for block in blocks}
    found: list[Finding] = []
    for row in answer.get("findings") or []:
        if not isinstance(row, dict):
            continue
        block = by_id.get(row.get("id"))
        verdict = str(row.get("verdict") or "").lower()
        if block is None or verdict not in {"delete", "shorten"}:
            continue
        found.append(
            Finding(
                file_path=block.file_path,
                line=block.line,
                verdict=verdict,
                why=str(row.get("why") or "").strip(),
                replacement=str(row.get("replacement") or "").strip(),
            )
        )
    return found


def render(findings: list[Finding]) -> str:
    """The instruction a held-open turn is given."""
    lines = [
        "coding-standards comment judge (CM-001..CM-007) — these comments must change "
        "before this turn ends.",
        "Apply each edit now (deleting or trimming a comment cannot change behaviour), "
        "then finish. If a specific finding is wrong, keep that comment and say why in "
        "your reply.",
    ]
    for finding in findings:
        where = f"{finding.file_path}:{finding.line}"
        if finding.verdict == "shorten" and finding.replacement:
            lines.append(f"  - {where} — replace the block with: {finding.replacement}")
            lines.append(f"      ({finding.why})")
        else:
            lines.append(f"  - {where} — delete: {finding.why}")
    return "\n".join(lines) + "\n"
