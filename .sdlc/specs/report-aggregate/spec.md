# Feature Spec: report-aggregate

**Feature Key:** REPORT-AGGREGATE

## Requirements

*Requirements cite the source `AC-*` from the problem brief. EARS keywords appear inline.*

- `REQ-030` (AC-013): The reporter SHALL emit the five core aggregate sections — `## Overall Status`, `## By Model`, `## By Test Case`, `## Grid`, and `## Failing / Timeout Trials` — in that relative order between the header lines and the existing `## Summary` table in `report.md`. <!-- updated 2026-12-20: canonical EARS -->
- `REQ-031` (AC-013): The existing `## Summary` and `## Per-Trial Details` sections of `report.md` SHALL retain the content and ordering defined by REQ-025 through REQ-029; the aggregate sections are additive and never modify per-trial rows. <!-- updated 2026-06-25 (quickfix-2026-06-25T06-58-37): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-032` (AC-013, AC-014, AC-015, AC-016, AC-017): Every status cell in every aggregate section SHALL use the icon mapping already mandated by REQ-029 (`EXCELLENT` → 👍, `PASS` → ✅, `FAIL` → ❌, `TIMEOUT` → ⏱️, `ERROR` → ⚠️). <!-- updated 2026-06-25 (quickfix-2026-06-25T06-58-37): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-033` (AC-013): The reporter SHALL compute the aggregate sections from `Experiment.results` at render time only without adding an `aggregates` field or any other byte-level change to `results.json`. <!-- updated 2026-12-20: canonical EARS -->
- `REQ-034` (AC-013): Two renders of the same `Experiment` instance SHALL produce byte-identical aggregate sections (deterministic ordering, formatting, and content). <!-- updated 2026-06-25 (quickfix-2026-06-25T06-58-37): canonical EARS, migrated from deprecated ubiquitous form -->
- `REQ-035` (AC-014): The reporter SHALL render `## Overall Status` preceded immediately by `**Total trials**: N` with columns `Status | Count | %`, one row per status with at least one trial in canonical order (`EXCELLENT`, `PASS`, `FAIL`, `TIMEOUT`, `ERROR`), and `%` computed as count divided by total trials to one decimal place. <!-- updated 2026-12-20: canonical EARS -->
- `REQ-036` (AC-015): The reporter SHALL render `## By Model` with one row per distinct `TrialResult.model` sorted ascending by model name, columns `Model | Trials | 👍 | ✅ | ❌ | ⏱️ | ⚠️ | Avg dur (s)`, and `Avg dur (s)` computed as the arithmetic mean of `duration` over all trials of that model (including FAIL, TIMEOUT, and ERROR) to one decimal place. <!-- updated 2026-12-20: canonical EARS -->
- `REQ-037` (AC-015): The reporter SHALL render `## By Test Case` with one row per distinct `TrialResult.test_case` sorted ascending by name, columns `Test Case | Trials | 👍 | ✅ | ❌ | ⏱️ | ⚠️`, and no `Avg dur (s)` column. <!-- updated 2026-12-20: canonical EARS -->
- `REQ-038` (AC-016): The reporter SHALL render `## Grid` with distinct `TrialResult.model` rows sorted ascending, distinct `TrialResult.test_case` columns sorted ascending, and each cell containing the REQ-032 status icons for that `(model, test_case)` pair in `trial_index` ascending order separated by a single space without status text. <!-- updated 2026-12-20: canonical EARS -->
- `REQ-039` (AC-016): IF a Grid cell has zero trials for its `(model, test_case)` pair, THEN the cell SHALL render as the literal `—` (U+2014 em dash). <!-- updated 2026-06-25 (quickfix-2026-06-25T06-58-37): canonical EARS, migrated from deprecated conditional form -->
- `REQ-040` (AC-017): WHEN at least one trial has status `FAIL`, `TIMEOUT`, or `ERROR`, the Failing / Timeout Trials table SHALL contain exactly the columns `Model | Test Case | Trial | Status | Duration (s)`, with one row per such trial sorted by `(model, test_case, trial_index)` ASC, and `Duration (s)` rendered to one decimal place. <!-- updated 2026-06-25 (quickfix-2026-06-25T06-58-37): canonical EARS, migrated from deprecated state-driven form to WHEN -->
- `REQ-041` (AC-017): IF no trial has status `FAIL`, `TIMEOUT`, or `ERROR`, THEN the reporter SHALL still emit the `## Failing / Timeout Trials` header followed by the literal line `No failing or timeout trials.` (with no table). <!-- updated 2026-06-25 (quickfix-2026-06-25T06-58-37): canonical EARS, migrated from deprecated negation form to IF…THEN -->
- `REQ-042` (AC-013): The reporter SHALL render the aggregate sections using pure Markdown only (no embedded HTML), consistent with REQ-027.
- `REQ-043`: The reporter SHALL produce byte-identical output across the entire `report.md` file on repeated calls to `generate_markdown_report` for the same `Experiment` instance by deriving the `**Generated**` header timestamp from `experiment.completed_at or experiment.started_at` instead of wall-clock time. <!-- added 2026-05-25 (sdlc-document drift-report-2026-05-25T01-14-05); updated 2026-12-20: canonical EARS -->
- `REQ-044`: WHEN at least one `(model, test_case)` cell has more than one trial, the reporter SHALL render `## Stability` sorted by `(model, test_case)` ascending with per-cell pass rate and classification (`🟢 STABLE` when all trials passed, `🟡 FLAKY` when mixed, `🔴 BROKEN` when none passed), omitting the section when every cell has only one trial. <!-- added 2026-12-20: adopted from retired evaluator spec REQ-041 -->

