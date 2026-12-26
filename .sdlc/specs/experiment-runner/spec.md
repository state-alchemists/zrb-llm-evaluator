# Feature Spec: experiment-runner

**Feature Key:** EXPERIMENT-RUNNER

## Requirements

*Requirements cite the source `AC-*` from the problem brief. EARS keywords appear inline.*

- `REQ-001` (AC-003): Each trial SHALL generate a unique session name derived from its model identifier, test case name, and trial index, using a form that survives timeout. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-002` (AC-006): The runner SHALL limit concurrent subprocess execution to the configured parallelism value using an `asyncio.Semaphore`. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-003` (AC-007): Each completed trial result SHALL persist to disk before the next trial begins. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-004` (AC-001): WHEN the user invokes `run` THEN SHALL the framework iterate every model × test case × trial combination.
- `REQ-005` (AC-006): WHEN a trial exceeds the configured timeout THEN SHALL the subprocess **and its entire descendant process group** be killed and the trial recorded as TIMEOUT. <!-- updated 2026-05-21 (quickfix-2026-05-21T15-03-46) -->
- `REQ-006` (AC-007): WHEN the framework starts and finds an existing `results.json` THEN SHALL it load the file and skip all cells with a terminal status.
- `REQ-007`: WHEN a subprocess exits with a non-zero code, the runner SHALL record the trial with status ERROR unless a `VERIFICATION_RESULT:` marker in the subprocess output supersedes it with the marker's status. <!-- updated 2026-12-20: canonical EARS -->
- `REQ-008` (AC-003): WHILE a trial is in TIMEOUT or ERROR state, the partial LLM history file on disk SHALL still be referenced in the result. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated state-driven form -->
- `REQ-009` (AC-002): WHEN a trial completes with a valid output, the system SHALL invoke the test case's validator with the output directory and log content. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated state-driven form -->
- `REQ-010` (AC-006): WHEN parallelism is configured above 1, the system SHALL dispatch trials across concurrent async tasks gated by a semaphore. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated pre-EARS conditional form -->
- `REQ-011` (AC-002): IF a validator raises an exception, THEN the system SHALL record the trial as ERROR with the exception message in details. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated pre-EARS conditional form -->
- `REQ-012` (AC-004): WHEN `--cli-name` is provided, the system SHALL invoke that binary instead of `zrb`. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated pre-EARS conditional form -->
- `REQ-013` (AC-002): IF a test case directory does not contain a valid validator module, THEN the system SHALL reject that test case with a clear error message before any trial begins. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated negation form -->
- `REQ-014` (AC-001): IF any required argument (models, test-cases, trials) is absent, THEN the CLI SHALL print usage and exit non-zero. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated negation form -->
- `REQ-015` (AC-001): The runner SHALL accept models in `provider:model_name` format (e.g., `openai:gpt-4o`).
- `REQ-016` (AC-003): WHERE `cli_template` is `zrb` (the default), the runner SHALL set `{env_prefix}_LLM_HISTORY_DIR` and `{env_prefix}_LLM_JOURNAL_DIR` (where `env_prefix` is the configured env-var prefix on `ExperimentConfig`, default `ZRB`) to per-cell sibling directories of `workdir/` and pass `--session` to each `zrb chat` invocation so that conversation history and journal notes are isolated per trial. <!-- updated 2026-05-24 (quickfix-2026-05-24T23-45-24); merged with env_prefix support from feat/override-env; updated 2026-07-03 (spec/cli-templates); updated 2026-12-20: canonical EARS -->
- `REQ-017` (AC-005): The runner SHALL write each completed `TrialResult` to `results.json` immediately upon finishing.
- `REQ-018` (AC-001): The runner SHALL create a per-cell output directory: `{output_dir}/{model_safe}/{test_case}/trial-{N}/`.
- `REQ-019`: WHERE `cli_template` is `zrb` (the default), the runner SHALL parse the last zrb `💸` usage summary line from subprocess stdout — matching `💸 (Requests: … | Tool Calls: … | Total: T) Input: I | Audio Input: … | Output: O | Audio Output: … | Cache Read: C | …` (ignoring earlier cumulative lines to avoid double-counting) — and populate `total_tokens`, `input_tokens`, `output_tokens`, and `cache_read_tokens` in `TrialResult`. <!-- updated 2026-05-24 (quickfix-2026-05-24T23-45-24); updated 2026-07-03 (spec/cli-templates); updated 2026-12-20: canonical EARS -->
- `REQ-020` (AC-008): The trial subprocess `cwd` SHALL be a nested `workdir/` directory inside the per-trial cell directory — never the cell directory itself. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-021` (AC-008): The trial's `stdout.log`, `history/` directory, `notes/` directory, and any other evaluation artifacts SHALL live as siblings of `workdir/` and not inside it. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-022` (AC-009): WHEN a test case has no dedicated `workdir/` source to stage THEN SHALL the runner create an empty `workdir/` directory inside the trial cell before launching the subprocess.
- `REQ-023` (AC-008): The runner SHALL stage the test case's `workdir/` contents into the trial's nested `workdir/` directory, never into the cell directory itself.
- `REQ-024` (AC-008): The runner SHALL ensure that `validator.py`, `instruction.txt`, and any other test-case metadata files are never copied into the trial's `workdir/`.
- `REQ-025` (AC-010): Trial rows in `report.md` SHALL be sorted by `model` ascending, then `test_case` ascending, then `trial_index` ascending. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-026` (AC-011): The reporter SHALL scope best-metric bolding to one test case (spanning all models and trials in that test case) while excluding trials with status `FAIL`, `TIMEOUT`, or `ERROR` from best-metric computation. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58); updated 2026-12-20: canonical EARS -->
- `REQ-027` (AC-012): The reporter SHALL render `report.md` using pure Markdown syntax — no embedded HTML — for sort order, bolding, and status icons. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58); updated 2026-12-20: explicit subject -->
- `REQ-028` (AC-011): WHEN a trial with status `PASS` or `EXCELLENT` ties or sets the best value within its test case for any metric (`duration` min, `score` max, `total_tokens` min, `tool_call_count` min), the system SHALL wrap the corresponding metric cell in `report.md` in Markdown bold (`**…**`). <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated state-driven form -->
- `REQ-029` (AC-012): WHEN a trial's status is rendered in `report.md`, the system SHALL prefix the status text with the icon mapping: `EXCELLENT` → 👍, `PASS` → ✅, `FAIL` → ❌, `TIMEOUT` → ⏱️, `ERROR` → ⚠️. <!-- updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated pre-EARS conditional form -->
- `REQ-030`: The system SHALL preserve `Experiment.id` and `started_at` across resumed invocations, even though the persisted `config` is replaced by the current CLI invocation (CLI args are authoritative). <!-- added 2026-05-25 (sdlc-document drift-report-2026-05-25T01-05-34); updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-031`: WHEN a trial cell directory already exists at the start of a trial THEN SHALL the runner wipe it via `shutil.rmtree` before recreating it, so a retry of an interrupted cell starts from a pristine staged workdir. <!-- added 2026-05-25 (sdlc-document drift-report-2026-05-25T01-05-34) -->
- `REQ-032`: WHEN the user invokes `zrb-llm-evaluator list --dir DIR` THEN SHALL the CLI read `DIR/results.json` and print a tabular summary (model, test_case, trial_index, status, duration) for every persisted trial, exiting non-zero if the file is absent. <!-- added 2026-05-25 (sdlc-document drift-report-2026-05-25T01-05-34) -->
- `REQ-033`: WHEN the user invokes `zrb-llm-evaluator report --dir DIR` THEN SHALL the CLI re-render `report.md` from `DIR/experiment.json` without re-running any trials, exiting non-zero if `experiment.json` is absent. <!-- added 2026-05-25 (sdlc-document drift-report-2026-05-25T01-05-34) -->
- `REQ-034`: IF one or more test case directories are invalid when `load_test_cases` is called, THEN it SHALL aggregate every error into a single `ValueError` rather than failing on the first, so the user sees all problems at once. <!-- added 2026-05-25 (sdlc-document drift-report-2026-05-25T01-05-34); updated 2026-06-24 (quickfix-2026-06-24T23-43-58): canonical EARS, migrated from deprecated pre-EARS compound conditional form -->
- `REQ-035` (AC-018, AC-019): The runner SHALL select a `CliAdapter` implementation from `ExperimentConfig.cli_template` and delegate every trial's subprocess command line, environment variables, and output-parsing behavior entirely to that adapter rather than inlining them in the runner. <!-- added 2026-07-03 (spec/cli-templates); updated 2026-12-20: canonical EARS -->
- `REQ-036` (AC-019): WHEN `cli_template` is not specified, the runner SHALL use the `zrb` adapter, preserving the exact subprocess invocation, environment variables, and parsing behavior described by REQ-012, REQ-016, and REQ-019. <!-- added 2026-07-03 (spec/cli-templates); updated 2026-12-20: canonical EARS -->
- `REQ-037` (AC-022): WHEN `cli_template` is not one of the built-in names (`zrb`, `claude-code`, `opencode`), the runner SHALL treat it as a dotted Python import path and dynamically import and instantiate the referenced class as the `CliAdapter`. <!-- added 2026-07-03 (spec/cli-templates) -->
- `REQ-038` (AC-022): IF the configured `cli_template` is neither a built-in name nor an importable dotted path resolving to a class implementing the `CliAdapter` protocol, THEN the runner SHALL exit non-zero with a clear error before any trial begins. <!-- added 2026-07-03 (spec/cli-templates) -->
- `REQ-039` (AC-020): The runner SHALL populate `TrialResult.total_tokens`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `tool_calls`, and `tool_call_count` exclusively from the selected adapter's `parse_usage` and `extract_tool_calls` methods, defaulting to `0` / an empty list when the adapter cannot determine a value. <!-- added 2026-07-03 (spec/cli-templates) -->
- `REQ-040` (AC-021): Each built-in adapter SHALL write (or point the runner to) conversation history under the trial's per-cell `history/` directory (via `history_log_path`), so that partial history is present on disk if the trial times out, consistent with REQ-008. <!-- added 2026-07-03 (spec/cli-templates) -->
- `REQ-041` (AC-018): WHERE `cli_template` is `claude-code`, the runner SHALL invoke the Claude Code CLI's non-interactive ("print") mode with structured (JSON) output enabled and parse token usage from that JSON output via `parse_usage`. <!-- added 2026-07-03 (spec/cli-templates); updated 2026-12-20: canonical EARS -->
- `REQ-042` (AC-018): WHERE `cli_template` is `opencode`, the runner SHALL invoke the opencode CLI's non-interactive run mode and parse token usage from its output via `parse_usage`. <!-- added 2026-07-03 (spec/cli-templates); updated 2026-12-20: canonical EARS -->
- `REQ-043` (AC-020): WHERE the file at `history_log_path` cannot be parsed as history JSON, or parses but yields no tool calls, the zrb adapter SHALL recover tool-call names from zrb's console stream instead of reporting none. Rationale: a trial SIGKILLed on timeout never lets zrb write its history JSON, so the runner's REQ-040 snapshot leaves the console stream at that path; parsing it as JSON fails and the trial is recorded with `tool_call_count` 0, indistinguishable from a trial that did nothing. <!-- added 2026-07-30 (spec/timeout-forensics) -->
- `REQ-044` (AC-021): The runner SHALL record on each `TrialResult` the number of seconds between the last growth of the trial's stdout log and the trial ending (`stdout_idle_seconds`). Rationale: a timeout has two causes that are otherwise indistinguishable after the fact — a hung provider request (output stops long before the deadline) and a non-terminating agent loop (output continues until the kill) — and they call for opposite responses. <!-- added 2026-07-30 (spec/timeout-forensics) -->
- `REQ-045` (AC-020): WHERE a trial's output matches anchored provider-side failure phrasing (quota exhaustion, rate limiting, or authentication failure), the runner SHALL record the reason on `TrialResult.provider_error` without flagging status codes in ordinary agent output. Rationale: an exhausted API key makes trials exit non-zero or spend their whole budget on retries, which reads as a capability regression when the infrastructure cause is not recorded. <!-- added 2026-07-30 (spec/timeout-forensics); updated 2026-12-20: canonical EARS -->
- `REQ-046` (AC-008): WHERE `isolate_home` is enabled, the runner SHALL set `HOME` for each trial to an empty `home/` directory inside the trial cell, a sibling of `workdir/`. Rationale: the CLI under test otherwise reads the operator's own config, skills, memory and instruction files, so a trial measures the machine as much as the model, and parallel trials share state through it. <!-- added 2026-12-26 (spec/trial-isolation) -->
- `REQ-047` (AC-009): WHERE a test case directory contains `setup.sh`, the runner SHALL run it with `bash` in the trial's staged `workdir/`, with the trial's environment, before launching the CLI; IF it exits non-zero or exceeds the trial timeout, THEN the runner SHALL record the trial as ERROR without launching the CLI. Its output SHALL go to `setup.log` beside `stdout.log`, and the script SHALL never be staged into `workdir/`. Rationale: some fixtures (a git history, generated files) cannot be carried by a copied tree. <!-- added 2026-12-26 (spec/trial-isolation) -->
- `REQ-048` (AC-002): The `TrialTrace` passed to validators SHALL carry `final_text`: the text of the last response in the history that contains text. Rationale: `assistant_text` joins every turn, so a check on the answer the user was left with — its length, its first line — cannot be written against it. <!-- added 2026-12-26 (spec/trial-isolation) -->
- `REQ-049` (AC-008): WHERE `isolate_home` is enabled, the runner SHALL create each trial cell under `{output_dir}/.cells/` with a name derived from a hash of model, test case and trial index, link the readable cell path (REQ-018) to it, and derive the session name from the same hash. Rationale: the subprocess cwd and HOME are visible to the agent, and a path naming the test case (`stale-notes`) tells the agent what is being measured; one agent cited the directory name as evidence. <!-- added 2026-12-26 (spec/trial-isolation) -->
- `REQ-050` (AC-002, AC-003): WHERE a test case directory contains `history.json`, the runner SHALL copy it to the trial's history file before launching the CLI, so the trial resumes that conversation; the `TrialTrace` given to the validator SHALL hold only entries stamped at or after the trial's start, and `tool_calls`/`tool_call_count` SHALL leave out the seeded conversation's own tool calls. Rationale: agents fail differently deep in a session — an instruction given forty turns back, a state shown earlier and changed since — and a single fresh prompt cannot reach that. <!-- added 2026-12-26 (spec/trial-isolation) -->

