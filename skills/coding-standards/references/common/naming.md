# Naming

Language-agnostic rules for naming variables, functions, classes, files, and any other identifier the reader will encounter.

A name is read hundreds or thousands of times more often than it is written. The cost of a bad name is paid by every future reader of the codebase. The rules below trade a few extra characters at write time for fast, unambiguous reads forever after.

---

## NM-001 — Names must reveal intent

A good name answers three questions without a comment: *why does this exist, what does it do, how is it used*.

**The smell:** a single-letter variable (`d`), an opaque abbreviation (`fltUsrLst`), or a generic word (`data`, `info`, `temp`) that forces the reader to chase the implementation to learn the meaning.

```
// Bad — reader has to trace `d` through the codebase
const d = computeElapsedDays(start, end);

// Good — the name answers "why" (only the variable changed; the function is the same)
const elapsedTimeInDays = computeElapsedDays(start, end);
```

```
// Bad
function filter(users) {
  return users.filter(u => u.s === 1);
}

// Good
function filterActiveUsers(users) {
  return users.filter(user => user.status === Status.Active);
}
```

**Apply:** if you find yourself writing a comment to explain a name, the name has failed — rename instead. If the comment would have read *"the elapsed time in days"*, the name should read `elapsedTimeInDays`.

**Exception:** loop counters `i, j, k` in a short loop scope and obvious short-lived locals (e.g. `e` for the parameter of a one-line lambda) are fine — the scope is small enough that the meaning is immediately visible.

---

## NM-002 — No disinformation

A name lies when it promises something it doesn't deliver. The two main forms:

**Wrong noun for the structure.** Calling a `Map` "accountList" is disinformation — *list* has a specific meaning to programmers (indexed sequence). The reader writes `accountList[0]` and gets the wrong thing. If it's a map, call it `accountsByEmail` or `accountIndex`.

**Names that differ by one character or look identical.**
- `getActiveUsers` vs `getActivatedUsers` — one word apart; auto-complete picks the wrong one half the time.
- Lowercase `l` and number `1`. Uppercase `O` and number `0`. Visually indistinguishable in many fonts.

**Apply:**
- The noun in the name must match the actual structure (`List`, `Set`, `Map`, `Queue`, `Iterator` mean what they say).
- If two identifiers in the same scope differ by only one character, rename one to be clearly distinct.
- Never name a variable `l`, `I`, `O`, or anything that visually collides with a digit.

---

## NM-003 — Meaningful distinctions only

If two things have different names, they must do genuinely different things. If you can't tell them apart from their names, neither can your reader.

**The smells:**

- **Number suffixes.** `data1`, `data2`, `data3` say nothing about how they differ. Replace with names that describe the actual roles: `rawData`, `sanitizedData`, `enrichedData`.
- **Noise words.** `Manager`, `Handler`, `Data`, `Info`, `Processor`, `Helper` are placeholders developers reach for when they don't have a better idea. `UserManager` vs `UserHandler` — which does which? Pick role-specific names: `UserAuthenticator`, `UserDirectory`, `UserNotificationDispatcher`.
- **Generic parameter names.** `function f(a, b, c)` — every parameter looks identical. Rename to describe their roles: `function transfer(fromAccount, toAccount, amount)`.

**Test:** show the names to a teammate without showing the code. If they can't predict the difference, the names are not making meaningful distinctions.

---

## NM-004 — Names must be pronounceable

If you can't say a name aloud, you can't discuss it in a code review or onboard a new hire who needs to ask about it. Programming is a social activity — names belong in human conversation.

```
// Bad — can't say it out loud
class DtaRcrd102 { ... }
const genymdhms = currentTimestamp();
const modymdhms = lastModifiedTimestamp();

// Good — sounds like English
class Customer { ... }
const generationTimestamp = currentTimestamp();
const modificationTimestamp = lastModifiedTimestamp();
```

**Apply:** if a name would survive being spoken in a meeting (*"Customer record one-oh-two…"* vs *"Data record one-oh-two"*), it's pronounceable. Acronym chains and consonant clusters fail this test.

**Acronyms that are themselves pronounceable** (HTTP, JSON, URL, SQL, API) are fine. The rule is about pronouncing the *name*, not banning acronyms.

---

## NM-005 — Name length must match scope

Wide-scope identifiers (module-level constants, exported functions, public classes) are read in many places far from their declaration. They need full descriptive names so each call site stands on its own.

