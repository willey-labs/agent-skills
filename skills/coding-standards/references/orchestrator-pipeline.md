# Orchestrator pipeline

The full protocol for work that uses subagents: the after-write review, a large Review, and Fix mode. You arrive here from SKILL.md Step 5. Read this file fully before dispatching anything.

> **Paths in this file** (`workers/…`, `hooks/…`, `references/…`) are relative to the **skill root** — the directory that holds `SKILL.md`, one level up from this `references/` folder.

## Contents

- [Who does what](#who-does-what)
- [The three reviewers](#the-three-reviewers)
- [Dispatching the reviewers](#dispatching-the-reviewers)
- [After-write review (Write mode)](#after-write-review-write-mode)
- [Review mode](#review-mode)
- [Fix mode (`MODE: fix`)](#fix-mode-mode-fix--apply-review-findings-at-scale)
- [Pipeline invariants](#pipeline-invariants)

## Who does what

You, the main agent, write all the code and make every fix. The three workers are **reviewers**: they read finished code, each through its own rules, and return findings as JSON. They run **at the same time** and never see each other's findings, which is safe because none of them changes a file.

A `general-purpose` subagent *could* write to disk if it ignored its brief. If your host lets you restrict a subagent's tools, dispatch the reviewers without `Write`/`Edit`/`MultiEdit`.

## The three reviewers

| Worker | Owns | Brief file |
|---|---|---|
| **Worker 1 — Structure & Architecture** | ST-*, OD-001, OD-002, OD-004, OD-005, DP-001 to DP-005, DP-007, `<framework>/structure.md` | `workers/worker-1-structure.md` |
| **Worker 2 — Code Quality** | FN-001 to FN-009, FN-011, NM-*, OD-003, OD-006, FMT-*, CM-* | `workers/worker-2-quality.md` |
| **Worker 3 — Failure Handling** | EH-*, FN-010 | `workers/worker-3-failure.md` |

DP-006 (KISS) is a lens each reviewer applies at its own scale. FN-012 (rewrite the draft) belongs to whoever writes the code. Repeats inside a file are Worker 2's (FN-011); repeats across files are Worker 1's (DP-007).

## Dispatching the reviewers

1. **Build one prompt per reviewer**: the full body of its brief, then this block.
   ```
   === INPUT ===
   TASK: <the user's task, verbatim>
   SKILL_DIR: <absolute path of the installed skill root, e.g. /home/me/.claude/skills/coding-standards>
   FRAMEWORK: <detected framework key from SKILL.md Step 3>
   STRUCTURE: <resolved structure from SKILL.md Step 4 — Worker 1 only>
   STRUCTURE_MAP: <the confirmed map, when one was built — Worker 1 only>
   SCOPE: changes | files
   CHANGES: <SCOPE changes: one line per file — path, then its changed line ranges or "new file">
   FILES: <SCOPE files: one path per line>
   ```
   `SKILL_DIR` is mandatory. The reviewer runs in the user's project, where the references do not exist; without the path it reviews from memory. A `STRUCTURE` naming `structures/<name>.md` resolves to `<SKILL_DIR>/references/<framework>/structures/<name>.md`.
   Drop files excluded by `hooks/_exclusions.py` before you build the list.
2. **Send all three `Agent` calls in one message**, each with `subagent_type: "general-purpose"` and `description: "coding-standards reviewer <N>"`.
3. **Wait for all three.** Edit nothing in between, so every line number still points at the code the reviewers read.
4. **Validate each result.** It parses as JSON; every finding cites a rule that reviewer owns and carries `file`, `line`, `what` and `fix`; every owned rule appears in `findings`, `passed` or `skipped`; Worker 1 includes `framework_coverage`. A result that fails goes back once, naming the problem. If it fails again, check that reviewer's rules yourself.

If you keep a task list, the three reviewers are one item.

## After-write review (Write mode)

Runs once you have finished the whole task per SKILL.md → Write, when any of these holds:

- the task changed **more than 10 files**, counted after writing, tests included;
- the user passed `--thorough` or picked "Multiple agents".

1. **Collect the changes.** List every file the task created or edited, with its changed line ranges. Work from your own edits: the working tree can hold changes that were there before you started, and those are out of scope.
2. **Dispatch the three reviewers** with `SCOPE: changes`.
3. **Merge.** Join findings that describe the same problem. Drop findings outside the changed lines, except a folder shape the change created and code elsewhere that repeats what the change added.
4. **Check each finding against the code before acting on it.** Reviewers get things wrong. Reject a finding when the rule does not break there, and keep a one-line reason.
5. **Settle clashes.** When two findings pull apart:
   1. do both if they fit together;
   2. otherwise keep the fix that preserves behaviour and passes the hooks;
   3. if both do, take the simpler one that follows the rules (DP-006).

   Ask the user only when the choice changes what the product does.
6. **Fix in this order:** structure, then failure handling, then names and formatting. Earlier fixes move code, so re-read the current code before each later finding and skip the ones already resolved.
7. **Run `python3 <skill-dir>/hooks/review-files.py` over the changed files**, plus the project's own tests and linter for the parts you touched. Fix what they report.
8. **Stop after one round.** Do not send the fixes back to the reviewers.
9. **Report** in a few lines: how many findings were fixed, and each one rejected or dropped with its reason. This review writes no report file.

When existing files don't match the resolved structure, leave them alone and say so in one line: `N existing files don't match {structure} — want a separate migration pass?`

## Review mode

For a review of more than 10 files, `--thorough`, or "Multiple agents". Reviewing changes no code.

1. **Build the structure map** (`references/structure-map.md`) over the tree and confirm it with the user once, under the conditions in SKILL.md Step 7a. It has to exist before dispatch because Worker 1 checks against it.
2. **Dispatch the three reviewers** with `SCOPE: files` and the files under review.
3. **Run `hooks/review-files.py --json`** over the same files once the reviewers are back. The *existence* of a linter finding is never re-litigated. For the ST-008 declaration count, the *remedy* is a judgement: a cohesive split, or a recorded exemption (`.coding-standards-ignore` with a reason, logged `accepted`) when the file is one cohesive job the count gets wrong. A split that scatters one capability or copies another file's code is itself an ST-008 or DP-007 violation.
4. **Merge** the reviewers' findings with the linter's. Check each reviewer finding against the code and drop the wrong ones. Keep one of any pair that shares file, line and rule. When two fixes clash, settle it as in step 5 of the after-write review and write the chosen fix. Order by file, then line, then rule. Use `passed` and `skipped` to state coverage.
5. **Write the report file and present it.** `references/review-report.md` defines the path, the shape, the mandatory `Structure baseline` field, and how to trim the chat output above the scope threshold. End with the report path.
6. **Verify the structure baseline.** Run `python3 <skill-dir>/hooks/check-review-report.py <report.md>` (with `--root <sub-project>` in a monorepo). Exit `2` means the report names a structure with no `.coding-standards-structure` on disk: resolve and record it, then rewrite the report. Exit `1` is a declared skip; tell the user the reason.

## Fix mode (`MODE: fix`) — apply review findings at scale

Fix mode applies an existing review's findings across many files. It does **not**
dispatch the three reviewers — the unit of independent work is a *file*, not a rule
domain — so it **fans out one fix-agent per file**. This is the path that scales: a
large finding set *triggers* fan-out instead of overflowing one context.

**Input:** the most recent `.coding-standards/reviews/<ts>.md` report (or an
in-session review's findings). If none exists, run Review first to produce one. If a
non-done fix plan (`.coding-standards/fixes/<ts>.md`) already exists for that report,
resume it instead of starting over — see "Resume" below.

**Gate the input on a grounded structure baseline.** Before fanning out, run
`python3 <skill-dir>/hooks/check-review-report.py <input-report.md>`. Exit `2` means
the report's structural findings have no recorded baseline behind them — fixing them
(reorganizing files against a structure that was never resolved) is unsound. Stop:
resolve + record the structure and re-run Review to produce a grounded report, then
fix. Exit `1` (declared skip) proceeds, but tell the user the fix carries no structural
baseline.

**Scope threshold — the one place these numbers live:** a fix is **milestone-driven**
when the report holds **more than 20 findings or more than 10 files with findings**,
counted over **all** findings (there are no severity tiers — every finding is in
scope). At or below that, run the single-pass fix. Review mode reuses the same
numbers — counted over the whole report — to trim its chat output (see
`references/review-report.md`).

### Single-pass fix (at or below the threshold)

1. **Build the completeness ledger.** One row per finding:
   `{ id, file, line, rule, status }`, `status = pending`. The id is the
   per-finding id from the review report (see `references/review-report.md`).

2. **Partition findings:**
   - **STRUCTURAL / cross-file** — ST-002 (barrels/`index`), ST-003 (deep imports),
     ST-008 (file splits and merges), ST-004 / DP-007 (repeats across files),
     moves/renames. These have ordering dependencies.
   - **FILE-LOCAL** — FN-*, NM-*, EH-*, FMT-*, CM-*, OD-003, OD-006. Independent per file.

3. **Phase A — structural, coordinated.** Do these yourself (orchestrator), in order,
   because later steps depend on earlier ones:
   a. create/extend barrel `index` files (ST-002);
   b. rewrite deep imports to the new public entries (ST-003);
   c. apply ST-008 splits and merges, and move repeated logic to its shared home
      (create or join files, move declarations, update every import);
   d. **re-check each folder the splits added files to:** if 3+ flat siblings now
      share a theme, the folder has earned a sub-feature promotion (ST-008's Rule
      of Three) that is **not** in the ledger — record it as a *promotion
      candidate* (folder + themed cluster). Don't perform it: fix mode never
      expands its own ledger mid-run. Candidates surface as offers in the final
      report.
   e. **rewrite the structure record:** once the moves / splits / renames are
      applied, rewrite `.coding-standards-structure`'s `layout:` to the **achieved**
      tree, so the committed record matches what's now on disk (SKILL.md Step 4). If a
      move was deferred, mirror what's actually there — the ledger/report carries the
      open breach; the record never claims a structure that isn't on disk.
   Each write goes through the orchestrator, so the hooks fire. Update the ledger.
   Independent barrels may fan out, but an import rewrite runs only after the barrel
   it targets exists.

4. **Phase B — file-local, fan-out (parallel, one agent per file).** For each file
   that still has file-local findings, dispatch `workers/fix-agent.md` via the
   `Agent` tool (`subagent_type: "general-purpose"`), batched to the host's
   concurrency cap. The agent's INPUT carries **only that file's current content and
   its own findings** — never the whole set — with these fields:
   - `FILE_PATH` — absolute path of the one file being fixed
   - `CURRENT_CONTENT` — the file's current full content
   - `FINDINGS` — this file's subset only (JSON array of `{ id, rule, line, fix }`)
   - `FRAMEWORK` — detected framework key
   - `STRUCTURE` — resolved project structure
   Parse the returned JSON
   (`{ path, fixed_content, fixed[], deferred[] }`), then **you** write the file
   (hooks fire per file). Update the ledger: each finding → `fixed` or
   `deferred(reason)`.

5. **Verify.** Run `hooks/review-files.py --json` over every changed file. If a
   finding that was marked `fixed` still trips the linter, flip it to `pending` and
   re-dispatch that one file (max **2** re-fix passes per file; then
   `deferred(reason="re-fix failed")`).

6. **Report against the ledger.** State `N fixed · A accepted (not violations — each
   with reason) · D deferred (OPEN BREACHES — each with reason)`, across K files. If
   D > 0 the run reports `done-with-open-breaches (D unresolved)`, lists every open
   breach, asks the user to resolve each, and never prints `done` until they are. An
   `accepted` finding's reason must say why it is not a violation. An incomplete run
   says exactly what remains and why — it never stops silently. If Phase A recorded
   promotion candidates, add one line per folder — `<folder> now holds <n> flat
   files; <x, y, z> share a theme and have earned a sub-feature folder — want a
   promotion pass?` — the same opt-in shape as the Write-mode migration offer.

### Milestone-driven fix (above the threshold)

A big fix is chunked into **milestones**, persisted to a plan file, and worked to done
autonomously — approve once, then no more questions. The plan-file format, statuses,
and resume mechanics live in `references/fix-plan.md`; this is the orchestration:

1. **Build the plan.** Build the ledger and partition exactly as in Single-pass fix steps
   1–2, then group into milestones:
   - **M1 — structural** (only when structural findings exist): every ST-002 /
     ST-003 / ST-004 / ST-008 / DP-007 / move-rename finding, in the Phase-A order
     (barrels → deep-import rewrites → splits, merges and shared moves). M1 is derived from the structure map's
     relationship deltas as well as the report's ST-* findings — de-nest a misfiled
     peer (ST-009), consolidate a split feature (ST-001), route duplicate machinery to
     its shared home (DP-007), promote a themed cluster (ST-008). The map is read from
     `.coding-standards/structure-map.md`; if absent (review predated this), build it
     first. When M1's moves are applied, rewrite `.coding-standards-structure`'s
     `layout:` to the achieved tree (as in Single-pass step 3e).
   - **M2…Mn — one per module:** group the file-local findings by the nearest
     feature/module folder per the resolved STRUCTURE (top-level directory as
     fallback). Order milestones by total finding count descending, then path.
   Record the commit policy: commits happen only if the root is a git repo **and**
   the working tree was clean (`git status --porcelain` empty) at run start;
   otherwise the plan header notes why commits are skipped.

2. **One approval, then autonomy.** Present the milestone list compactly — one line
   per milestone: scope (the module) and finding count — and ask **one** question: go
   ahead? Every finding is in scope; there is no severity sub-choice to make. Write the
   plan file **before any write to user code**. If the host has a task-list tool, create
   one task per milestone now (display mirror only — the plan file is the source of
   truth). After this point, ask nothing until the run ends or blocks.

3. **The milestone loop.** For each milestone in plan order:
   a. Execute it — M1 via the Phase-A coordination, module milestones via the
      Phase-B per-file fan-out (same mechanics, scoped to this milestone's files).
   b. Verify with `hooks/review-files.py --json` over **this milestone's files
      only**; max 2 re-fix passes per file, then `deferred(reason)`.
   c. **Update the plan file first** — statuses, checkboxes, deferral notes, and any
      promotion candidates from Phase-A step d (recorded under the plan's
      `## Follow-ups` section, see `references/fix-plan.md`) — before the commit and
      the chat line.
   d. Commit (when the policy allows):
      `fix(standards): <milestone scope> — <n> findings [M<k>/<total>]`.
   e. Emit **one chat line**:
      `M<k>/<total> done — <scope>: <n> fixed, <d> deferred — <short-hash>`
      (`no commit` in place of the hash when the policy skips commits).
      Never re-print finding tables during the run.

4. **Blockers.** A real blocker (a hook keeps rejecting past the re-fix budget, a fix
   needs a user decision, the host dies mid-run) stops the run: leave the milestone
   `in_progress`, write what blocked it into the plan header (`Status: blocked
   (M<k>: <reason>)`), tell the user in one line. "Continue the fix" resumes from
   there — per the blocked-plan rule in `references/fix-plan.md`: surface the
   recorded reason first; a needed user decision is the sole exception to
   no-repeated-questions.

5. **Final report.** When every milestone is terminal, report against the plan file:
   `N fixed · A accepted (not violations — each with reason) · D deferred (OPEN
   BREACHES — each with reason)`, across K files in T milestones. If D > 0 the run
   reports `done-with-open-breaches (D unresolved)`, lists every open breach, asks
   the user to resolve each, and never prints `done` until they are — plus every
   `## Follow-ups` entry as a one-line offer (promotion candidates from Phase-A step
   d). Same ledger-completeness rule as single-pass: an incomplete run says exactly
   what remains and why; it never stops silently.

### Resume

"continue the fix" / "resume the fix" — from any session, including a fresh one:
follow the resume procedure in `references/fix-plan.md` (newest non-done plan,
re-verify any `in_progress` milestone's files, reconcile checkboxes against reality),
then continue at step 3 of "Milestone-driven fix" above. **No re-approval** — the
plan header records the original approval and scope.

**Fallback when `Agent` is unavailable** (Cursor/Codex/OpenCode): run the phases
yourself in batches, one file at a time, still driven by the ledger — and by the plan
file when milestone-driven — and report the same way. Announce that fan-out is
unavailable in this host.

## Pipeline invariants

- **Only the main agent writes to disk.** Reviewers return findings and fix-agents return file content, both as JSON.
- **Reviewers run at the same time, after the code is finished.** No reviewer receives another's findings.
- **One review round per write task.**
- **One retry per subagent.** After a second bad result, do that part yourself.
- **Fix mode fans out by file, not by rule domain.** One fix-agent per file, each
  given only that file's content + its findings. Structural (cross-file) fixes run
  first, coordinated by the orchestrator; file-local fixes fan out in parallel.
- **Fix mode is ledger-complete.** Every finding ends `fixed`, `accepted`, or
  `deferred` (with reason); a silent partial result is a failure. A run with any
  `deferred` (open-breach) finding reports `done-with-open-breaches`, never `done`,
  until the user resolves them. Max 2 re-fix passes per file.
- **Fix mode never expands its own ledger.** A folder promotion earned by its own
  ST-008 splits (Phase-A step d) is recorded and offered after the run — never
  performed mid-run.
- **Milestone fixes are disk-anchored.** Above the scope threshold the plan file
  (`references/fix-plan.md`) is the source of truth: written before any code write,
  updated after every milestone verify, one commit and one chat line per milestone,
  finding tables never re-dumped to chat. Approval happens exactly once, at plan
  time; resume never re-asks.