## Non-Functional Requirements

| ID | Requirement | Target | Validated By |
|----|-------------|--------|--------------|
| NFR-001 | Per-trial overhead (setup + parsing + validation) shall not exceed 2 seconds when no LLM call is made | < 2s | test (benchmark) |
| NFR-002 | The runner shall handle at least 100 model × test case cells without OOM | 100 cells | test (stress) |

## NFRs Validated Outside Code

None.

## Code Layout

| Path | Owns | Depends on |
|------|------|------------|
| `src/zrb_llm_evaluator/__init__.py` | Public package re-exports | `src/zrb_llm_evaluator/models.py`, `src/zrb_llm_evaluator/protocols.py` |
| `src/zrb_llm_evaluator/cli.py` | Typer CLI (`run`, `list`, `report`) | `src/zrb_llm_evaluator/cli_adapters.py`, `src/zrb_llm_evaluator/loader.py`, `src/zrb_llm_evaluator/models.py`, `src/zrb_llm_evaluator/reporter.py`, `src/zrb_llm_evaluator/runner.py` |
| `src/zrb_llm_evaluator/runner.py` | Async trial orchestration, semaphore, timeout, resume | `src/zrb_llm_evaluator/cli_adapters.py`, `src/zrb_llm_evaluator/cost_parser.py`, `src/zrb_llm_evaluator/loader.py`, `src/zrb_llm_evaluator/models.py`, `src/zrb_llm_evaluator/protocols.py` |
| `src/zrb_llm_evaluator/cli_adapters.py` | Built-in CLI adapters (`zrb`, `claude-code`, `opencode`) and dotted-path resolver | `src/zrb_llm_evaluator/cost_parser.py`, `src/zrb_llm_evaluator/models.py`, `src/zrb_llm_evaluator/protocols.py` |
| `src/zrb_llm_evaluator/reporter.py` | Markdown and JSON report generation | `src/zrb_llm_evaluator/models.py` |
| `src/zrb_llm_evaluator/loader.py` | Test-case discovery, validator loading, session naming | `src/zrb_llm_evaluator/protocols.py` |
| `src/zrb_llm_evaluator/cost_parser.py` | Token usage, tool-call trace, and provider-error parsing | `src/zrb_llm_evaluator/models.py` |
| `src/zrb_llm_evaluator/protocols.py` | `ValidatorProtocol` and `CliAdapter` runtime protocols | `src/zrb_llm_evaluator/models.py` |
| `src/zrb_llm_evaluator/models.py` | Pydantic v2 domain and result models | — |
| `pyproject.toml` | Poetry package manifest, CLI entrypoint, and tool config | — |