Narrow-scope identifiers (loop counters, parameters of a tiny lambda) are read right next to where they're declared. A short name is fine — sometimes preferable, because length without purpose is just noise.

| Scope | Acceptable names |
|---|---|
| One-line lambda / 3-line block | `i`, `e`, `it`, `x` |
| Loop body | `i, j, k` for indices; `item` for the element |
| Short function (≤ 10 lines) local | `count`, `result`, `error` |
| Long function / method body | full descriptive names |
| Module / package / public API | full, searchable, unambiguous names |

**Searchability is the other half of this rule.** Constants like `7` and `5` are impossible to find in a codebase — they collide with file names, version numbers, and unrelated literals. Single-letter variable `e` is the worst — most common letter in English, useless to grep. The fix is the same: give them descriptive names so a search for them returns only relevant matches.

```
// Bad — what do 24 and 7 mean?
const totalHours = days * 24 * 7;

// Good — every value is named and searchable
const HOURS_PER_DAY = 24;
const DAYS_PER_WEEK = 7;
const HOURS_PER_WEEK = HOURS_PER_DAY * DAYS_PER_WEEK;
const totalHours = days * HOURS_PER_WEEK;
```

---

## NM-006 — No type-encoding in names (no Hungarian notation)

Encoding the type into the name (`strName`, `bIsActive`, `iCount`, `oUser`, `aList`) made sense in the 1990s when editors couldn't show you the type. They can now. The compiler catches type errors. The IDE shows the type on hover.

Encoding the type means writing the type twice — once where the compiler sees it, once in the name — and both can drift apart when refactoring. Strip the prefix; let the name describe the *intent*, not the *storage*.

```
// Bad
const strName = "Alice";
const bIsActive = true;
const iCount = 0;
const aUsers = [];

// Good
const name = "Alice";
const isActive = true;
const count = 0;
const users = [];
```

**Boolean naming convention** — booleans read better with a question prefix: `isActive`, `hasPermission`, `canEdit`, `shouldRetry`. That's a semantic prefix (asks a question), not a type prefix.

---

## NM-007 — No mental mapping

Don't make the reader remember what your abbreviations stand for. Every cryptic name adds an entry to the reader's mental lookup table, distracting from the actual logic.

```
// Bad — what are t, tx?
for (const t of transactions) {
  if (validate(t)) {
    process(t.tx);
  }
}

// Good — no translation required
for (const transaction of transactions) {
  if (isValid(transaction)) {
    process(transaction.id);
  }
}
```

**Apply:**
- Spell things out. `manager` over `mgr`. `controller` over `ctrl`. `transaction` over `tx`. The IDE will auto-complete; the readers will thank you.
- Two-letter math notation (`p, t, q` for "price, tax, quantity") is mental mapping. The formula is no shorter once you spell it out — `price + tax * quantity` reads identically to `p + t * q` — but only the spelled version is self-documenting.
- Common, universal abbreviations (`url`, `id`, `db`, `http`) are fine because every reader already has the mapping. The line is whether the abbreviation is universal in the field, not whether it's universal in your team.

---

## NM-008 — One word per concept

Pick one word for one abstract concept and stay with it. The smell is using `fetch`, `retrieve`, `get`, `load`, `read`, and `find` interchangeably across the codebase for what is *supposed to be* the same operation. The reader can't tell whether the variation is meaningful or arbitrary, and they reach for the wrong one when introducing a new method.

```ts
// Bad — same idea, three names
class UserService    { getUser(id) { ... } }
class OrderService   { fetchOrder(id) { ... } }
class ProductService { retrieveProduct(id) { ... } }

// Good — one verb for "load by ID"
class UserService    { findById(id) { ... } }
class OrderService   { findById(id) { ... } }
class ProductService { findById(id) { ... } }
```

**Apply:** the team picks a short verb table — *one word per concept* — and the whole codebase uses it. Typical choices:

| Concept | Pick one |
|---|---|
| Load by ID, may return null | `find` (returns `T \| null` / `Option<T>`) |
| Load by ID, must exist (throw if missing) | `get` (or `getOrThrow`) |
| List with filters / pagination | `list` or `query` |
| Persist a new entity | `create` |
| Persist an update | `update` or `save` (pick one) |
| Remove | `delete` (not `remove`, not `destroy` — pick one) |

**The corollary — one concept per word.** Don't reuse the same verb for genuinely different operations. If `add` means "append to a collection" everywhere, it must not silently also mean "create in the database" in one feature. Different operations get different verbs.

---

