# Running an experiment (`zrb-llm-evaluator run`) — a story

## In one paragraph

A run enters at `run` in `src/zrb_llm_evaluator/cli.py`, which resolves one `CliAdapter`, validates `ExperimentConfig`, and loads every test case before starting any subprocess; it then hands off to `run_experiment` in `src/zrb_llm_evaluator/runner.py`, which resumes any terminal cells from `<output_dir>/results.json`, schedules pending `(model, test_case, trial_index)` cells through `WorkSteward` and `TrialRunner` inside isolated `<cell_dir>/workdir/` directories, atomically persists each `TrialResult`, and finally renders `<output_dir>/experiment.json` and `<output_dir>/report.md`.

## How it works

### Where it enters

- CLI command `zrb-llm-evaluator run` wired by `pyproject.toml` (`zrb-llm-evaluator.cli:app`) to `run` in `src/zrb_llm_evaluator/cli.py`.

### What comes in

- Required options: `--models` (comma-separated `provider:name`), `--test-cases` (comma-separated directories containing instruction and validator files).
- Optional options: `--trials` (default `3`), `--parallelism` (default `4`), `--timeout` (default `300`), `--cli-name`, `--env-prefix` (default `ZRB`), `--cli-template` (default `zrb`), `--output-dir`, `--honor-verification-marker` (default `False`).

### The hops

| Hop | What it decides | Where it is decided |
| --- | --- | --- |
| Resolve adapter | Built-in (`zrb`, `claude-code`, `opencode`) or dotted import path; fails fast on bad template | `src/zrb_llm_evaluator/cli_adapters.py`, `resolve_cli_adapter` |
| Validate config | Enforces `provider:name` format, min ranges, default `cli_name`, and CLI version probe | `src/zrb_llm_evaluator/models.py`, `ExperimentConfig`; `src/zrb_llm_evaluator/cli.py`, `_get_cli_version` |
| Load test cases | Reads instruction, binds `<case>/workdir`, dynamically imports validator and checks `ValidatorProtocol` | `src/zrb_llm_evaluator/loader.py`, `load_test_cases`, `_import_validator` |
| Load resume state | Reads prior `<output_dir>/results.json` and preserves experiment `id`/`started_at` from `<output_dir>/experiment.json` | `src/zrb_llm_evaluator/runner.py`, `ResumeManager`, `_load_or_init_experiment` |
| Plan & schedule cells | Cartesian product `models x test_cases x trials`, skips `TERMINAL_STATUSES`, gates concurrency via `asyncio.Semaphore` | `src/zrb_llm_evaluator/runner.py`, `build_cell_plan`, `WorkSteward` |
| Stage & run subprocess | Wipes stale `<cell_dir>`, copies `<case>/workdir` into `<cell_dir>/workdir/`, builds argv/env via `CliAdapter`, runs with `start_new_session=True`, streams stdout/stderr to `<cell_dir>/stdout.log` | `src/zrb_llm_evaluator/runner.py`, `TrialRunner`; `src/zrb_llm_evaluator/cli_adapters.py`, `ZrbCliAdapter` |
| Monitor & timeout kill | Polls log growth (`stdout_idle_seconds`); on expiry kills whole process group (`os.killpg` + `SIGKILL`), snapshots history, runs forensic `_validate_after_timeout` | `src/zrb_llm_evaluator/runner.py`, `_wait_tracking_output`, `_snapshot_history_if_missing`, `_validate_after_timeout` |
| Parse, validate & persist | Parses usage (`parse_usage`), checks optional `VERIFICATION_RESULT:` marker, builds `TrialTrace`, calls `ValidatorProtocol` `validate`, extracts tool calls & `provider_error`, atomically flushes results | `src/zrb_llm_evaluator/cost_parser.py`, `parse_usage_log`, `parse_cost_summary`, `build_trial_trace`, `detect_provider_error`; `src/zrb_llm_evaluator/protocols.py`; `src/zrb_llm_evaluator/runner.py`, `ResumeManager` |
| Render reports | Atomically writes `<output_dir>/experiment.json` and deterministic `<output_dir>/report.md` (8 aggregate sections, summary, per-trial details) | `src/zrb_llm_evaluator/reporter.py`, `generate_json_report`, `generate_markdown_report` |

### What is code, and what is your policy