## API Surface

The primary interface is a CLI with subcommands:

| Method | Path | Request | Response | Auth |
|--------|------|---------|----------|------|
| CLI | `zrb-llm-evaluator run` | `--models`, `--test-cases`, `--trials`, `--parallelism`, `--timeout`, `--cli-name`, `--env-prefix`, `--cli-template`, `--output-dir` | stdout progress + filesystem results | None |
| CLI | `zrb-llm-evaluator list [dir]` | `--dir` (optional, default CWD) | Table of previously-run experiments | None |
| CLI | `zrb-llm-evaluator report [dir]` | `--dir` (optional, default CWD) | Re-generated report to stdout | None |

## Error Handling

| Condition | Status | Body |
|-----------|--------|------|
| Test case validator not found or invalid (`INVALID_CASE`) | Runner exits non-zero before any trial | User fixes validator module |
| Unknown `--cli-template` (`INVALID_TEMPLATE`) | Runner exits non-zero before any trial | User picks a built-in name (`zrb`/`claude-code`/`opencode`) or a valid dotted path to a `CliAdapter` implementation |
| Target CLI subprocess not found (`CLI_NOT_FOUND`) | Trial: ERROR, continue to next cell | User installs the CLI (zrb/Claude Code/opencode) or corrects --cli-name |
| Subprocess timeout (`TIMEOUT`) | Trial: TIMEOUT, partial log preserved; the entire descendant process group is killed via `os.killpg(SIGKILL)` so `zrb chat` workers cannot outlive the timeout (REQ-005) | Retry with higher timeout |
| Subprocess non-zero exit (`EXIT_ERROR`) | Trial: ERROR (unless overridden by verification marker) | Debug via preserved log |
| Validator raised exception (`VALIDATOR_ERROR`) | Trial: ERROR with exception message | Fix validator, resume |
| results.json write failure (`WRITE_ERROR`) | Runner exits with partial results | Fix filesystem, resume (skips completed cells) |
| Ctrl+C / SIGINT | In-progress trials are killed; results.json is consistent (mid-write cell may be partial) | Resume skips completed cells, retries in-progress ones |

## Correctness

### Round-Trip
All result models (`TrialResult`, `ValidationResult`, `ValidationCheck`) are Pydantic v2 models. Serialization uses `.model_dump(mode="json")`; deserialization uses `.model_validate()`. The `results.json` file is a list of `TrialResult` dicts. Token fields default to 0 when absent (timeout/aborted runs). The uuid field ensures every result round-trips to a unique identity.

### Uniqueness
Each trial cell is identified by the triple `(model, test_case, trial_index)`. This triple must be unique within an experiment. The output directory hierarchy enforces this: `{output_dir}/{model_safe}/{test_case}/trial-{N}` maps exactly to one cell. On resume, cells are deduplicated by this triple using a dictionary key.

