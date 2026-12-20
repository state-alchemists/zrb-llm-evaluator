# zrb-llm-evaluator

## In one paragraph

`zrb-llm-evaluator` is a local Python CLI and async orchestrator that executes N models x M test cases x T trials against pluggable agent CLIs (`zrb`, `claude-code`, `opencode`, or custom adapters) via subprocesses, grades each isolated trial workdir with user-supplied validators, streams atomic JSON results for resume, and renders deterministic Markdown reports. Design intent and decisions live in [architecture.md](../../../docs/architecture.md) and ADRs `ADR-1`–`ADR-9`; this page records what is currently running.

## How it works

### The shape

- `src/zrb_llm_evaluator/cli.py` — Typer CLI surface (`run`, `list`, `report`).
- `src/zrb_llm_evaluator/runner.py` — async `WorkSteward`, `TrialRunner`, `ResumeManager`, process-group timeout kills, and atomic persistence.
- `src/zrb_llm_evaluator/cli_adapters.py` — `resolve_cli_adapter` and built-in `ZrbCliAdapter`, `ClaudeCodeCliAdapter`, `OpencodeCliAdapter`.
- `src/zrb_llm_evaluator/loader.py` & `src/zrb_llm_evaluator/protocols.py` — test-case loading and `@runtime_checkable` `ValidatorProtocol` / `CliAdapter`.
- `src/zrb_llm_evaluator/cost_parser.py` — usage JSONL / `💸` cost parsing, history trace extraction, console fallback, and `detect_provider_error`.
- `src/zrb_llm_evaluator/reporter.py` & `src/zrb_llm_evaluator/models.py` — Pydantic v2 domain models and deterministic Markdown/JSON report rendering.

### The seams

- **Runner ↔ CLI under test:** all CLI-specific argv, env, history, and usage parsing crosses `CliAdapter` (`src/zrb_llm_evaluator/protocols.py`); enforced by `resolve_cli_adapter` (`src/zrb_llm_evaluator/cli_adapters.py`) and `tests/experiment-runner/test_no_zrb_import.py`.
- **Runner ↔ User test cases:** dynamic import in `_import_validator` (`src/zrb_llm_evaluator/loader.py`) enforces `ValidatorProtocol` before any trial starts.
- **Subprocess ↔ Evaluation artifacts:** `TrialRunner` (`src/zrb_llm_evaluator/runner.py`) runs the child in `<cell_dir>/workdir/` while keeping `stdout.log`, `history/`, and `notes/` as siblings ([ADR-7](../../../docs/adr/ADR-7.md)); enforced by `tests/experiment-runner/test_workdir_isolation.py`.
- **Persistence ↔ Reporter:** `generate_markdown_report` (`src/zrb_llm_evaluator/reporter.py`) computes aggregates on render only, leaving `results.json` unchanged ([ADR-9](../../../docs/adr/ADR-9.md)); enforced by `tests/report-aggregate/test_reporter_aggregate.py`.

### The trails

- [`zrb-llm-evaluator run`](../stories/run-experiment.md) — full experiment execution, resume, validation, and report generation.
- [`zrb-llm-evaluator report`](../stories/regenerate-report.md) — re-render deterministic `<dir>/report.md` from `<dir>/experiment.json`.
- [`zrb-llm-evaluator list`](../stories/list-results.md) — print a fixed-width trial summary from `<dir>/results.json`.

### The bog — invariants

| Invariant | What enforces it | Where |
| --- | --- | --- |
| Never import `zrb` internals in runner/adapters (`RULE-005`) | Subprocess import test `TestNoZrbImport` | `tests/experiment-runner/test_no_zrb_import.py` |
| Public APIs strictly typed (`RULE-002`, `RULE-008`) | `mypy --strict src/` (`pyproject.toml`) | `src/zrb_llm_evaluator/` |
| No `print()` in library code (`RULE-011`) | `ruff` rule `T201` (`pyproject.toml`) | `src/zrb_llm_evaluator/` |
| Subprocess cwd isolated in `<cell_dir>/workdir/` ([ADR-7](../../../docs/adr/ADR-7.md)) | Isolation suite `TestSubprocessCwdIsNestedWorkdir`, `TestMetadataFilesNeverStaged` (`tests/experiment-runner/test_workdir_isolation.py`) | `src/zrb_llm_evaluator/runner.py`, `TrialRunner` |
| Atomic JSON writes via temp file + `os.replace` ([ADR-6](../../../docs/adr/ADR-6.md)) | Unit tests in `tests/experiment-runner/test_runner.py` | `src/zrb_llm_evaluator/runner.py`, `ResumeManager` |
| Async-only concurrency — no `threading`/`multiprocessing` (`RULE-012`) | nothing enforces it (prose rule in `.sdlc/rules.md` only) | `src/zrb_llm_evaluator/runner.py`, `WorkSteward` |

