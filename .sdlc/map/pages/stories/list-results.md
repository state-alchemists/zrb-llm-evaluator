# Listing trial results (`zrb-llm-evaluator list`) — a story

## In one paragraph

A result listing enters at `list` in `src/zrb_llm_evaluator/cli.py`, checks that `<dir>/results.json` exists, decodes and validates every JSON element into a `TrialResult` model from `src/zrb_llm_evaluator/models.py`, and prints a fixed-width text table of model, test case, trial index, status, and duration to stdout without modifying any files on disk.

## How it works

### Where it enters

- CLI command `zrb-llm-evaluator list` wired by `pyproject.toml` to `list` in `src/zrb_llm_evaluator/cli.py`.

### What comes in

- Optional flag `--dir` (default `./out`) pointing at an experiment output directory containing `<dir>/results.json`.

### The hops

| Hop | What it decides | Where it is decided |
| --- | --- | --- |
| Check results file presence | Prints error to stderr and exits with code `1` if `<dir>/results.json` is absent | `src/zrb_llm_evaluator/cli.py`, `list` |
| Decode & validate entries | Reads UTF-8 JSON array and validates every row via `TrialResult` `model_validate` | `src/zrb_llm_evaluator/cli.py`, `list`; `src/zrb_llm_evaluator/models.py`, `TrialResult` |
| Format & echo table | Prints count, column header (`Model`, `Test Case`, `Trial`, `Status`, `Duration`), and one formatted line per trial in stored file order | `src/zrb_llm_evaluator/cli.py`, `list` |

### What is code, and what is your policy

| The reader can change | Whether it is code or policy |
| --- | --- |
| Table columns, widths, ordering, and exit behavior | **code** — `list` in `src/zrb_llm_evaluator/cli.py` |
| Which output directory is inspected | **policy** — `--dir` option passed to `list` in `src/zrb_llm_evaluator/cli.py` |

### What goes out

- Plain-text tabular summary written to stdout via `typer.echo` (no files written; non-zero exit if `<dir>/results.json` is missing or invalid).

## Diagram

```mermaid
flowchart TD
    A(["zrb-llm-evaluator list --dir DIR"]) --> B["cli.py: list checks results.json"]
    B -- Missing --> C(["stderr message + exit 1"])
    B -- Present --> D["json.loads + TrialResult.model_validate"]
    D --> E["Format fixed-width table via typer.echo"]
    E --> F(["stdout summary table"])
```

## Where it lives

| What | Repository | Path |
| --- | --- | --- |
| CLI `list` subcommand | zrb-llm-evaluator | `src/zrb_llm_evaluator/cli.py` |
| `TrialResult` Pydantic model | zrb-llm-evaluator | `src/zrb_llm_evaluator/models.py` |
| CLI `list` unit tests | zrb-llm-evaluator | `tests/experiment-runner/test_cli.py` |

## What breaks if you change it

| Change | What happens | How you would find out |
| --- | --- | --- |
| Renaming or requiring new non-default fields on `TrialResult` (`src/zrb_llm_evaluator/models.py`) | Existing `<dir>/results.json` files fail `model_validate` in `list` | `tests/experiment-runner/test_cli.py` (`test_list_with_valid_results`) and `tests/experiment-runner/test_models.py` fail |
| Changing missing-file handling in `list` (`src/zrb_llm_evaluator/cli.py`) | Callers cannot distinguish an empty run from a missing directory | `tests/experiment-runner/test_cli.py` (`test_list_missing_file`) fails |

## Unverified

- **`list` (`src/zrb_llm_evaluator/cli.py`) does not catch JSON decode or Pydantic validation errors on a corrupt `<dir>/results.json` (the traceback exits non-zero), and no unit test currently exercises corrupt results for `list`.** Settle: inspect `list` in `src/zrb_llm_evaluator/cli.py` and `tests/experiment-runner/test_cli.py`.