### Atomicity
Each trial result is appended to `results.json` atomically: write to a temp file, then `os.rename()` — which is atomic on the same filesystem. If the process crashes mid-trial, the partial `results.json` (missing only the in-flight trial) is valid JSON. Unused cell directories from interrupted trials are removed and recreated on retry — including their nested `workdir/` — so the retry starts from a pristine staged workdir rather than overlaying onto stale LLM artifacts.

### Validation
`ExperimentConfig` is a Pydantic model validated at CLI entry:
- `models`: list of strings matching `provider:name` pattern, min 1
- `test_case_dirs`: existing directory paths, min 1
- `trials`: int >= 1
- `parallelism`: int >= 1
- `timeout`: int >= 30
- `cli_name`: non-empty string
- `env_prefix`: non-empty string, default `"ZRB"`
- `cli_template`: non-empty string, default `"zrb"`; must be `"zrb"`, `"claude-code"`, `"opencode"`, or a dotted path importable to a class implementing `CliAdapter`

Test case modules are dynamically imported and checked against `ValidatorProtocol` at load time. A test case that fails protocol conformance is rejected with a clear error before any trial begins. `cli_template` is resolved to a `CliAdapter` instance the same way — at load time, before any trial begins — so a bad template name or a custom adapter missing required methods fails fast (REQ-038) rather than mid-experiment.

### Idempotency
The runner is idempotent when pointed at an existing output directory. On startup, it loads `results.json` and skips any cell whose triple `(model, test_case, trial_index)` already has a terminal status (EXCELLENT/PASS/FAIL/TIMEOUT/ERROR). Re-running the same command produces the same results without duplication. Non-terminal cells (from a prior interrupted run) are retried.

## Per-Trial Filesystem Layout

Each trial cell uses this layout to keep evaluation artifacts out of the
LLM's view (per ADR-7):

```
{output_dir}/{model_safe}/{test_case}/trial-{N}/
├── workdir/         ← subprocess cwd (LLM-visible)
│   └── (staged test-case workdir files only)
├── stdout.log       ← LLM-invisible (sibling of workdir)
├── history/         ← LLM-invisible (sibling of workdir)
│   └── {session_name}.json
└── notes/           ← LLM-invisible (sibling of workdir)
    └── (journal/activity-log entries written by the LLM)
```

Invariants enforced by REQ-020 / REQ-021 / REQ-022 / REQ-023 / REQ-024:
- The subprocess `cwd` is always `trial-{N}/workdir/`, even when the test
  case has no files to stage (an empty `workdir/` is created).
- `stdout.log`, `history/`, `experiment.json`, and any future evaluation
  artifacts are siblings of `workdir/`, never children.
- Test-case metadata (`validator.py`, `instruction.txt`) is never copied
  into `workdir/`. Only the test case's own `workdir/` contents are staged.

`..` traversal from inside `workdir/` reaches the evaluation files —
this is accepted per ADR-7's threat model (honest LLM, not adversarial).

The `{env_prefix}_LLM_HISTORY_DIR` env var (default `ZRB_LLM_HISTORY_DIR`)
is set to the trial's `history/` directory (a sibling of `workdir/`), so
zrb writes the conversation history outside the LLM's `cwd`. Similarly,
`{env_prefix}_LLM_JOURNAL_DIR` (default `ZRB_LLM_JOURNAL_DIR`) is set to
the trial's `notes/` directory (a sibling of `workdir/`), so
journal/activity-log entries written by the LLM during the experiment are
captured per-trial and never leak into the user's real `~/.zrb/llm-notes/`.
The env prefix is configurable via `--env-prefix` (default `"ZRB"`),
supporting white-label zrb forks with a different `ENV_PREFIX`.

## Report Rendering (per ADR-8)

`MarkdownReporter` builds `report.md` from the in-memory list of `TrialResult` after the experiment completes (or on demand via `zrb-llm-evaluator report`):

