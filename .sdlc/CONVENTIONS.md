# SDLC Conventions

Single source of truth for paths, enforcement, code shape, EARS, IDs, and approvals. Every `sdlc-*` skill points here instead of restating rules.

## Running the CLI

Skills call `sdlc <command>` for everything deterministic; `sdlc show <asset>` prints a shipped file (`CONVENTIONS.md`, `ANNOTATION.md`, `templates/spec.md`, `map/MAP.md`) before the project has a copy. the CLI is the only part of this method that is not a prompt. It is one installable package (`pipx install zrb-sdlc-skill`, or `pipx install <this plugin's repository>`) and it ships the asset bundle it scaffolds from.

Install it once. Every command — `init`, `validate`, `check`, `key claim`, `promote`, `ratchet update`, `implement`, `review` — needs it. Nothing is copied into `.sdlc/` except the project-owned files in the table below: there is no per-project engine to refresh, and no second copy to drift.

## Artifact paths

| Artifact | Path | Template |
|----------|------|----------|
| Docs root | `.sdlc/docs/` (override via `layout.docs_root` in `.sdlc/config.json`) | — |
| Steering docs | `{docs_root}/{product,tech,test-strategy}.md`, root `AGENTS.md` | `product.md`, `tech.md`, `test-strategy.md`, `agents.md` |
| Architecture & ADRs | `{docs_root}/architecture.md`, `{docs_root}/adr/ADR-{N}.md` | `architecture.md`, `adr.md` |
| Rules (constitution) | `.sdlc/rules.md` | `rules.md` |
| Requirements | `.sdlc/requirements/{problem-brief,entity-dictionary}.md` | `problem-brief.md`, `entity-dictionary.md` |
| Feature spec & deltas | `.sdlc/specs/<slug>/{spec,quickfix-{ts},drift-report-{ts}}.md` | `spec.md`, `quickfix.md`, `drift-report.md` |
| Review reports | `.sdlc/reviews/<slug>/report-{ts}.md` | `review-report.md` |
| Tooling & claims | `.sdlc/{CONVENTIONS,ANNOTATION}.md`, `config.json`, `ratchet.json`, `keys/<KEY>` | — |
| Weeds | `.sdlc/weeds.json` | — |
| Code map | `.sdlc/map/{MAP.md,map.json,pages/,templates/,scripts/}` | `sdlc map init` |

Templates in `.sdlc/templates/` are project-owned; `sdlc init` never overwrites them or `.sdlc/config.json`.

## Map pages

`.sdlc/` owns **intent** (`{docs_root}/architecture.md`); a map owns **what is running** and lives under `.sdlc/map/` (`pages/`, `MAP.md`, `map.json`, `scripts/`). `sdlc map init` installs that bundle once and never overwrites; `sdlc map check` runs the four checkers and the `--self-test` pass. Where both exist, `architecture.md` wins on intent and map pages link ADRs rather than restating them. `/sdlc-tend` may add at most one `PLANT`-tested `.sdlc/map/scripts/check_<invariant>.py` per run and list it in `.sdlc/map/map.json` → `checkers`.

## Enforcement hierarchy

Prefer the strongest deterministic layer; keep `.sdlc/rules.md` short so prose never crowds out attention:

1. **Code & API design (paved road)** — make banned patterns structurally impossible and name the replacement.
2. **Deterministic static gate** — `sdlc check`, compiler/types, project linters, or `.sdlc/map/scripts/check_<invariant>.py`.
3. **Executable verification** — unit, integration, property-based, and runtime checks in `test-strategy.md`.
4. **Prose rule (`.sdlc/rules.md`)** — last resort, for genuine judgement calls only.

`sdlc check --with-tests` runs `commands.test`, `commands.lint` and `commands.runtime_verify`; when one names a program that is not on `PATH`, the finding says which program and how to install it, and an empty `commands.test` is a `tests-missing` warning — asking for tests and running none is the one result a green gate must not hide. Separately, every whole-project `sdlc check` — with or without `--with-tests` — recommends the detected stack's linter and its install line when `commands.lint` is empty, so the gap is visible before the first test run.

## Weeds

A weed is one correction recorded as state: the symptom, the `file:line` that showed it, and the gate that now prevents it. It is how "fix the pattern, not the instance" survives the next session.