## Non-Functional Requirements

| ID | Requirement | Target | Validated By |
|----|-------------|--------|--------------|
| NFR-002 | Aggregate rendering must avoid super-linear blow-up in the number of trials: a single O(T) collection pass over `Experiment.results` plus per-section sorting whose total cost stays within O(T log T). | No quadratic blow-up on M × N × T inputs. <!-- relaxed 2026-05-25 (sdlc-document drift-report-2026-05-25T01-14-05): code uses sorted() on per-section buckets, adding a log T factor on top of the O(T) collection pass --> | code review + targeted unit test on a synthetic large experiment |
| NFR-003 | `results.json` byte-content for a given Experiment must be unchanged by this feature. | Pre-feature golden JSON matches post-feature output. | regression unit test (golden-file comparison) |
| NFR-004 | The aggregate sections must be byte-identical across repeated renders of the same Experiment. | Two successive `generate_markdown_report` calls produce identical strings for the aggregate region. | unit test (call twice, assert equality) |

## NFRs Validated Outside Code

None — every NFR for this feature is exercised by a corresponding test.

## Code Layout

| Path | Owns | Depends on |
|------|------|------------|
| `src/zrb_llm_evaluator/reporter.py` | Markdown aggregate and JSON report rendering | `src/zrb_llm_evaluator/models.py` |

## API Surface

This feature adds no new public API. The existing public function

```python
def generate_markdown_report(experiment: Experiment, output_path: Path) -> Report
```

(at `src/zrb_llm_evaluator/reporter.py:170`) gains new private helpers but its signature, return type, and error semantics are unchanged.

Internal helpers added (all module-private):

| Helper | Purpose |
|--------|---------|
| `_AggregateBuckets` (frozen dataclass) | Holds `overall: dict[str, int]`, `by_model: dict[str, _StatusCounts]`, `by_case: dict[str, _StatusCounts]`, `by_cell: dict[tuple[str, str], list[TrialResult]]`, `failing: list[TrialResult]`, `model_duration_sum: dict[str, float]`, `total: int`. |
| `_collect_aggregates(results)` | Single O(T) pass that populates an `_AggregateBuckets` instance. |
| `_render_overall_status(b)` | Returns the `## Overall Status` section lines. |
| `_render_by_model(b)` | Returns the `## By Model` section lines. |
| `_render_by_test_case(b)` | Returns the `## By Test Case` section lines. |
| `_render_grid(b)` | Returns the `## Grid` section lines. |
| `_render_stability(b)` | Returns the `## Stability` section lines (suppressed when every cell has only 1 trial). |
| `_render_failing(b)` | Returns the `## Failing / Timeout Trials` section lines. |