1. **Sort** — Sort trials by `(model, test_case, trial_index)` ascending. The sort is stable; deterministic input produces a byte-identical report.
2. **Bold-best computation** — For each test case, filter the trials whose status is `PASS` or `EXCELLENT`. Within that filtered group compute four extrema: `min(duration)`, `max(score)`, `min(total_tokens)`, `min(tool_call_count)`. For each trial row, the cell rendering a metric whose value equals the corresponding extremum (within that test case's filtered group) is wrapped in `**…**`. Ties produce multiple bold cells. Trials excluded from the filter never receive bold formatting.
3. **Status icon** — Each rendered status cell is the concatenation of the icon for that status plus a space plus the status name (e.g. `✅ PASS`). Mapping is fixed: `EXCELLENT`→👍, `PASS`→✅, `FAIL`→❌, `TIMEOUT`→⏱️, `ERROR`→⚠️.
4. **Output format** — Pure Markdown only. No `<b>`, `<span>`, or other HTML. Emoji are inserted as literal Unicode codepoints.

Determinism: given the same `results.json`, repeated runs of `MarkdownReporter` produce byte-identical `report.md`.

## CLI Templates (per RULE-005)

`TrialRunner` no longer hardcodes zrb's invocation, env vars, or output format. It resolves one `CliAdapter` per experiment (REQ-035) and delegates every CLI-specific decision to it:

| Template | `build_argv` (illustrative) | Usage source | Status |
|----------|------------------------------|--------------|--------|
| `zrb` (default) | `{cli_name} chat --interactive false --yolo true --model {model} --message {instruction} --session {session_name}` | `💸` stdout summary line | Existing behavior (REQ-012/016/019), unchanged |
| `claude-code` | `{cli_name} -p {instruction} --output-format stream-json --verbose --model {model} --dangerously-skip-permissions` | `usage` block of the final `result` event in the stream-json stdout; tool calls from assistant `tool_use` content blocks | New; stream-json (not plain json) is what makes tool calls observable; skip-permissions is the counterpart of zrb's `--yolo true` |
| `opencode` | `{cli_name} run {instruction} --model {provider/model} --format json --title {session_name} --dangerously-skip-permissions` | summed `step_finish` events in the `--format json` NDJSON stdout; tool calls from `tool_use` events | New; verified against the opencode source (`packages/opencode/src/cli/cmd/run.ts`): `--model` wants `provider/model`, and `--session` only continues an existing session id, so the trial name goes in `--title` |
| custom | user-defined | user-defined | Loaded via dotted import path (REQ-037) |

The `claude-code` and `opencode` rows are implementation guidance, not literal contracts — REQ-041/REQ-042 only commit to "non-interactive invocation + structured usage parsing," so a flag-name correction to either adapter is a normal code change, not a spec/requirement change.

## Entities

See `.sdlc/requirements/entity-dictionary.md`. Fields this feature reads/writes:

| Entity | Fields Used | Notes |
|--------|-------------|-------|
| ExperimentConfig | models, test_case_dirs, trials, parallelism, timeout, cli_name, env_prefix, cli_template | Input to the runner; `cli_template` selects the `CliAdapter`; env_prefix controls the `{prefix}_LLM_*` env var names used by the zrb adapter |
| CliAdapter | build_argv, build_env, history_log_path, parse_usage, extract_tool_calls | Resolved once per experiment from `cli_template`; the runner delegates all CLI-specific behavior to it |
| UsageSummary | total_tokens, input_tokens, output_tokens, cache_read_tokens | Returned by `CliAdapter.parse_usage`; merged into `TrialResult`'s token fields |
| TestCase | name, instruction, workdir, validator | Discovered from disk per test case directory |
| TrialResult | model, test_case, trial_index, status, duration, tool_calls, tool_call_count, exit_code, log_path, stdout_log_path, verification_result, total_tokens, input_tokens, output_tokens, cache_read_tokens | Written to results.json after each cell |
| Experiment | id, config, results, started_at, completed_at | Envelope persisted as experiment.json; id + started_at survive across resumed invocations |
| ValidationResult | status, score, details | Returned by the validator protocol |
| ValidationCheck | name, passed, message | Per-check breakdown within ValidationResult |
| Report | experiment_id, markdown_path, json_path, generated_at | Manifest returned by report generators; describes the artifacts they produced |

### Entity Modifications
- `ExperimentConfig.cli_template` is added (default `"zrb"`) to select the `CliAdapter` used for every trial in the experiment.
- `CliAdapter` (Protocol) and `UsageSummary` (Pydantic model) are added; `parse_cost_summary`'s ad-hoc dict return is superseded by `CliAdapter.parse_usage() -> UsageSummary` going forward — the zrb adapter's implementation preserves the exact parsing behavior of REQ-019.
- `TrialResult.stdout_log_path` is added so the result references both the zrb history JSON (`log_path`) and the raw subprocess stdout/stderr log (`stdout_log_path`, written to `stdout.log`).
- `TrialResult.tool_calls` (list of tool names) and `TrialResult.tool_call_count` are added so the report can summarize tool usage per cell.
- `Experiment` envelopes the run (config + results + timing) and is persisted as `experiment.json` alongside the per-trial-streamed `results.json`.
- `Report` is the return type of `generate_markdown_report` / `generate_json_report`; it carries the experiment id and the paths of the artifacts produced.

## Test Plan

**Convention**: pytest — `test_<component>_<condition>_<expected>()`

### Unit Tests

| ID | Req | Test Name | Input | Expected |
|----|-----|-----------|-------|----------|
| UT-001 | REQ-001 | test_session_name_generates_unique_per_trial | model=m1, case=c1, trial=1,2,3 | Three unique session strings, each containing model/case/trial |
| UT-002 | REQ-002 | test_semaphore_limits_concurrent_trials | 8 tasks, parallelism=4 | At most 4 tasks running simultaneously at any point |
| UT-003 | REQ-003 | test_results_written_after_each_trial | 3 trials, results.json path | After each trial completes, results.json has exactly N entries |
| UT-004 | REQ-004 | test_iterates_all_combinations | 2 models × 2 cases × 2 trials | 8 cells generated in the cell plan |
| UT-005 | REQ-005 | test_timeout_kills_subprocess_and_records | mock subprocess that sleeps 60s, timeout=1s | TrialResult.status == "TIMEOUT" |
| UT-006 | REQ-006 | test_resume_skips_terminal_cells | results.json with 2 terminal + 1 pending | Only 1 cell executes; 2 are skipped |
| UT-007 | REQ-007 | test_nonzero_exit_records_error | mock subprocess returning exit_code=1 | TrialResult.status == "ERROR" |
| UT-008 | REQ-007 | test_verification_marker_overrides_exit | mock subprocess returning exit=1 with VERIFICATION_RESULT: PASS | TrialResult.status == "PASS" |
| UT-009 | REQ-008 | test_timeout_result_references_log_file | timed-out trial | TrialResult.log_path is a non-empty path to an existing file |
| UT-010 | REQ-009 | test_validator_invoked_on_completion | mock subprocess returning exit=0, valid validator | validator.validate() called once with output_dir and log_content |
| UT-011 | REQ-009 | test_validator_receives_log_content | mock subprocess writing known output | log_content argument contains the expected output text |
| UT-012 | REQ-010 | test_parallelism_1_sequential | parallelism=1, 3 trials | Trials execute one after another (start times are monotonic with gaps) |
| UT-013 | REQ-011 | test_validator_exception_records_error | validator that raises ValueError("bad check") | TrialResult.status == "ERROR", details contain "bad check" |
| UT-014 | REQ-012 | test_cli_name_custom_binary | --cli-name=my-zrb | Subprocess invoked as `my-zrb chat ...` instead of `zrb chat ...` |
| UT-015 | REQ-013 | test_missing_validator_rejected | test case dir without validator module | Runner exits with INVALID_CASE before any trial |
| UT-016 | REQ-014 | test_missing_required_args_exits | run command with no args | Non-zero exit, usage printed to stderr |
| UT-017 | REQ-015 | test_model_format_provider_colon_name | "openai:gpt-4o" | Accepted and stored as-is |
| UT-018 | REQ-015 | test_model_format_rejects_bare_name | "gpt-4o" | Rejected with validation error |
| UT-019 | REQ-016 | test_env_var_set_before_invocation | trial runner | ZRB_LLM_HISTORY_DIR and ZRB_LLM_JOURNAL_DIR both set to per-cell sibling dirs; --session passed to subprocess <!-- updated 2026-05-24 (quickfix-2026-05-24T23-45-24) --> |
| UT-020 | REQ-017 | test_results_json_atomic_write | 1 trial | results.json is valid JSON with exactly 1 TrialResult entry |
| UT-021 | REQ-018 | test_output_dir_structure | 2 models × 1 case × 2 trials | Dirs exist: {out}/model1/case1/trial-1/, {out}/model1/case1/trial-2/ etc. |
| UT-022 | REQ-019 | test_cost_summary_parsed | stdout containing real zrb line `💸 (Requests: 1 \| Tool Calls: 0 \| Total: 150) Input: 100 \| Audio Input: 0 \| Output: 50 \| Audio Output: 0 \| Cache Read: 0 \| Cache Write: 0 \| Details: {}` | TrialResult.total_tokens=150, input_tokens=100, output_tokens=50, cache_read_tokens=0 <!-- updated 2026-05-24 (quickfix-2026-05-24T23-45-24) --> |
| UT-023 | REQ-019 | test_cost_summary_missing_defaults_zero | stdout with no cost line | All token fields default to 0 |
| UT-024 | NFR-001 | test_overhead_without_llm | mock subprocess returning instantly | Wall-clock overhead < 2s |
| UT-025 | RULE-005 | test_no_zrb_import_in_runner | runner module | No `import zrb` or `from zrb` outside test fixtures |
| UT-026 | REQ-019 | test_tool_calls_extracted_from_history | zrb history JSON with tool-use entries | tool_calls list and tool_call_count populated; defensive on parse errors |
| UT-027 | REQ-020 | test_subprocess_cwd_is_nested_workdir | trial run with mock subprocess | `asyncio.create_subprocess_exec` called with `cwd` ending in `/workdir` (not the cell dir itself) |
| UT-028 | REQ-021 | test_evaluation_artifacts_outside_workdir | completed trial cell | `cell_dir/stdout.log` exists; `cell_dir/history/` exists; `cell_dir/workdir/stdout.log` does NOT exist; `cell_dir/workdir/history/` does NOT exist |
| UT-029 | REQ-022 | test_empty_workdir_created_when_no_source | test case with no `workdir/` to stage | `cell_dir/workdir/` exists and is an empty directory before subprocess launch |
| UT-030 | REQ-023 | test_staged_files_land_in_nested_workdir | test case with workdir containing `seed.txt`, `data/notes.md` | `cell_dir/workdir/seed.txt` and `cell_dir/workdir/data/notes.md` exist; `cell_dir/seed.txt` does NOT exist |
| UT-031 | REQ-024 | test_metadata_files_never_staged | test case directory containing `validator.py`, `instruction.txt`, and a `workdir/` with `foo.txt` | `cell_dir/workdir/foo.txt` exists; `cell_dir/workdir/validator.py` does NOT exist; `cell_dir/workdir/instruction.txt` does NOT exist |
| UT-032 | REQ-025 | test_markdown_report_rows_sorted_by_model_case_trial | Unsorted TrialResults across 2 models × 2 cases × 2 trials | Rows in report.md appear ordered `(model ASC, case ASC, trial_index ASC)` |
| UT-033 | REQ-026 | test_markdown_report_excludes_failures_from_bold_scope | One test case: a FAIL trial with duration=0.5s, a PASS trial with duration=1.0s (parametrized over FAIL/TIMEOUT/ERROR) | The 1.0s PASS cell is bold; the FAIL/TIMEOUT/ERROR rows have no bold cells |
| UT-034 | REQ-026 | test_markdown_report_bold_scope_is_per_test_case | Case A best PASS duration=1.0s; Case B best PASS duration=2.0s | Case B's 2.0s cell is bolded (best within its own test case) despite being slower than Case A's best |
| UT-035 | REQ-027 | test_markdown_report_contains_no_html | Any rendered report | Rendered text contains no `<b>`, `<span>`, or other HTML tags |
| UT-036 | REQ-028 | test_markdown_report_bolds_best_duration | 3 PASS trials with durations 1.0, 2.0, 3.0 in one case | Only the 1.0s cell wrapped in `**…**` |
| UT-037 | REQ-028 | test_markdown_report_bolds_best_score | 3 PASS trials with scores 0.5, 0.8, 1.0 in one case | Only the 1.0 score cell bold |
| UT-038 | REQ-028 | test_markdown_report_bolds_best_total_tokens | 3 PASS trials with total_tokens 100, 200, 300 in one case | Only the 100 cell bold |
| UT-039 | REQ-028 | test_markdown_report_bolds_best_tool_call_count | 3 PASS trials with tool_call_count 1, 3, 5 in one case | Only the 1 cell bold |
| UT-040 | REQ-028 | test_markdown_report_bolds_all_tied_cells | 2 PASS trials sharing min duration=1.0s | Both 1.0s cells bold |
| UT-041 | REQ-029 | test_markdown_report_status_icons_mapped | Parametrized: each of EXCELLENT/PASS/FAIL/TIMEOUT/ERROR | Status text begins with the icon: 👍/✅/❌/⏱️/⚠️ followed by the status name |
| UT-042 | REQ-025 | test_markdown_report_deterministic_byte_identical | Same `results.json` rendered twice | Both renderings produce byte-identical bytes |
| UT-043 | REQ-005 | test_timeout_kills_whole_process_group | mock subprocess that hits timeout; `os.getpgid`/`os.killpg` patched | `create_subprocess_exec` invoked with `start_new_session=True`; `os.killpg` called once with leader's pgid and `SIGKILL`; `TrialResult.status == "TIMEOUT"` <!-- added 2026-05-21 (quickfix-2026-05-21T15-03-46) --> |
| UT-044 | REQ-019 | test_cost_summary_parsed_real_zrb_format | stdout containing real `💸 (… Total: 1500) Input: 1000 \| Audio Input: 0 \| Output: 500 \| Audio Output: 0 \| Cache Read: 200 …` and a second case with non-zero `Audio Input`/`Audio Output` | total=1500, input=1000 (not 999), output=500 (not 888), cache_read=200 <!-- added 2026-05-24 (quickfix-2026-05-24T23-45-24) --> |
| UT-045 | REQ-019 | test_cost_summary_uses_last_line_when_multiple | stdout with two 💸 lines (Total: 100 then Total: 250) | total=250, input=150, output=100, cache_read=30; explicitly NOT the sum (350) <!-- added 2026-05-24 (quickfix-2026-05-24T23-45-24) --> |
| UT-046 | REQ-016 | test_journal_env_var_set | trial runner with mocked subprocess | env contains `ZRB_LLM_JOURNAL_DIR`; path ends with `/llm-notes` and shares the same parent as `ZRB_LLM_HISTORY_DIR` (sibling inside cell_dir) <!-- added 2026-05-24 (quickfix-2026-05-24T23-45-24) --> |
| UT-047 | REQ-016 | test_llm_notes_isolated_per_trial | two consecutive trials with trial_index=1 and trial_index=2 | the two captured `ZRB_LLM_JOURNAL_DIR` values differ and contain `trial-1` and `trial-2` respectively <!-- added 2026-05-24 (quickfix-2026-05-24T23-45-24) --> |
| UT-048 | REQ-016 | test_env_prefix_custom_sets_correct_env_vars | runner with `env_prefix="MYAPP"` | `MYAPP_LLM_HISTORY_DIR` and `MYAPP_LLM_JOURNAL_DIR` set; `ZRB_*` vars absent <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-049 | REQ-015 | test_model_format_rejects_empty_cli_name | `ExperimentConfig(cli_name="")` | Pydantic validation error raised <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-050 | REQ-033 | test_report_command_corrupt_experiment_json_exits_nonzero | corrupt `experiment.json` in `--dir` | `report` subcommand exits non-zero <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-051 | REQ-030 | test_corrupt_experiment_json_creates_fresh_experiment | corrupt `experiment.json` on resume | `_load_or_init_experiment` returns a fresh `Experiment` with no crash <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-052 | REQ-003 | test_concurrent_result_appends_produce_valid_json | concurrent appends to `results.json` | `results.json` is valid JSON with all entries and no corruption <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-053 | REQ-033 | test_report_command_valid_experiment_json_exits_zero | valid `experiment.json` in `--dir` | `report` subcommand exits 0 and writes `report.md` <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-054 | REQ-032 | test_list_command_valid_results_json_exits_zero | valid `results.json` in `--dir` | `list` subcommand exits 0 and prints model names <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-055 | REQ-032 | test_list_command_no_results_json_exits_nonzero | no `results.json` in `--dir` | `list` subcommand exits non-zero <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-056 | REQ-004 | test_cell_plan_3models_1case_2trials_equals_6_cells | 3 models × 1 case × 2 trials | 6 cells generated in the plan <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-057 | REQ-013 | test_relative_test_case_dirs_resolved_to_absolute | `--test-cases ./cases/` (relative) | paths resolved to absolute before `load_test_cases` is called <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-058 | REQ-034 | test_load_test_cases_aggregates_all_errors | two invalid test case dirs | single `ValueError` containing both error messages <!-- added 2026-06-24 (quickfix-2026-06-24T23-43-58) --> |
| UT-059 | REQ-031 | test_cell_dir_wiped_on_retry | cell_dir pre-created with stale-artifact.txt | stale file absent after run; cell_dir recreated <!-- added 2026-06-25 (quickfix-2026-06-24T23-43-58) --> |
| UT-060 | REQ-035 | test_adapter_selected_by_cli_template | `cli_template="zrb"` | `TrialRunner` resolves and uses a `ZrbCliAdapter` instance for `build_argv`/`build_env`/`parse_usage`/`extract_tool_calls` <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-061 | REQ-036 | test_default_cli_template_is_zrb | `ExperimentConfig()` with no `cli_template` given | `config.cli_template == "zrb"`; resulting argv/env/parsed usage identical to the pre-feature runner (same assertions as UT-014/UT-019/UT-022) <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-062 | REQ-037 | test_custom_adapter_loaded_from_dotted_path | `cli_template="tests.fixtures.custom_adapter.FakeAdapter"` | Runner imports and instantiates `FakeAdapter`; it is used to build the trial's argv/env and parse its output <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-063 | REQ-038 | test_unknown_cli_template_rejected | `cli_template="not-a-real-template"` | Runner exits non-zero with `INVALID_TEMPLATE` before any trial begins <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-064 | REQ-038 | test_dotted_path_not_implementing_protocol_rejected | `cli_template` resolves to a class missing one or more `CliAdapter` methods | Runner exits non-zero with `INVALID_TEMPLATE` before any trial begins <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-065 | REQ-039 | test_token_fields_from_adapter_parse_usage | Fake adapter whose `parse_usage` returns `UsageSummary(total_tokens=42, input_tokens=30, output_tokens=12, cache_read_tokens=0)` | `TrialResult.total_tokens==42`, `input_tokens==30`, `output_tokens==12`, `cache_read_tokens==0` <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-066 | REQ-039 | test_tool_calls_from_adapter_extract_tool_calls | Fake adapter whose `extract_tool_calls` returns `(["read", "write"], 2)` | `TrialResult.tool_calls == ["read", "write"]`, `tool_call_count == 2` <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-067 | REQ-039 | test_adapter_usage_defaults_when_unavailable | Fake adapter whose `parse_usage`/`extract_tool_calls` return all-zero/empty values | `TrialResult` token fields default to 0 and `tool_calls` defaults to `[]`, matching existing "missing" semantics (REQ-019's zero-default behavior) <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-068 | REQ-040 | test_claude_code_history_written_under_cell_history_dir | `cli_template="claude-code"`, mocked subprocess | `ClaudeCodeCliAdapter.history_log_path()` returns a path inside `cell_dir/history/` <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-069 | REQ-041 | test_claude_code_argv_uses_print_mode | `cli_template="claude-code"`, model, instruction | `build_argv` returns an argv beginning with `cli_name`, containing the non-interactive/print flag and the JSON-output flag <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-070 | REQ-041 | test_claude_code_parses_usage_from_json_output | Sample Claude Code JSON stdout containing a `usage` block | `UsageSummary` fields match the JSON's input/output/cache-read counts <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-071 | REQ-042 | test_opencode_argv_uses_run_mode | `cli_template="opencode"` | `build_argv` returns an argv beginning with `cli_name` and opencode's non-interactive run subcommand <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-072 | REQ-042 | test_opencode_parses_usage_from_output | Sample opencode stdout | `UsageSummary` fields populated by `OpencodeCliAdapter.parse_usage` <!-- added 2026-07-03 (spec/cli-templates) --> |
| UT-069 | REQ-044 | test_silent_process_reports_idle_near_the_timeout | Hanging `proc.wait()`, log never grows, timeout=1s | `stdout_idle_seconds` spans essentially the whole wait, marking a hung provider request <!-- added 2026-07-30 (spec/timeout-forensics) --> |
| UT-070 | REQ-044 | test_growing_log_keeps_idle_low | `proc.wait()` appending to the log throughout, timeout=1s | `stdout_idle_seconds` stays near zero, marking a non-terminating agent loop <!-- added 2026-07-30 (spec/timeout-forensics) --> |
| UT-071 | REQ-043 | test_history_falls_back_when_content_is_not_json | zrb console stream written at `history_log_path` (the SIGKILL snapshot) | Tool names recovered from the stream instead of `tool_call_count` 0 <!-- added 2026-07-30 (spec/timeout-forensics) --> |
| UT-072 | REQ-043 | test_valid_json_history_still_wins | Valid history JSON containing one tool call | JSON parsing takes precedence; the console fallback does not shadow it <!-- added 2026-07-30 (spec/timeout-forensics) --> |
| UT-073 | REQ-045 | test_quota_exhaustion_is_reported | Output containing the provider's quota phrasing | `provider_error == "quota_exceeded"` <!-- added 2026-07-30 (spec/timeout-forensics) --> |
| UT-074 | REQ-045 | test_bare_429_in_output_is_not_a_provider_error | Agent output mentioning HTTP 429 in prose | `provider_error == ""` — a healthy trial is not marked infrastructure-broken <!-- added 2026-07-30 (spec/timeout-forensics) --> |
| UT-075 | REQ-046 | test_home_points_at_cell_directory | `isolate_home=True` | The CLI's `HOME` is `<cell>/home`, and the directory exists <!-- added 2026-12-26 (spec/trial-isolation) --> |
| UT-076 | REQ-046 | test_home_is_inherited_by_default | `isolate_home` unset | The CLI inherits the operator's `HOME` <!-- added 2026-12-26 (spec/trial-isolation) --> |
| UT-077 | REQ-047 | test_setup_runs_in_workdir_before_the_agent | `setup.sh` writing a file | The file exists in the staged workdir, written with the isolated HOME; `setup.sh` itself is not staged <!-- added 2026-12-26 (spec/trial-isolation) --> |
| UT-078 | REQ-047 | test_failed_setup_is_error_and_skips_the_agent | `setup.sh` exiting 7 | Trial is ERROR, the CLI is never launched, the detail names the exit code <!-- added 2026-12-26 (spec/trial-isolation) --> |
| UT-079 | REQ-048 | test_final_text_is_last_response_text | History with two text responses around a tool call | `final_text` is the last response's text; `assistant_text` still joins both <!-- added 2026-12-26 (spec/trial-isolation) --> |
| UT-080 | REQ-049 | test_cwd_and_session_hide_the_case_name | `isolate_home=True` | cwd under `.cells/` carries no test case name; the readable cell path links to it <!-- added 2026-12-26 (spec/trial-isolation) --> |
| UT-081 | REQ-050 | test_history_is_copied_to_the_session_file | Case with `history.json` holding one tool call | The session file starts with the seeded conversation; `tool_call_count` leaves the seeded call out <!-- added 2026-12-26 (spec/trial-isolation) --> |
| UT-082 | REQ-050 | test_trace_skips_entries_stamped_before_the_trial | History with old and new stamped responses | The trace holds only the new response's tool call and text <!-- added 2026-12-26 (spec/trial-isolation) --> |