### The deadfall

- `_last_json_object` in `src/zrb_llm_evaluator/cli_adapters.py` — unreferenced helper (0 callers across `src/` and `tests/`).
- `tests/evaluator/` — empty directory left over from the retired `evaluator` spec.
- `.sdlc/specs/evaluator/spec.md` — retired in place (all requirements superseded by `.sdlc/specs/experiment-runner/spec.md` and `.sdlc/specs/report-aggregate/spec.md`).

## Diagram

```mermaid
flowchart LR
    CLI(["cli.py: run / list / report"]) --> Loader["loader.py (TestCase + ValidatorProtocol)"]
    CLI --> Adapters["cli_adapters.py (CliAdapter)"]
    CLI --> Runner["runner.py (WorkSteward + TrialRunner + ResumeManager)"]
    Runner --> Adapters
    Runner --> Parser["cost_parser.py (usage, trace, provider_error)"]
    CLI --> Reporter["reporter.py (Markdown + JSON)"]
    Runner --> Models["models.py (Pydantic v2)"]
    Reporter --> Models
    Adapters --> Models
```

## Where it lives

| What | Repository | Path |
| --- | --- | --- |
| Package entry & exports | zrb-llm-evaluator | `src/zrb_llm_evaluator/__init__.py` |
| Typer CLI | zrb-llm-evaluator | `src/zrb_llm_evaluator/cli.py` |
| Runner & resume state | zrb-llm-evaluator | `src/zrb_llm_evaluator/runner.py` |
| CLI adapters | zrb-llm-evaluator | `src/zrb_llm_evaluator/cli_adapters.py` |
| Cost & trace parsers | zrb-llm-evaluator | `src/zrb_llm_evaluator/cost_parser.py` |
| Test-case loader | zrb-llm-evaluator | `src/zrb_llm_evaluator/loader.py` |
| Protocols & models | zrb-llm-evaluator | `src/zrb_llm_evaluator/protocols.py` |
| Report generators | zrb-llm-evaluator | `src/zrb_llm_evaluator/reporter.py` |
| Architecture & ADRs (intent) | zrb-llm-evaluator | `.sdlc/docs/architecture.md` |

## What breaks if you change it

| Change | What happens | How you would find out |
| --- | --- | --- |
| Breaking module dependency order in `src/zrb_llm_evaluator/` | Violates `## Code Layout` in `.sdlc/specs/experiment-runner/spec.md` | `sdlc check` reports `layout-dependency` or `import-cycle` |
| Changing `ZrbCliAdapter` `build_env` (`src/zrb_llm_evaluator/cli_adapters.py`) env var suffix (`_LLM_USAGE_DIR`) | zrb 4.x usage logs leak to `~/.zrb/` and `parse_usage_log` (`src/zrb_llm_evaluator/cost_parser.py`) returns zeros | `tests/experiment-runner/test_runner.py` and `tests/experiment-runner/test_cli_adapters.py` fail |
| Changing `TrialResult` field names or defaults | Breaks resume of existing `<output_dir>/results.json` and golden report snapshots | `tests/experiment-runner/test_models.py` and `tests/report-aggregate/test_reporter_aggregate.py` fail |
| Adding `## Stability` / `## Leaderboard` edits without checking `report-aggregate` | Aggregate ordering or determinism regresses | `tests/report-aggregate/test_reporter_aggregate.py` fails |

## Unverified

- **Nothing enforces `RULE-012` (no `threading` or `multiprocessing` imports in `src/zrb_llm_evaluator/`) automatically.** Settle: `grep -rn -E "import (threading|multiprocessing)|from (threading|multiprocessing)" src/`.
- **No automated CI pipeline runs the test, lint, type, or map gates on push/PR.** Settle: `poetry run pytest && poetry run ruff check && poetry run mypy src/ && sdlc map check`.