## NM-009 — Use solution-domain names *or* problem-domain names, deliberately

A name lives on a spectrum:

- **Problem-domain names** describe what the *business* sees: `Order`, `Customer`, `Invoice`, `Prescription`, `Appointment`.
- **Solution-domain names** describe what *programmers* see: `Visitor`, `Strategy`, `Observer`, `Repository`, `Adapter`, `Decorator`.

Both are legitimate when used *where they belong*.

**Prefer problem-domain names for the things the product actually has** — entities, use cases, capability folders. A folder named `appointments/` is more useful than one named `entities/`.

**Use solution-domain names only when you are genuinely using that pattern.** Calling a thing `OrderObserver` only makes sense if it actually implements the Observer pattern and a reader who knows the pattern will recognize the role from the name. A class named `OrderManager` claims a pattern (Manager) that doesn't exist — that's not a solution-domain name, that's a noise word (see NM-003).

**Apply:** when naming a new class or module, ask *whose vocabulary is this in?* If it's something a business analyst would recognize, use that word. If it's a pattern a programmer would recognize, use the pattern's name — *and ensure the class genuinely implements that pattern*.

---

## NM-010 — Use the established term; never coin a synonym

Every concept you name already has a name somewhere: in the business field the product serves, in the framework or protocol the code runs on, or in the language's standard library. Use that name. A coined word makes every reader translate it back to the term they already know, and a search for the known term never finds it.

**Before naming a concept, find its existing name, in this order:**

1. The project's own vocabulary — its specs, its glossary, and the names already in the codebase.
2. The vocabulary of the field the product serves, as its practitioners and its public APIs use it.
3. The vocabulary of the framework, protocol, or platform the code runs on.
4. Only when none of these has a term — a plain, descriptive name of your own (NM-001).

**A coined word in the codebase is not project vocabulary.** Step 1 counts a project name only when the project chose it on purpose — in a spec or glossary — or when a practitioner of the field or the framework would recognize it. A name that earlier code coined, and that fails the test below, is a smell to fix, not a term to copy. Copying it into a new file, or moving it into a new module, is a new naming choice and gets judged as one.

```
// Existing code — an earlier change coined "jot" for an invoice line
type InvoiceJot = { sku: string; quantity: number }

// Bad — a new module copies the coined word because it is "already in the codebase"
function totalJots(jots: InvoiceJot[]) { ... }

// Good — the new code uses the field's term, and the old name goes on the rename list
function lineItemsTotal(lineItems: LineItem[]) { ... }
```

**Smells:**

- A verb or noun no practitioner of the field would say for the concept.
- A field named after the code's mechanics instead of the value it holds.
- A word that already has a fixed meaning in the language or framework, reused for a different concept.
- One concept carrying two names across the layers of one feature.

```
// Bad — coined words a shipping clerk and an HTTP programmer would both have to decode
type Parcel = { boxGoneAt: Date; whereItGoes: Address }
class PageGrabber { grab(url) { ... } }

// Good — the words each field already uses
type Shipment = { shippedAt: Date; destination: Address }
class HttpClient { get(url) { ... } }
```

**Test:** show the name to someone who knows the field but has never seen this code. If they must ask what it means, rename it.

**Enforcement:** when the judges are enabled at install, a separate model judges every name a turn introduced against NM-001…NM-012 before the turn can end (`hooks/judge-names.py`), and returns the renames to apply. Review checks it in every case.

---

## NM-011 — Don't repeat context the name already sits in

A name is read inside its context: the application, the package, the folder path, the class. A word that context already says adds length and no meaning. When every name in an application carries the application's own name, the prefix stops telling one thing apart from another.

**The smells:**

- A prefix naming the application or product on its own components. In an invoicing app called Tally, `TallyButton`, `TallyHeader` and `TallyMenu` are a `Button`, a `Header` and a `Menu`. The Tally part is true of every file in the repository.
- A path that says one word twice or more. `billing/manage-billing/billing-form.tsx` says "billing" three times; `billing/manage-invoices/invoice-form.tsx` says each thing once.
- A file with the same name as the folder it sits in: `payroll/payroll.ts`. The folder already says payroll; the file must say which part of it.
- A field that repeats its type's name: `invoice.invoiceTotal` reads as `invoice.total`.
- A use-case or feature folder named after its parent plus a vague verb (`navigate-billing`, `handle-billing`), which says only that the folder belongs to its parent.

