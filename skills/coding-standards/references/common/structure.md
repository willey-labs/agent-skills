# Structure

How to organize code in a project — any language, any framework.

**The framework already set the project's outer folders.** Whatever the framework scaffolds (`app/`,
`components/`, `Controllers/`, `Services/`, and so on), or whatever layout the team picked — follow it
as-is. Don't fight it, don't move it, don't re-document it. The outer shell is not this skill's job.

**This file governs what goes *inside* those folders** — where code actually rots:

- everything dumped flat into one folder,
- one file that does many unrelated jobs,
- a file or folder named `utils` / `helpers` / `common`, which says nothing.

The rule, everywhere:

> Organize the inside by **Business → Feature → Sub-feature → Unit**. One file holds one capability, whole:
> its types, checks, logic and storage. Split a file for a reason you can name, never by default. Search
> before writing, share at the second use, and place shared code at the lowest level that covers its users.

The codes (ST-001…010) below are labels so reviews and tools can point at a rule.

---

## The four levels

| Level | What it is |
|---|---|
| **Business** | A top-level area of what the product does. |
| **Feature** | One capability within a business. |
| **Sub-feature** | A distinct piece within a feature — created only once **3** related files earn the folder (Rule of Three). |
| **Unit** | One file, one capability. The floor. |

Go a level deeper only when there's enough to justify it: one file never gets its own folder; one use
never gets a `shared`. A feature that fits in one file is one file, `<business>/<feature>.<ext>`.

The shape of a feature that has outgrown one file:

```
<business>/
  <small-feature>.<ext>     ← fits in one file
  <feature>/
    <unit>.<ext>            ← one capability each
    <sub-feature>/          ← only once 3 related files earn it
      <unit>.<ext>
      <entry>               ← front door
    <entry>
  <entry>
```

**Where the levels sit depends on the framework's outer shell:**

- The framework lets the top folders be named freely → business folders go at the top
  (`<business>/<feature>/…`).
- The framework dictates the top folders → business and feature folders go *inside* the mandated ones
  (`<mandated-folder>/<business>/<feature>/…`).

Same model, different height. Never fight the framework to lift business folders to the top — apply the
model wherever the folders are yours to name.

---

## ST-001 — Name by meaning, not by kind

A folder or file name states **what it's about** — the part of the product it serves, or the capability
it holds — never **what technical category it belongs to**.

- Bad — named by kind: `controllers/`, `services/`, `models/`, `repositories/`, `utils/`, `helpers/`, `types/`
- Good — named by meaning: the area of the product, or the capability the file holds (`<capability>.<ext>`)

This applies **at whatever level the names are yours to choose**. If the framework hands over a `Services/`
folder, keep it — but inside it, group by area of the product; don't pile everything flat.

**Test:** read the names you created aloud. If they describe the tech stack ("controllers, services,
models"), the inside is filed by kind — wrong. If they describe the product, it's filed by meaning — right.

**Why:** when one part of the product is one folder, changing or deleting it touches one folder. When it's
smeared across kind-named layers, every change touches every layer.

---

## ST-002 — Each folder of substance has one front door

A folder holding more than one file exposes a single entry (`index.ts`, `__init__.py`, a package's
exported names — whatever the language uses) that declares what outsiders may use. Everything else is
private.

```
<feature>/
  <unit-a>.<ext>     ← private
  <unit-b>.<ext>     ← private
  <entry>            ← the front door: the only thing others import
```

A folder whose only content is one subfolder needs no front door: callers import from the subfolder's. Add one
when a second subfolder or a source file joins it.

The front door is a contract: insides change freely, the door stays stable. Without one, every file is
implicitly public and nothing can be refactored safely.

Single-file folder: callers may import it directly; add the front door when a second source file arrives. A
test file does not count.

---

## ST-003 — Don't reach past the front door

Cross-folder imports go through the destination's front door, never into its internals.

```
// Good
import { thing } from '<folder>'
// Bad
import { thing } from '<folder>/<internal-file>'
```

Reaching in couples the caller to private details, so renaming or moving those details breaks distant code.
Enforce with the project's import linter (the skill catches it at write time; the linter catches it on
every commit).

---

## ST-004 — Search before you write; share at the second use

Two copies of one rule drift apart, and the bug gets fixed in only one of them.

1. **Before adding a function, type or constant**, search the project for one that already does the job. Look
   by what it does, not only by the name you would give it: the verb and noun, their synonyms, the library
   call it would make. Use what you find, or extend it when the meaning is the same.
2. **First use** → write it where it's used.
3. **Second use** → move it to a shared place and import it in both. Never copy it.

Shared code lives at the **lowest level that covers everything using it**: used by two features of one
business → that business's level; used across businesses → only then the top-level `shared/`. Name it by
what it does (ST-005). Reach it through that folder's front door (ST-002).

**Share meaning, not looks.** Two pieces of code are the same when a change to the rule behind one must
change the other. A tax rate and a discount rate that are both `0.1` today are two rules, so they stay
apart. When a shared function would need a flag to serve its second caller, the two are different jobs.

**Never start in `shared/`.** Code with one user stays in its feature, however reusable it looks.

