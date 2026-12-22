# Next.js — `screaming-architecture`

**Organize by capability, with a fixed internal skeleton per use case.** Top-level folders inside `src/` are business capabilities (nouns); inside each, folders are use cases (verb phrases); inside each use case, files live in fixed technical subfolders. Code moves to `shared/` when a second capability needs it.

This is the skill's **default** Next.js structure — the strict end of the feature-first family, and the most prescriptive entry in this catalog. Best when a team wants one uniform shape everywhere and is willing to enforce it.

> This variant follows `common/structure.md` for the inside of every folder; everything below is just its outer shape — where the business / feature / use-case folders sit, and the fixed per-use-case skeleton that defines this variant.

## Layout

```
src/
  app/                          # routing — thin; composes use cases, no business logic
    (public)/<segment>/page.tsx      # anyone may open
    (auth)/<segment>/page.tsx        # signs someone in
    (protected)/layout.tsx           # the signed-in frame, composed from use cases
    (protected)/<segment>/page.tsx   # needs a session
  <capability>/                 # business capability, a NOUN
    <use-case>/                 # a use case, a VERB PHRASE
      components/               # ALL React components for this use case
      hooks/                    # ALL hooks
      lib/                      # ALL pure business logic
      api/                      # ALL server actions / fetches
      schemas/                  # ALL validation schemas
      index.ts                  # REQUIRED public API
    index.ts                    # capability public API, once it holds 2+ use cases
  shared/                       # used by 2+ capabilities (ST-004)
    ui/  lib/  hooks/  config/
```

## Conventions

- **Top level = capabilities (nouns); use cases = verb phrases** — read the folder names aloud as a product spec.
- **Mandatory nesting:** a component MUST live in `components/`, a hook in `hooks/`, logic in `lib/` — never at the use-case root.
- **Components:** `PascalCase`, domain-qualified — `<Domain>Card`, not bare `Card`. Generic names only in `shared/ui/`.
- **One file per capability inside each folder:** `api/orders.ts` holds the order queries and actions,
  `hooks/use-orders.ts` the related hooks. Never one function per file.
- **Types stay in the file they describe** (`Order` in `lib/orders.ts`), and other files import them from there. No `types.ts` at any level (ST-007).
- **Add a folder when you write its first file** — no empty folders.

## Import rule

```
app  →  capabilities  →  shared        # downward only
```

- Cross-capability imports go through an `index.ts` **only** — the capability's when it has one, else the use case's. No deep imports.
- Enforce with ESLint `import/no-restricted-paths`.

## How the rules apply to this variant

The mandatory use-case `index.ts` is a barrel, so ST-003 deep-import is enforced automatically:
`block-ts-violations.py` flags `@/a/b/c` because capability `a/b` exposes its barrel. Nothing to
configure — the barrel *is* the signal. Every other rule (ST-005 junk-drawer, no-`any`, naming,
arg-count, ST-008 tiers) applies unchanged, as in every layout.

## `.coding-standards-structure` written when chosen

This `follows:` line, plus the project's actual tree as a `layout:` body (`structure-resolution.md` →
Pick a standard):

```yaml
follows: screaming-architecture
```