```
// Bad — the context is said again in every name
tally-shell/navigate-tally/components/tally-shell.tsx   → TallyShell, TallySidebar, TallyTopBar

// Good — the field's terms, each said once
app-shell/components/app-shell.tsx                      → AppShell, AppSidebar, SiteHeader
```

**Where the field already has a word, use it** (NM-010). Interface frameworks have names for the frame around every page, such as the app shell, the sidebar, the main navigation and the site header. Use those words, not the product name with a generic noun after it.

**Name a file by the part of its folder it holds.** For a file that would repeat its folder's name, look at what it does:

1. It holds one part: name it after that part.
2. It holds several parts that change for different reasons: split it and name each part (ST-008).
3. It is the only file in the folder: remove the folder and keep the file (`payroll.ts`).

Take the word from the request or the project's own documents first, then from the noun the file's main functions share. Then judge the word against the code, never by itself:

1. Say in one sentence what the file's functions do, in the words of the people who do that work.
2. Hide the code and read only the path. Would a reader expect those functions there?
3. Put the same word in an unrelated folder. If it would describe that folder's create, change and delete functions equally well, it names no part of this one.

No word is good or bad alone. `payroll/status.ts` is right when the file holds the states a payroll run moves through, and weak when it creates payslips.

When no word passes, ask the user. Once a name passes, keep it: a synonym is not an improvement. A project that needs exact words lists them in its own documents (NM-010).

```
// Bad — the first file says nothing the folder has not said
payroll/payroll.ts, payroll/payroll-tax.ts

// Good — each name says which part of payroll the file holds
payroll/payslips.ts, payroll/tax.ts
```

`index`, `main`, `core`, `service` and `types` are not the way out: they hide the content or name a kind of code (ST-001). The folder's front door stays `index.ts`, and holds re-exports only. Exempt are names the language or framework expects, such as a Go package's main file (`gin/gin.go`) or a component in its own component folder (`Button/Button.tsx`).

**Enforcement:** for TS/JS and Python, the write-time hook blocks a new file that has its folder's exact name (`hooks/_folder_name_checks.py`). The choice of name is a judgement, checked by the turn-end name judge when it is enabled, and in review.

**Keep a qualifier that tells two things apart.** `InvoiceTotal` next to `PaymentTotal` in one module keeps both prefixes, because each one separates a pair. The rule removes only a word that every name around it would carry too.

**Test:** remove the repeated word. If the name still says exactly which thing it is in its folder, the word was context, not meaning.

---

## NM-012 — No preposition at the end of a name

A name does not end in a preposition: `For`, `Of`, `By`, `With`, `From`, `To`, `In`, `On`, `At`. The arguments at the call site already say what the name is about, so the trailing word repeats them and adds nothing. The same applies in every casing: `For` in camelCase, `_for` in snake_case.

```
// Bad — the preposition points at an argument the call already shows
shippingCostFor(parcel)
discountOf(order)
findCustomerBy(email)
convertTo(currency, amount)

// Good — the noun or the verb carries the meaning; the arguments carry the rest
shippingCost(parcel)
discount(order)
findCustomer(email)
convert(amount, currency)
```

**Existing names are not a convention to copy.** When older code in the project uses this ending, a new name still follows this rule (a rule beats the project's convention). Leave the older names as they are until a change renames them on purpose.

**Out of scope:** names you do not declare, such as a standard-library or framework method (`indexOf`, `toBeInstanceOf`), a handler named after a framework's own event (NativeScript's `onNavigatingTo`), or a third-party API field.

**Exempt fields:** three kinds of data field keep their trailing preposition, because the preposition is part of an established term:

- A time field named `<past participle>At`, `<past participle>Until` or `valid`/`effective` + `From`/`Until`, such as `publishedAt`, `expiresAt`, `validUntil`. The ending says the value is a point in time.
- A field that carries a protocol or standard name, such as `inReplyTo` for the email `In-Reply-To` header.
- A field, parameter or variable whose whole name is an established term for the value it holds, such as `createdBy`, `assignedTo`, `sortBy`. A coined name gets no exemption: `boxGoneTo` is `destination`.

The exemption covers data only. A function or method name still follows the rule: `publishedAt` is a field, `publishedAt()` that computes a date is `publicationDate()`.

**Test:** delete the trailing preposition. If the call site still reads clearly with its arguments, the word was noise.

**Enforcement:** for TS/JS, the write-time hook blocks a declared function or method name that ends in a preposition (`hooks/_ts_name_checks.py`). Data and type names, and every other language, are checked by the turn-end name judge when it is enabled, and in review.
