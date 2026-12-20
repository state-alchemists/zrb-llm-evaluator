# Re-generating a report (`zrb-llm-evaluator report`) — a story

## In one paragraph

A report regeneration enters at `report` in `src/zrb_llm_evaluator/cli.py`, loads `<dir>/experiment.json` into a validated `Experiment` model without re-running any trials or reading `<dir>/results.json`, and calls `generate_markdown_report` in `src/zrb_llm_evaluator/reporter.py` to sort trials, compute per-case bold extrema and all eight aggregate sections in one pass, and write a byte-deterministic `<dir>/report.md`.

## How it works

### Where it enters

- CLI command `zrb-llm-evaluator report` wired by `pyproject.toml` to `report` in `src/zrb_llm_evaluator/cli.py`.

### What comes in

- Optional flag `--dir` (default `./out`) pointing at an experiment output directory that contains `<dir>/experiment.json`.

### The hops

| Hop | What it decides | Where it is decided |
| --- | --- | --- |
| Check envelope presence | Exits with code `1` if `<dir>/experiment.json` is missing | `src/zrb_llm_evaluator/cli.py`, `report` |
| Parse & validate envelope | Decodes JSON and validates schema into `Experiment` (corrupt JSON or invalid schema fails non-zero) | `src/zrb_llm_evaluator/cli.py`, `report`; `src/zrb_llm_evaluator/models.py`, `Experiment` |
| Sort & find bold extrema | Sorts trials by `(model, test_case, trial_index)` ASC and computes per-case min/max extrema across `PASS`/`EXCELLENT` only | `src/zrb_llm_evaluator/reporter.py`, `_trial_sort_key`, `_compute_best_metrics_by_case` |
| Collect aggregates | Accumulates overall, per-model, per-case, per-cell, token, score, and failing buckets in one O(T) pass | `src/zrb_llm_evaluator/reporter.py`, `_collect_aggregates`, `_AggregateBuckets` |
| Render aggregate sections | Emits Overall Status, Leaderboard, By Model, Efficiency, By Test Case, Grid, Stability (multi-trial only), and Failing / Timeout Trials | `src/zrb_llm_evaluator/reporter.py`, `_render_overall_status`, `_render_leaderboard`, `_render_by_model`, `_render_efficiency`, `_render_by_test_case`, `_render_grid`, `_render_stability`, `_render_failing` |
| Render summary, details & write | Emits sorted `Summary` rows with bold best metrics and `Per-Trial Details`, derives header timestamp from `completed_at` or `started_at`, writes `<dir>/report.md` via `write_text` | `src/zrb_llm_evaluator/reporter.py`, `_render_summary_row`, `generate_markdown_report` |

### What is code, and what is your policy

| The reader can change | Whether it is code or policy |
| --- | --- |
| Section order, status icons (`_STATUS_ICONS`), bold eligibility (`_BOLD_ELIGIBLE_STATUSES`), and Markdown formatting | **code** — `src/zrb_llm_evaluator/reporter.py` |
| Which experiment directory is re-rendered | **policy** — `--dir` option passed to `report` in `src/zrb_llm_evaluator/cli.py` |

### What goes out

- `<dir>/report.md` (pure Markdown, byte-identical across repeated runs on the same `Experiment`) and one confirmation line printed to stdout.

## Diagram

```mermaid
flowchart TD
    A(["zrb-llm-evaluator report --dir DIR"]) --> B["cli.py: report checks experiment.json"]
    B --> C["models.py: Experiment.model_validate"]
    C --> D["reporter.py: generate_markdown_report"]
    D --> E["_trial_sort_key & _compute_best_metrics_by_case"]
    E --> F["_collect_aggregates (single pass)"]
    F --> G["Render 8 aggregate sections + Summary + Per-Trial Details"]
    G --> H(["DIR/report.md"])
```

## Where it lives

| What | Repository | Path |
| --- | --- | --- |
| CLI `report` subcommand | zrb-llm-evaluator | `src/zrb_llm_evaluator/cli.py` |
| `Experiment` & `Report` models | zrb-llm-evaluator | `src/zrb_llm_evaluator/models.py` |
| Markdown report generator & renderers | zrb-llm-evaluator | `src/zrb_llm_evaluator/reporter.py` |
| CLI happy/corrupt tests | zrb-llm-evaluator | `tests/experiment-runner/test_cli.py` |
| Aggregate & determinism tests | zrb-llm-evaluator | `tests/report-aggregate/test_reporter_aggregate.py` |

## What breaks if you change it

| Change | What happens | How you would find out |
| --- | --- | --- |
| Using wall-clock time for the `Generated` header in `generate_markdown_report` (`src/zrb_llm_evaluator/reporter.py`) | Repeated renders are no longer byte-identical | `tests/report-aggregate/test_reporter_aggregate.py` (`test_whole_report_byte_identical_on_rerender`) fails |
| Including `FAIL`/`TIMEOUT`/`ERROR` trials in `_compute_best_metrics_by_case` (`src/zrb_llm_evaluator/reporter.py`) | Fast failures steal bold highlights from passing trials ([ADR-8](../../../docs/adr/ADR-8.md)) | `tests/experiment-runner/test_report_rendering.py` fails |
| Changing aggregate section headers or column layouts in `src/zrb_llm_evaluator/reporter.py` | Breaks [ADR-9](../../../docs/adr/ADR-9.md) contracts and golden expectations | `tests/report-aggregate/test_reporter_aggregate.py` fails |
| Making `report` read `<dir>/results.json` instead of `<dir>/experiment.json` | Loses `Experiment` metadata (`id`, `config`, `started_at`, `completed_at`, `cli_version` in `src/zrb_llm_evaluator/models.py`) | `tests/experiment-runner/test_cli.py` (`test_report_happy_path`) fails |

## Unverified

- **`generate_markdown_report` (`src/zrb_llm_evaluator/reporter.py`) writes `<dir>/report.md` directly via `write_text` rather than atomic temp-file + `os.replace`, so an interrupted write could leave a truncated Markdown file (unlike `generate_json_report`).** Settle: inspect `generate_markdown_report` in `src/zrb_llm_evaluator/reporter.py`.