### Integration Tests

| ID | Scope | Test Name | Setup | Assertion |
|----|-------|-----------|-------|-----------|
| IT-001 | ExperimentConfig + CLI | test_run_command_full_pipeline | Create temp dirs with 2 mock test cases; run `zrb-llm-evaluator run --models openai:gpt-4o --test-cases ./cases/ --trials 2 --output-dir ./out` | results.json exists with 4 entries; all statuses are terminal |
| IT-002 | Resume | test_resume_mid_experiment | Run 2 models × 1 case × 2 trials; interrupt after cell 3; restart | Only cell 4 executes; results.json has 4 entries |
| IT-003 | Parallelism | test_parallel_execution | Run 8 cells with parallelism=4 | Total wall-clock < 3× single-trial latency (confirms concurrency) |
| IT-004 | Validator protocol | test_custom_validator_executed | Test case with validator.py returning ValidationResult(status=EXCELLENT, score=0.95, details=[]) | results.json has verification_result with score=0.95 |
| IT-005 | TrialRunner + filesystem | test_isolation_end_to_end | Real (mocked) subprocess that lists its `cwd` to stdout; test case has `workdir/data.txt` + `validator.py` + `instruction.txt` | Captured stdout reports `cwd` listing contains `data.txt` only; no `stdout.log`, no `history`, no `validator.py`, no `instruction.txt` |
| IT-006 | MarkdownReporter end-to-end | test_report_md_full_pipeline_sort_bold_icons | Run a small experiment (2 models × 2 cases × 2 trials, mix of statuses); inspect `report.md` | Rows sorted; best-PASS cells bold per test case; status column contains icons; no HTML present |
| IT-007 | CliAdapter + Runner | test_run_command_with_claude_code_template | Run `zrb-llm-evaluator run --cli-template claude-code ...` against a mocked `claude-code` binary | `results.json` has entries populated via `ClaudeCodeCliAdapter`; statuses terminal <!-- added 2026-07-03 (spec/cli-templates) --> |
| IT-008 | CliAdapter + Runner | test_run_command_with_opencode_template | Run `zrb-llm-evaluator run --cli-template opencode ...` against a mocked `opencode` binary | `results.json` has entries populated via `OpencodeCliAdapter`; statuses terminal <!-- added 2026-07-03 (spec/cli-templates) --> |