`generate_markdown_report` calls `_collect_aggregates(sorted_results)` once and then appends each renderer's output to `lines` between the existing header block and the existing `## Summary` block.

## Error Handling

| Condition | Status | Body |
|-----------|--------|------|
| Empty `Experiment.results` | Aggregates render with zero rows (header-only tables); Overall Status shows `Total trials: 0`; Failing section uses the empty-state literal | None needed |
| `TrialResult.status` outside `_STATUS_ICONS` (defensive only — enum-protected) | Cell renders bare status text without icon prefix, mirroring `_status_cell` | None needed; surfaces in review if the enum widens |
| Filesystem write failure during atomic rename | Propagates from `generate_markdown_report` as today | Unchanged from experiment-runner design |

## Correctness

*Only the properties that apply to this render-only feature. Round-Trip and Atomicity are not applicable — the aggregate sections persist nothing new; file-level atomic write is already provided by `generate_markdown_report` and the aggregate string is concatenated into the same single atomic write.*

- **Uniqueness:** The Grid is keyed by `(model, test_case)` pairs derived from `TrialResult` rows. By Model rows are keyed by `model`; By Test Case rows are keyed by `test_case`. Each key appears at most once per table — enforced by populating `dict[str, _Bucket]` accumulators on a single pass and rendering in sorted key order.
- **Validation:** Inputs to the aggregate functions are typed `Experiment` / `list[TrialResult]` instances — Pydantic models already validated on construction (RULE-003). No extra runtime validation is required. The reporter defensively handles an experiment with zero trials (every aggregate table renders zero rows; Overall Status emits `**Total trials**: 0`; Grid renders header row only; Failing / Timeout follows the empty-state path per REQ-041) and a status value not present in the canonical icon map (falls back to bare status text, matching `_status_cell` at `reporter.py:83`).
- **Idempotency:** Calling `generate_markdown_report` N times on the same `Experiment` produces N byte-identical files. The aggregate computation reads only the input list and a single `_STATUS_ICONS` constant; there is no hidden state, no clock read (the report's `generated_at` uses `experiment.completed_at or experiment.started_at`, already deterministic per `reporter.py:191`).

## Entities

See `.sdlc/requirements/entity-dictionary.md`. Fields this feature reads:

| Entity | Fields Used | Notes |
|--------|-------------|-------|
| Experiment | `results` | The list of trials this feature aggregates over |
| TrialResult | `model`, `test_case`, `trial_index`, `status`, `duration` | All fields are required and always populated per the entity dictionary's validation rules; `duration` is non-null even for TIMEOUT/ERROR |
| Report | `markdown_path` | Description mentions the aggregate sections; no field-shape change |

### Entity Modifications

None. The clarifying edits to `Report.markdown_path` and the validation rule on `TrialResult.duration` were already mirrored in `.sdlc/requirements/entity-dictionary.md` during the prior `/sdlc-requirements` run.

## Section Layout (illustrative)

Rendered for an experiment with 2 models × 2 test cases × 2 trials, one FAIL:

```
**Total trials**: 8

## Overall Status

| Status | Count | % |
|---|---:|---:|
| 👍 EXCELLENT | 5 | 62.5 |
| ✅ PASS | 2 | 25.0 |
| ❌ FAIL | 1 | 12.5 |

## By Model

| Model | Trials | 👍 | ✅ | ❌ | ⏱️ | ⚠️ | Avg dur (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| openai:gpt-4o | 4 | 2 | 1 | 1 | 0 | 0 | 22.4 |
| google:gemini-2.5-flash | 4 | 3 | 1 | 0 | 0 | 0 | 31.7 |

## By Test Case

| Test Case | Trials | 👍 | ✅ | ❌ | ⏱️ | ⚠️ |
|---|---:|---:|---:|---:|---:|---:|
| bug-fix | 4 | 3 | 1 | 0 | 0 | 0 |
| refactor | 4 | 2 | 1 | 1 | 0 | 0 |

## Grid

| Model | bug-fix | refactor |
|---|---|---|
| google:gemini-2.5-flash | 👍 👍 | 👍 ✅ |
| openai:gpt-4o | 👍 ✅ | 👍 ❌ |

## Failing / Timeout Trials

| Model | Test Case | Trial | Status | Duration (s) |
|---|---|---:|---|---:|
| openai:gpt-4o | refactor | 2 | ❌ FAIL | 31.4 |
```

## Test Plan

**Convention**: pytest — `test_<component>_<condition>_<expected>()`. Tests live in `tests/report-aggregate/test_reporter_aggregate.py`.

### Unit Tests

| ID | Req | Test Name | Input | Expected |
|----|-----|-----------|-------|----------|
| UT-A001 | REQ-030 | test_aggregates_sections_present_in_fixed_order | Experiment with 2 models × 2 cases × 2 trials | `report.md` contains the headers `## Overall Status`, `## By Model`, `## By Test Case`, `## Grid`, `## Failing / Timeout Trials` in that order, each appearing before `## Summary` |
| UT-A002 | REQ-031 | test_summary_and_details_sections_unchanged | Same fixture used for the existing test_markdown_report golden | The `## Summary` and `## Per-Trial Details` substrings (rows, sort order, bolding) are byte-identical to the pre-feature golden snapshot for those regions |
| UT-A003 | REQ-032 | test_aggregate_status_cells_use_canonical_icons | Fixture with all five statuses present | Every status cell across the five new sections matches the mapping (👍/✅/❌/⏱️/⚠️); no other glyph appears in status columns |
| UT-A004 | REQ-033 | test_results_json_unaffected_by_aggregates | Same fixture rendered twice (pre-feature golden vs. post-feature) | `results.json` byte content is identical; no top-level `aggregates` key appears |
| UT-A005 | REQ-034 | test_aggregates_region_is_byte_identical_on_rerender | Render `generate_markdown_report` twice into different paths | Aggregate-region substring (between header and `## Summary`) is byte-identical across the two outputs |
| UT-A006 | REQ-035 | test_overall_status_rows_in_canonical_order | Experiment with 4 EXCELLENT, 2 PASS, 1 FAIL, 1 TIMEOUT, 0 ERROR | Rows appear in order EXCELLENT, PASS, FAIL, TIMEOUT; ERROR row is omitted (zero trials); column headers are `Status \| Count \| %` |
| UT-A007 | REQ-035 | test_overall_status_omits_zero_count_statuses | All-EXCELLENT experiment (10 trials) | Table has exactly one body row (EXCELLENT) |
| UT-A008 | REQ-035 | test_overall_status_percentage_one_decimal | 3 of 8 trials FAIL | The FAIL row's `%` cell renders as `37.5` (one decimal place) |
| UT-A009 | REQ-035 | test_total_trials_bold_line_precedes_overall_status | Experiment with 8 trials | The line `**Total trials**: 8` appears immediately above the `## Overall Status` table header |
| UT-A010 | REQ-036 | test_by_model_avg_duration_includes_failed_trials | Model `m1` with durations [10.0, 30.0, 20.0] where one is FAIL | `Avg dur (s)` cell for m1 reads `20.0` (mean over all three, including the FAIL) |
| UT-A011 | REQ-036 | test_by_model_avg_duration_one_decimal | Durations [1.0, 2.0] → mean 1.5 | `Avg dur (s)` cell renders as `1.5` (not `1.50` or `1`) |
| UT-A012 | REQ-036 | test_by_model_rows_sorted_ascending | Models `zeta`, `alpha`, `mid` in fixture | Row order in `## By Model` is `alpha`, `mid`, `zeta`; column headers include `👍`, `✅`, `❌`, `⏱️`, `⚠️`, `Avg dur (s)` |
| UT-A013 | REQ-037 | test_by_test_case_omits_avg_duration_column | Any non-empty experiment | `## By Test Case` table header contains exactly `Test Case \| Trials \| 👍 \| ✅ \| ❌ \| ⏱️ \| ⚠️`; no `Avg dur` substring appears within this section |
| UT-A014 | REQ-037 | test_by_test_case_rows_sorted_ascending | Test cases `refactor`, `bug-fix`, `feature` | Row order is `bug-fix`, `feature`, `refactor` |
| UT-A015 | REQ-038 | test_grid_dimensions_and_axis_sort | 2 models × 3 test cases | Grid header row lists test cases in ASC order; body rows list models in ASC order |
| UT-A016 | REQ-038 | test_grid_cell_icons_in_trial_index_order | Cell `(m1, case1)` with trials 1=EXCELLENT, 2=FAIL, 3=PASS | Cell renders exactly `👍 ❌ ✅` (single-space-separated, no status text) |
| UT-A017 | REQ-039 | test_grid_cell_empty_renders_em_dash | Model `m1` has no trials for `case2` (other cells populated) | Cell `(m1, case2)` renders as `—` (U+2014) |
| UT-A018 | REQ-040 | test_failing_table_includes_fail_timeout_error | Fixture with one of each: FAIL, TIMEOUT, ERROR | All three appear as rows in `## Failing / Timeout Trials`; columns are `Model \| Test Case \| Trial \| Status \| Duration (s)` |
| UT-A019 | REQ-040 | test_failing_table_sorted_by_model_case_trial | Rows seeded out of order | Output order is `(model ASC, test_case ASC, trial_index ASC)`; `Duration (s)` is one decimal place |
| UT-A020 | REQ-041 | test_failing_section_empty_state_literal | All-EXCELLENT experiment | The section emits the header `## Failing / Timeout Trials` followed by the literal line `No failing or timeout trials.` (no table header, no rows) |
| UT-A021 | REQ-042 | test_aggregates_contain_no_html | Fixture covering every section | Substring scan over the aggregate region rejects `<`, `>`, `&lt;`, `&gt;`, `<br`, `<table`, etc. |
| UT-A022 | REQ-030 | test_aggregates_render_with_zero_trials | Experiment with empty `results` list | `**Total trials**: 0` line emitted; Overall Status / By Model / By Test Case tables have header rows only; Grid renders only its header row; Failing section uses the empty-state literal |
| UT-A023 | NFR-002 | test_aggregates_render_linear_in_trial_count | Synthetic experiment of 1_000 trials (10 models × 10 cases × 10 trials) | `generate_markdown_report` completes under a generous wall-clock budget (e.g., 2.0s) on CI; no quadratic scan over results |
| UT-A024 | NFR-003 | test_results_json_byte_identical_to_pregolden | Reference fixture rendered post-feature | `results.json` bytes match the pre-feature golden file |
| UT-A025 | NFR-004 | test_aggregates_byte_identical_across_two_calls | Same Experiment instance, two `generate_markdown_report` calls into different temp paths | Aggregate-region substrings are equal (duplicates the assertion target of UT-A005 with a different fixture covering all five statuses) |
| UT-A026 | REQ-043 | test_whole_report_byte_identical_on_rerender | Same Experiment instance (covering all five statuses) rendered into two different paths via `generate_markdown_report` | Both files' full byte content is equal — including header (`**Generated**` line), aggregate region, `## Summary`, and `## Per-Trial Details` — not only the aggregate region <!-- added 2026-05-25 (sdlc-test-plan; covers REQ-043 from drift-report-2026-05-25T01-14-05) --> |
| UT-A027 | REQ-043 | test_generated_timestamp_derived_from_experiment_timestamps | (a) Experiment with `completed_at = datetime(2024,1,1,1,0,0,tz=UTC)`; (b) Experiment with `completed_at=None` and `started_at = datetime(2024,1,1,0,0,0,tz=UTC)` — both rendered | (a) The `**Generated**:` header line contains `2024-01-01T01:00:00+00:00`; (b) the line falls back to `2024-01-01T00:00:00+00:00`; neither value depends on wall-clock time at render <!-- added 2026-05-25 (sdlc-test-plan; covers REQ-043 from drift-report-2026-05-25T01-14-05) --> |
| UT-A028 | REQ-044 | test_stability_classifies_stable_flaky_broken | Multi-trial experiment with all-pass, mixed, and zero-pass `(model, test_case)` cells | `## Stability` renders `🟢 STABLE`, `🟡 FLAKY`, and `🔴 BROKEN` sorted by `(model, test_case)` ascending with exact pass rates <!-- added 2026-12-20 --> |
| UT-A029 | REQ-044 | test_stability_omitted_when_single_trial_per_cell | Experiment with 1 trial per `(model, test_case)` cell | `## Stability` heading is omitted from `report.md` <!-- added 2026-12-20 --> |

### Integration Tests

| ID | Scope | Test Name | Setup | Assertion |
|----|-------|-----------|-------|-----------|
| IT-A001 | reporter ↔ models ↔ runner | test_full_report_aggregates_match_per_trial_summary | Run a real (mocked-subprocess) experiment of 2 models × 2 cases × 3 trials with mixed statuses, then call `generate_markdown_report` | Counts in Overall Status / By Model / By Test Case derived solely from the aggregate tables equal the counts re-derived by parsing the existing `## Summary` table; the Grid's icon sequence per cell matches the per-trial rows for that `(model, test_case)` pair |

### End-to-End Tests

| ID | Story | Scenario | Steps | Expected |
|----|-------|----------|-------|----------|
| E2E-A001 | US-010 | Operator scans a finished experiment for failing models | (1) Run `zrb-llm-evaluator run` with an experiment whose `refactor` case fails on one model; (2) open `report.md` | The first non-header lines of the report are the five aggregate sections; the operator can read total counts, per-model breakdown, and the failing model × test-case rows without scrolling into `## Summary` |

### Design Property Coverage

| Property | Covered By | Notes |
|----------|------------|-------|
| Uniqueness | UT-A012, UT-A014, UT-A015 | Each `model`, `test_case`, and `(model, test_case)` key appears at most once in its respective aggregate table. |
| Validation | UT-A022 | Zero-trial Experiment exercises the defensive empty-input paths through every aggregate renderer. |
| Idempotency | UT-A005, UT-A025, UT-A026, UT-A027 | Two successive renders of the same Experiment produce byte-identical aggregate output (UT-A005 / UT-A025) and byte-identical whole-file output (UT-A026); the `**Generated**` timestamp is derived from `experiment.completed_at or experiment.started_at`, not wall-clock time (UT-A027). |

### Rule Coverage

| Rule | Covered By | Notes |
|------|------------|-------|
| RULE-003 (Pydantic for result models) | UT-A018, UT-A024 | Aggregate renderers consume typed `TrialResult` fields; the JSON regression test confirms no leakage into `results.json`. |
| RULE-011 (no `print()` in library code) | (CI gate — ruff T201) | Validated outside the test plan by ruff in CI; no new `print()` introduced. |

### Test Data Strategy
- **Fixtures**: New module-scoped fixtures in `tests/conftest.py` (or a sibling `tests/fixtures_aggregate.py`) build `Experiment` instances directly via Pydantic `model_construct` — no subprocess invocation needed for aggregate-section assertions.
  - `experiment_all_excellent` — 10 trials, all EXCELLENT.
  - `experiment_mixed_statuses` — 2 models × 2 cases × 2 trials covering EXCELLENT/PASS/FAIL/TIMEOUT/ERROR.
  - `experiment_empty` — zero trials.
  - `experiment_large_linear` — 10 × 10 × 10 = 1000 trials for NFR-002.
- **Synthetic data**: Trial durations are seeded as deterministic floats (e.g., `10.0`, `20.0`, `30.0`) so `Avg dur (s)` assertions remain stable. No randomness; no PBT generator (PBT section is N/A).
- **Golden snapshots**: One pre-feature `results.json` golden file (committed under `tests/golden/aggregate/results_pre_feature.json`) and one post-feature reference markdown region (committed under `tests/golden/aggregate/report_aggregates.md`) anchor UT-A002, UT-A004, UT-A024.
- **Cleanup**: Tests write to `tmp_path` (pytest builtin); no shared global state to reset.

---
*Merged from `requirements.md` + `design.md` into the single-file spec format on 2026-06-04. Originally documented from code at 2026-05-25T01-14-05. Scope: report-aggregate. Source commit: 5eaf52d.*
