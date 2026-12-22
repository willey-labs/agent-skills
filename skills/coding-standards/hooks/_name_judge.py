#!/usr/bin/env python3
"""Model judge for new names against naming.md; on failure returns None or [] and leaves the turn alone. Stdlib only."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _name_changes import FileChange

NAMING_RULES = Path(__file__).resolve().parent.parent / "references" / "common" / "naming.md"

INSTRUCTIONS = """You are reviewing the NAMES a code change introduced, against the naming
standard below. Judge only names this change DECLARES: new folders and file names in
the paths marked NEW FILE, the folders and file name a MOVED FILE gained over its old
path (shown lines are only the ones the move added), and identifiers the shown lines
define — types, classes,
interfaces, functions, methods, parameters, variables, constants, fields, enum members,
exported keys. Never judge a name the lines only reference or import; it was chosen
elsewhere.

A name passes when someone who knows the field the code serves — and the language and
framework it is written in — understands it without asking. Flag a name that:
- coins a word where the business field, the protocol, the framework or the standard
  library already has an established term for the concept (NM-010)
- describes the code's mechanics instead of the value or role it holds
- reuses a word that already means something else in the language or framework
- gives one concept two names within this change
- repeats context its application, folder path, module or type already says, such as
  the product's name prefixed to its own components, or a path that repeats one word
  (NM-011); a file with the same name as the folder it sits in, singular or plural, is
  renamed to the part of the folder its lines hold, never to index, main, core, service
  or types; a name the language or framework expects, such as a component file in its
  own component folder or a Go package's main file, passes
- names a file by a word that does not tell a reader what its functions do (NM-011).
  Judge the word against the shown code, never by itself: say what the functions do in
  the words of the people who do that work, then ask whether the path alone would lead
  a reader to expect them. A word that would describe the create, change and delete
  functions of an unrelated folder equally well fails. The same word passes when the
  code is what the word means in its field or framework. A name that passes stays, even
  when you prefer another word, so never replace one good name with a synonym
- ends in a preposition such as For, Of, By, With, From, To, In, On or At, in any
  casing, even when older project names end the same way (NM-012); exempt are a time
  field such as publishedAt or validUntil, a field carrying a protocol name, and a
  field, parameter or variable whose whole name is an established term, such as
  createdBy, assignedTo or sortBy — a function name is never exempt
- breaks any other rule of the standard below

Leave a name alone when it mirrors an external contract this change cannot rename: a
third-party API's field, a framework-mandated name, a wire format, stored data, or a
configuration key another system already reads. Leave it alone when it is the project's
own established term, visible in the surrounding names, unless a rule above forbids
its shape. A word counts as the project's established term only when a practitioner of
the field or the framework would recognize it; a coined word that earlier code used is
not exempt, and a NEW or MOVED FILE that copies it is declaring it again, so flag it.
Do not flag a name for taste —
only when a better, established term exists and you can name it.

Reply with JSON only, no prose and no code fence:
{"findings":[{"file":"<path exactly as given>","line":<line number, 0 for a path segment>,"name":"<current name>","rename":"<established name>","rule":"NM-0xx","why":"<one short line naming the established term's source>"}]}
Return {"findings":[]} when every name passes.

THE NAMING STANDARD:
"""


@dataclass(frozen=True)
class RenameFinding:
    file_path: str
    line: int
    name: str
    rename: str
    rule: str
    why: str


def build_prompt(changes: list[FileChange]) -> str | None:
    try:
        rules = NAMING_RULES.read_text(encoding="utf-8")
    except OSError:
        return None
    parts = [INSTRUCTIONS, rules, "", "THE CHANGE:"]
    for change in changes:
        label = _label(change)
        parts.append(f"--- {label}: {change.display_path}")
        parts.extend(f"{lineno}: {text}" for lineno, text in change.added_lines)
        parts.append("")
    return "\n".join(parts)


def _label(change: FileChange) -> str:
    if change.is_new:
        return "NEW FILE"
    if change.moved_from:
        return f"MOVED FILE from {change.moved_from}"
    return "CHANGED FILE (added lines only)"


def parse_findings(answer: dict, changes: list[FileChange]) -> list[RenameFinding]:
    by_display_path = {change.display_path: change for change in changes}
    found: list[RenameFinding] = []
    for row in answer.get("findings") or []:
        if not isinstance(row, dict):
            continue
        change = by_display_path.get(str(row.get("file") or ""))
        name = str(row.get("name") or "").strip()
        rename = str(row.get("rename") or "").strip()
        if change is None or not name or not rename or name == rename:
            continue
        found.append(
            RenameFinding(
                file_path=change.file_path,
                line=_line_number(row.get("line")),
                name=name,
                rename=rename,
                rule=str(row.get("rule") or "NM-010").strip(),
                why=str(row.get("why") or "").strip(),
            )
        )
    return found


def _line_number(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        return 0
    try:
        return max(0, int(value))
    except ValueError:
        return 0


def render(findings: list[RenameFinding]) -> str:
    lines = [
        "coding-standards name judge (NM-001..NM-012) — these names must change before "
        "this turn ends.",
        "Rename each one everywhere it appears: the declaration, imports, references, "
        "tests, docs and records; move renamed files and folders with git mv. Then run "
        "the checks again. If a rename would break an external contract (a published "
        "API, stored data, configuration another system reads), keep the name and say "
        "why in your reply.",
    ]
    for finding in findings:
        where = finding.file_path if finding.line == 0 else f"{finding.file_path}:{finding.line}"
        lines.append(f"  - {where} — {finding.name} → {finding.rename} ({finding.rule})")
        if finding.why:
            lines.append(f"      ({finding.why})")
    return "\n".join(lines) + "\n"