---

## ST-005 — No junk-drawer names

A name that describes nothing collects everything: `utils`, `helpers`, `common`, `misc`. Name a file by
the capability it holds (`<capability>.<ext>`), so it has exactly one reason to exist.

The same applies to catch-all mega-files — a single top-level `types` or `constants` holding the whole
project. Split them; constants and types live beside the code that owns them.

**`lib` is the one deliberate asymmetry**, and it's intended: a *file* named `lib.ts` / `lib.py` is junk
(it names nothing), and the write-time hook blocks it — but a `lib/` *folder* is allowed. `lib/` is a
conventional home for thin third-party wrappers and shared infrastructure, and two of the bundled layouts
(`route-colocated`, feature-sliced-design's `shared/lib`) depend on it; blocking the folder would fight
those structures and add noise. `utils` / `helpers` / `common` / `misc` get no such pass — they're junk as
both file and folder. (Inside a `lib/` folder, ST-005 still applies to the filenames: name each wrapper by
what it wraps, e.g. `lib/stripe-client.ts`, not `lib/utils.ts`.)

---

## ST-006 — Generic names only in the shared / design-system layer

A name generic enough to mean anything (`Card`, `Modal`, `Button`, `Repository<T>`, `BaseEntity`) says
nothing about the product. Such names belong only in the shared design-system layer. Inside a business or
feature, qualify the name with what it's for (`<domain>Card` rather than `Card`; `<domain>Repository`
rather than `Repository<T>`).

The exact design-system folder name and file suffixes are framework-specific; the framework file gives them.

---

## ST-007 — Tests, types, and styles sit beside what they describe

Anything that exists *because of* a file lives *next to* it. Styles sit beside the file. Unit tests sit in a
`__tests__/` folder inside the folder of the file they test, so the source files of a folder stay readable as
one list and its tests stay one step away.

```
<feature>/
  <unit>.<ext>
  __tests__/
    <unit>.test.<ext>    ← tests for the file one level up
```

Where the language or its test runner fixes the location, follow it: Go compiles `_test.go` only beside
the file, and Django discovers a `tests` package inside the app.

Types stay **inside** the file whose capability they describe, and other files import them from there. They get
a file of their own only when that import cannot work: a circular import, or a client/server boundary. Name it
after what it holds (`<unit>.types.<ext>`), never plain `types.<ext>`, which names a kind of code (ST-001).

A separate top-level `tests/` tree mirroring the source is forbidden — it drifts from the code and gets
forgotten. (Exception: whole-app end-to-end tests, which belong to no single file, live at the project root.)

---

## ST-008 — One file, one capability; split only for a reason

A file can hold too much, and a capability can be spread over too many files. Both are violations.

**A file's job is a capability, not a function and not a technical step.** The types, checks, logic and
storage of one capability change together, so they start in one file named by that capability. Reading
input, applying a rule and saving the result are steps of one job. Keep them as separate *functions*, each
doing one thing (FN-002), in the same file.

**Split when one of these holds**, and be able to say which:

- the file holds two capabilities that change for different reasons,
- the framework or the resolved layout requires a separate file (a route file, a controller, a client/server
  boundary, one component per file),
- another file needs one part of it and cannot import it from here (a circular import),
- it carries **more than 10 behavioral top-level declarations** (functions / classes / methods — things
  that *do* something): that's the hard line for "does many jobs", and a write-time hook blocks on it,
- it has grown past roughly **400 lines** — a softer nudge (a cohesive file can be long), warned but never
  blocked.

These thresholds are fixed by the standard; there is no per-project tuning. A data-only file (a wall of
`const`/`type`/`enum`) carries zero *behavioral* declarations, so length alone never blocks it — the gate
is "how many jobs", not "how big".

"It might grow" and "it looks tidier" are not on the list.

**Then** move one coherent part into its own named file beside the original. Inside a folder, name each file by the
part it holds, never by the folder's own name (`naming.md` NM-011). Once 3 such siblings share a theme,
promote them to a sub-feature folder with its own front door (Rule of Three). Never create a folder for one
file, or a sub-feature folder for symmetry.

The promotion applies to **any** flat folder, however it grew — siblings created by splits, by extraction,
or by plain accretion all count toward the same three. A split that leaves its folder holding a themed
cluster of 3+ flat files has finished only half the job. Promotion is earned by **cohesion, not folder size** — the flat-sibling count is only a coarse backstop;
3+ units sharing a theme have earned a sub-feature folder even in an otherwise small folder. Merge first: siblings
that are really one capability become one file, not a folder.

**A split without a reason is scatter, and fails ST-008 worse than the original.** A split is valid only
when each file stands on its own. Four scatter signals, all violations:

- **Fragments that only make sense together** — pieces carved purely to drop the declaration count,
  unreadable apart. The count improved; cohesion got worse.
- **A copy of a sibling's machinery** — a split reproducing logic another feature already has (see DP-007).
  That multiplies duplication across more files, each individually passing the count.
- **One function per file** — sibling files that each hold a single function of the same capability,
  named after that function, including one hook or one server call per file. Merge them into the
  capability's file.