- `sdlc weed add "<symptom>" --evidence <file:line> --gate <check>` records one; a duplicate symptom is refused and its id named.
- `sdlc weed list [--status open\|pruned]` shows the register; `sdlc weed close <id>` marks one pruned only after its gate fails on the old pattern and the pattern is gone.
- `sdlc check` reports `garden-debt` with the open count. A closed weed keeps its record; nothing is deleted.
- A comment that excuses the code (`for now`, `temporary`, `workaround`, `should be fine`, `probably`, `in theory`) is a `comment-excuse` finding: fix the root cause or record a weed.

## Code shape

What writers follow and reviewers check (numeric caps in `.sdlc/config.json` → `shape`; brownfield baselines in `.sdlc/ratchet.json`):

- **Size:** keep files readable in one sitting (`shape.max_file_lines`, `shape.max_requirements_per_file`, `shape.max_document_lines`); split by responsibility.
- **Hierarchy & layout:** directories name responsibilities top-down. Declare the feature tree in `spec.md` → `## Code Layout`; stay within `shape.max_files_per_directory` source files; never invent a new top-level root.
- **Public above private:** define public entry points, classes, and exported functions above `_private` helpers, and a caller above the callee it calls.
- **Names:** follow [S-I-D](https://github.com/kettanaito/naming-cheatsheet) (Short, Intuitive, Descriptive) and A/HC/LC (`prefix? + action + high context + low context?`). Avoid contractions and duplicated context; keep language idioms (`i`, `err`, `ctx`). Use the entity dictionary's `## Vocabulary` table: a function, method, class, parameter or variable name that contains a word listed under `Not` is a `naming-glossary` finding.
- **Comments:** explain non-obvious constraints (*why*), never *how* or workaround excuses. Traceability tags (`SPEC:`, `IMPLEMENTS:`, `COVERS:`, `@sdlc`, `@sdlc-adr`) are one-line metadata, never prose.

Each limit has a reason, so a writer can tell a real violation from a number they could tune:

| Limit | Default | Why that number |
|-------|---------|-----------------|
| `max_file_lines` | 300 | A screen shows ~60 lines; 300 is five screens, the point where "scroll to find it" beats "split it". |
| `max_function_lines` | 50 | A function you cannot read in one screen is one you reason about in pieces, and the pieces are where the bug hides. |
| `max_document_lines` | 250 | Past 250 lines a document needs its own table of contents to be navigable, and the writer did not give it one. |
| `max_requirements_per_spec` | 10 | Ten requirements is about one capability; more means the slug names two things. |
| `max_files_per_directory` | 10 | A directory you cannot scan by name needs subdirectories that say what is inside. |
| `max_comment_ratio` | 0.25 | Above one comment per four code lines, the comments are usually narrating the code. |

**Fan-out counts source files only.** Documentation keeps its hierarchy in the paths fixed above (`docs/`, `adr/`, `specs/<slug>/`, `reviews/<slug>/`), so a flat `adr/` directory is the convention working, not a violation. A flat *source* directory is the problem the limit exists for.

**Why it reads better:** a reader meets the entry point first and decides whether to keep going; the helpers come after, because they only matter once the entry point has been read. `sdlc check` parses that order in Python, Go, JS/TS, Rust and Java/C#/Kotlin; for any other language, wire the stack's member-ordering rule under `commands`.

| Instead of | Write |
|---|---|
| `get_user_by_id()` | `findUserById()` — verb first, then the specific thing |
| `user_exists()` | `isUserPresent()` — a bool reads as a question |
| `utils.py`, `helpers.py`, `common.py` | `parse_headers.py`, `retry_policy.py` — name the responsibility |
| `process(data)` | `normalizeInvoiceRows(rows)` — say what happens to what |
| `do_stuff()`, `handle()` | `applyRetryPolicy(attempt)` — no verb without an object |
| `usr`, `msg`, `btn`, `val` | `user`, `message`, `button`, `value` — no contractions |
| `UserService.get_user_service_user()` | `UserService.findUser()` — do not repeat the owner in the name |

## Legacy layout

Detect **by content, never by directory name** (case-sensitive):

1. **Conclusive markers:** `docs/adr/ADR-*.md`; root `rules.md` containing `RULE-`; `specs/<slug>/spec.md` (or `requirements.md` + `design.md`); `requirements/{problem-brief,entity-dictionary}.md`; `docs/{product,tech,test-strategy}.md`; or any `@sdlc`, `IMPLEMENTS:`, `COVERS:` tag in code.
2. **Weak marker:** `docs/architecture.md` referencing `.sdlc/`, `ADR-<n>`, `RULE-<n>`, `US-<n>`, `AC-<n>`, `NFR-<n>`, or `Feature Key`. **On its own it is not evidence** (MkDocs/Docusaurus emit that filename).

Routing: no scaffolding → `/sdlc-init`; already under `.sdlc/` → `/sdlc-init` (brownfield); legacy markers confirmed → `/sdlc-init` (scaffolding only), then `/sdlc-adopt` (relocates and finishes setup).

## File roles & exemptions

`sdlc check` classifies files as **source**, **test** (by path component/stem, never substring), or **doc** (never scanned). `.sdlc/config.json` extends built-in defaults (`layout`, `headings`, `comments`, `gate`, `scan`, `shape`, `agent`, `commands`).

- `IMPLEMENTS:` counts only in real comments in **source** files; `COVERS:` only in **test** files.
- Exemptions work **only** via explicit headings in `spec.md`: `## NFRs Validated Outside Code` (`NFR-*` only) or `## Requirements With No In-Code Verification` (`REQ-*` only). Both are reported as `outside-code` INFO every run.

## Feature slugs, EARS & IDs

- **Slug:** lowercase kebab-case (`[a-z0-9-]`), stable once referenced.
- **Canonical EARS (uppercase keywords, one SHALL per requirement, no vague terms):**
  - Ubiquitous: `The <system> SHALL <response>.`
  - Event: `WHEN <trigger>, the <system> SHALL <response>.`
  - State: `WHILE <state>, the <system> SHALL <response>.`
  - Optional: `WHERE <feature>, the <system> SHALL <response>.`
  - Unwanted: `IF <condition>, THEN the <system> SHALL <response>.`
- **IDs & tags:** each spec declares `**Feature Key:** <KEY>` (`[A-Z][A-Z0-9_-]*`, claimed via `sdlc key claim <KEY> <slug>`). Tags use `KEY:REQ-NNN` per `.sdlc/ANNOTATION.md`. IDs are immutable; retire in place as ``- `REQ-NNN` (AC-NNN): REMOVED (YYYY-MM-DD) — reason``.
- **CI gate:** `sdlc check --strict` (or `sdlc validate --strict` for traceability alone). Exit `0` clean, `1` warnings under `--strict`, `2` errors. Text output groups repeated INFO findings by check; `--verbose` prints each, and `--json` always carries them all.

## Parallel sessions

- **Parallel-safe (use git worktrees):** `.sdlc/specs/<slug>/**`, `.sdlc/keys/<KEY>`, and that feature's source/tests. Verify `sdlc check --strict` is green on one feature before parallelizing.
- **Single-writer:** `.sdlc/requirements/*`, `.sdlc/rules.md`, `{docs_root}/**`, `.sdlc/CONVENTIONS.md`, `.sdlc/config.json`, `.sdlc/weeds.json`, `.sdlc/map/`.

## Session handoff

Every skill ends with a paste-ready **action block** with literal slugs resolved (never `<slug>`), listing only artifact-supported next steps:

```
Next:
  [ ] /sdlc-implement user-auth     spec ready
```

## Review independence

An `APPROVE` from the session that wrote the code is invalid. `sdlc review <slug>` enforces this in code by spawning an isolated fresh-context reviewer, and fingerprints the worktree before and after: a reviewer that changes it is a `Reviewer Isolation` FAIL and `REQUEST CHANGES`, and a project with no git caps isolation at PARTIAL (verdict `COMMENT`). When reviewing interactively in chat, ask whether the current session wrote or resumed the implementation (`/sdlc-implement`, `/sdlc-quickfix`, `/sdlc-adopt` Mode C); if so or uncertain, cap the verdict at `COMMENT`.

## Dates & approval tiers

Obtain dates from `date +%Y-%m-%d` (`{{TODAY}}`) and `date -u +%Y-%m-%dT%H-%M-%SZ` (`{{TIMESTAMP}}`) — never guess.

- **Tier 1 (per-item affirmative):** modifying rules, superseding ADRs, overwriting specs, moving files, adding a checker.
- **Tier 2 (batched affirmative):** first-time document or spec generation, implementation delegation.
- **Tier 3 (no approval):** read-only analysis, `sdlc check`, review reports.