| The reader can change | Whether it is code or policy |
| --- | --- |
| Built-in CLI flags, env vars, and JSON/stream parsers | **code** — `ZrbCliAdapter`, `ClaudeCodeCliAdapter`, `OpencodeCliAdapter` in `src/zrb_llm_evaluator/cli_adapters.py` |
| Per-trial directory layout (`workdir/`, `history/`, `notes/`, `stdout.log`) and timeout process-group kill | **code** — `TrialRunner` in `src/zrb_llm_evaluator/runner.py` |
| Models, test cases, trials, parallelism, timeout, adapter choice, and marker opt-in | **policy** — CLI flags passed to `run` in `src/zrb_llm_evaluator/cli.py` |
| Pass/fail grading logic and staged seed files | **policy** — user-supplied test-case directory (`instruction.txt`, `validator.py`, optional `workdir/`) |

### What goes out

- `<output_dir>/<model_safe>/<test_case>/trial-<N>/`: `workdir/` (subprocess cwd), `stdout.log`, `history/<session>.json`, `notes/` (zrb usage JSONL).
- `<output_dir>/results.json` (updated atomically after every completed trial), `<output_dir>/experiment.json`, and `<output_dir>/report.md`.

## Diagram

```mermaid
flowchart TD
    A(["zrb-llm-evaluator run"]) --> B["cli.py: run -> resolve_cli_adapter & load_test_cases"]
    B --> C["runner.py: run_experiment -> ResumeManager.load"]
    C --> D["WorkSteward.run_all (Semaphore + build_cell_plan)"]
    D --> E["TrialRunner.run (isolated workdir + subprocess)"]
    E --> F{"Timed out?"}
    F -- Yes --> G["os.killpg SIGKILL + snapshot + forensic validate"]
    F -- No --> H["parse_usage + build_trial_trace + validator.validate"]
    G --> I["ResumeManager.append (atomic results.json)"]
    H --> I
    I --> J["reporter.py: generate_json_report & generate_markdown_report"]
    J --> K(["results.json, experiment.json, report.md"])
```

## Where it lives

| What | Repository | Path |
| --- | --- | --- |
| CLI entry point | zrb-llm-evaluator | `src/zrb_llm_evaluator/cli.py` |
| Adapter resolution & built-in adapters | zrb-llm-evaluator | `src/zrb_llm_evaluator/cli_adapters.py` |
| Test-case & validator loader | zrb-llm-evaluator | `src/zrb_llm_evaluator/loader.py` |
| Pydantic models & config validation | zrb-llm-evaluator | `src/zrb_llm_evaluator/models.py` |
| Protocols (`ValidatorProtocol`, `CliAdapter`) | zrb-llm-evaluator | `src/zrb_llm_evaluator/protocols.py` |
| Async runner, timeout kill & resume | zrb-llm-evaluator | `src/zrb_llm_evaluator/runner.py` |
| Usage, trace & provider-error parsers | zrb-llm-evaluator | `src/zrb_llm_evaluator/cost_parser.py` |
| Markdown & JSON report generators | zrb-llm-evaluator | `src/zrb_llm_evaluator/reporter.py` |

## What breaks if you change it

| Change | What happens | How you would find out |
| --- | --- | --- |
| Changing `TrialRunner` cwd or artifact paths | LLM sees `stdout.log`/`history/` or `validator.py`, contaminating evaluation ([ADR-7](../../../docs/adr/ADR-7.md)) | `tests/experiment-runner/test_workdir_isolation.py` fails |
| Dropping `start_new_session=True` or `os.killpg` | Child LLM workers survive timeout kills | `tests/experiment-runner/test_runner.py` (`test_timeout_kills_whole_process_group`) fails |
| Adding a required method to `CliAdapter` without updating `_REQUIRED_METHODS` in `src/zrb_llm_evaluator/cli_adapters.py` | Broken custom adapters slip past load-time validation and fail mid-run | `tests/experiment-runner/test_cli_adapters.py` fails |
| Importing `zrb` inside `src/zrb_llm_evaluator/` | Violates `RULE-005` and breaks white-label/non-zrb usage | `tests/experiment-runner/test_no_zrb_import.py` fails |
| Reading wall-clock time in `generate_markdown_report` | Reports stop being byte-identical on re-render | `tests/report-aggregate/test_reporter_aggregate.py` (`test_whole_report_byte_identical_on_rerender`) fails |

## Unverified

- **Live subprocess end-to-end runs against real `zrb`, `claude`, and `opencode` binaries are not executed by the unit/integration test suite (all tests use mock executables or `echo`).** Settle: `poetry run zrb-llm-evaluator run --models <provider:model> --test-cases <case_dir> --trials 1 --output-dir /tmp/smoke-eval`.
- **No CI workflow runs `pytest`, `ruff`, `mypy`, or `sdlc map check` automatically on push/PR (no `.github/` directory in repository).** Settle: `poetry run pytest && poetry run ruff check && poetry run mypy src/ && sdlc map check`.