- **One technical step per file** — a small capability cut into types, input, service and storage files that
  only import each other. Merge them.

So the remedy for a decl-count block is a **cohesive** split — or, when the file is genuinely one job the
column-0 proxy miscounts (e.g. a thin feature router that is many small route registrations = one routing
job), a **recorded exemption** in `.coding-standards-ignore` with a one-line reason, logged `accepted` (see
`references/fix-plan.md`). Never a cosmetic scatter.

```
# Scatter — one small capability, six files
<business>/refunds/
  refund.types.<ext>
  validate-refund.<ext>
  calculate-refund.<ext>
  save-refund.<ext>
  refund-service.<ext>
  <entry>

# Merged — one capability, one file
<business>/
  refunds.<ext>          ← types, validation, calculation, storage

# Overloaded — one file, two capabilities that change for different reasons
<business>/
  refunds.<ext>          ← issuing refunds + building the monthly refund report

# Split — one capability per file
<business>/refunds/
  issuing.<ext>          ← issuing refunds
  monthly-report.<ext>   ← the monthly report
  <entry>
```

**Variants.** When a job has interchangeable forms, give them one shared interface (DP-002). Two small forms
share one file with that interface. At the third form, or once one form needs its own helpers or types, use
**one file for the interface plus one file per form**. A new form is then one new file.

```
<feature>/<forms>/
  <form-interface>.<ext>   ← the shared shape every form implements
  <form-a>.<ext>
  <form-b>.<ext>
  <entry>
```

> A write-time hook (`block-god-file.py`) **blocks** when a file has more than 10 behavioral top-level
> declarations — the least-blunt mechanical proxy for "does many jobs". Raw line count and flat-sibling
> count are blunter, so they **warn but never block** (a long cohesive file is legitimate; a flat folder
> may be fine). The judgement past the count — "is this two jobs?", "do these siblings share a theme?" —
> stays with the author and the review, which enforce ST-008 in full regardless of the mechanical line.

---

## ST-009 — Nesting means *part-of*; a nested peer is misfiled

Putting folder B inside folder A asserts B is a *piece of* A and builds on A's front door. The Rule of
Three earns a sub-feature by *count*; ST-009 governs *where* it nests — a cluster is a sub-feature only
of the parent it actually depends on.

A nested folder is a **misfiled peer** when both hold:
- it imports nothing (or only an incidental helper) from the parent's front door, **and**
- it reimplements the parent's own shape — its own registry/service/routes/store mirroring the parent's.

That is a sibling feature wearing a child's folder. File peers as siblings, not nested. Two distinct
features are peers even when they share a name prefix.

**Test:** does the child import from the parent's front door and represent a part the parent delegates
to? Yes → legitimate sub-feature. No, and it duplicates the parent's structure → misfiled peer; move it
out. (Structural companion to DP-007: a nested peer is usually also a parallel-family duplication.)

---

## ST-010 — Import names, not whole namespaces

Import each name you use. A star or dot import pours a module's entire namespace into the file.

```
# Good
from billing.invoice import Invoice, issue_invoice
# Bad
from billing.invoice import *
```

Same rule for Java/Kotlin `import com.acme.billing.*` and Go `import . "fmt"`. A reader can no longer
tell where a name comes from, and a new export upstream can silently shadow a local name.

---

## How framework files build on this

Each `references/<framework>/structure.md` adds only what's specific to that framework: what the front door
*is* in that language, which outer folders the framework forces (so business folders are filed in the right
place), and that framework's own traps. It does not restate the rules above — they load alongside it.

---

## Review checklist

```
Naming & filing
  □ Names describe meaning, not technical kind (no controllers/, services/, utils.ts)
  □ Filed business → feature → sub-feature → unit, inside whatever the framework gave
  □ No junk-drawer names or catch-all mega-files
  □ Generic names (Card, Modal, Repository<T>) only in the shared/design-system layer

File scope (ST-008)
  □ No file holds two capabilities that change for different reasons
  □ No capability scattered over files by function or by technical step — it shares one file named by the capability
  □ Every split has a named reason: a second capability, a framework requirement, a circular import, or a size limit
  □ Types sit in the file they describe; no file is named plain `types`
  □ Variants share one interface; two small ones share a file, three or more get a file each
  □ Sub-feature folders earned by 3+ related files, not made for symmetry
  □ No 3+ themed siblings left flat — once they earn the folder, promote them (same Rule of Three, other direction)
  □ Nested sub-feature folders build on their parent (import its front door, are part-of it) — a nested peer that reimplements the parent is misfiled (ST-009)
  □ Themed 3+ clusters promoted regardless of total folder size (ST-008 promotion by cohesion)

Boundaries & sharing
  □ Imports name what they bring in — no star or dot imports (ST-010)
  □ Each multi-file folder has one front door
  □ No import reaches past a folder's front door
  □ Nothing new repeats code the project already has (ST-004)
  □ Logic with two users is shared, at the lowest covering level; code with one user stays in its feature
  □ Unit tests sit in `__tests__/` in the folder of the file they test; styles sit beside it
```