### End-to-End Tests

| ID | Story | Scenario | Steps | Expected |
|----|-------|----------|-------|----------|
| E2E-001 | US-001 | Full experiment run | 1. Create 2 test case dirs with validators; 2. Run `zrb-llm-evaluator run --models m1,m2 --test-cases ./cases/ --trials 2 --output-dir ./exp`; 3. Inspect ./exp | results.json has 8 entries; report.md and results.json exist; all entries have terminal status |
| E2E-002 | US-003 | Timeout preserves history | 1. Create a test case with a long-running instruction; 2. Run with --timeout 5; 3. Check logs | Trial has TIMEOUT status; history JSON file exists on disk |
| E2E-003 | US-007 | Resume after Ctrl+C | 1. Start experiment with 4 cells; 2. Kill after cell 2; 3. Re-run with same output dir | Cells 1-2 skipped; cells 3-4 execute; final results.json has 4 entries |
| E2E-004 | US-009 | Scannable report after a run | 1. Run a full experiment with mixed statuses; 2. Open `report.md` | Rows ordered by model→case→trial; per-test-case best `duration`/`score`/`total_tokens`/`tool_call_count` cells bold; status icons render for all five statuses |
| E2E-005 | US-011 | Evaluate a non-zrb CLI | 1. Create test case dirs with validators; 2. Run `zrb-llm-evaluator run --models m1 --test-cases ./cases/ --trials 2 --cli-template opencode --output-dir ./exp`; 3. Inspect `./exp` | `results.json`/`report.md` produced exactly as with the `zrb` template, using the opencode CLI <!-- added 2026-07-03 (spec/cli-templates) --> |

### Design Property Coverage

| Property | Covered By | Notes |
|----------|------------|-------|
| Round-Trip | UT-020, UT-022, UT-023, UT-042, UT-065 | Pydantic serialization/deserialization verified via results.json write + token field defaults; report rendering is deterministic byte-identical across runs; `UsageSummary` round-trips into `TrialResult` token fields regardless of adapter |
| Uniqueness | UT-001, UT-018 | Session name uniqueness + output dir hierarchy enforcement |
| Atomicity | UT-020 | Atomic write via temp file + os.rename; results.json always valid JSON |
| Validation | UT-013, UT-015, UT-016, UT-017, UT-018, UT-029, UT-030, UT-031, UT-035, UT-063, UT-064 | Config validation (model format, required args, `cli_template`) + test case import rejection + per-trial filesystem layout invariants + report output is pure Markdown (no HTML) + adapter resolution failures rejected before any trial |
| Idempotency | UT-006, IT-002 | Resume skips terminal cells; re-run produces identical results |

### Test Data Strategy
- **Fixtures**: `tests/experiment-runner/conftest.py` — temp directories, mock subprocess factory, sample test case directories with validators, sample results.json files
- **Synthetic data**: Generated inline via pytest fixtures. Pydantic factories using `.model_validate()` for round-trip tests.
- **Cleanup**: `tmp_path` fixture (pytest built-in) for all filesystem operations. No global state between tests.

---
*Merged from `requirements.md` + `design.md` into the single-file spec format on 2026-06-04. Originally documented from code at 2026-05-25T01-05-34. Scope: experiment-runner. Source commit: 5eaf52d.*
