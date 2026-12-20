# Feature Spec: evaluator

**Feature Key:** EVALUATOR
**Status:** Retired (2026-12-20) — superseded by `.sdlc/specs/experiment-runner/spec.md` and `.sdlc/specs/report-aggregate/spec.md`.

> Reverse-engineered snapshot created at commit `8a52af8`. All active requirements, tests, and code traceability live under `experiment-runner` (`EXPERIMENT-RUNNER:*`) and `report-aggregate` (`REPORT-AGGREGATE:*`). The sole non-duplicate behavior (`## Stability` table in `src/zrb_llm_evaluator/reporter.py`) is tracked for adoption into `report-aggregate`.

## Requirements

- `REQ-001`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-001`.
- `REQ-002`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-002`.
- `REQ-003`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-003` and `RULE-003`.
- `REQ-004`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-004`.
- `REQ-005`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-005`.
- `REQ-006`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-006` and `EXPERIMENT-RUNNER:REQ-030`.
- `REQ-007`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-007`.
- `REQ-008`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-008`.
- `REQ-009`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-009` and `RULE-004`.
- `REQ-010`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-010`.
- `REQ-011`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-011`.
- `REQ-012`: REMOVED (2026-12-20) — superseded by `RULE-012` (Async for Concurrent Runs).
- `REQ-013`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-013` and `EXPERIMENT-RUNNER:REQ-034`.
- `REQ-014`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-014`.
- `REQ-015`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-015`.
- `REQ-016`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-016`.
- `REQ-017`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-017`, `EXPERIMENT-RUNNER:REQ-032`, and `EXPERIMENT-RUNNER:REQ-033`.
- `REQ-018`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-018`, `EXPERIMENT-RUNNER:REQ-035`, and `EXPERIMENT-RUNNER:REQ-036`.
- `REQ-019`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-019`, `EXPERIMENT-RUNNER:REQ-039`, and `EXPERIMENT-RUNNER:REQ-043`.
- `REQ-020`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-020`.
- `REQ-021`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-021`.
- `REQ-022`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-022`.
- `REQ-023`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-023`.
- `REQ-024`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-024`.
- `REQ-025`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-025`.
- `REQ-026`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-026`.
- `REQ-027`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-027`.
- `REQ-028`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-028`.
- `REQ-029`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-029`.
- `REQ-030`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-030`.
- `REQ-031`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-034` and `REPORT-AGGREGATE:REQ-043`.
- `REQ-032`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-025` and `REPORT-AGGREGATE:REQ-031`.
- `REQ-033`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-033`.
- `REQ-034`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-043`.
- `REQ-035`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-035`.
- `REQ-036`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-036`.
- `REQ-037`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-037`.
- `REQ-038`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-038`.
- `REQ-039`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-039`.
- `REQ-040`: REMOVED (2026-12-20) — superseded by `REPORT-AGGREGATE:REQ-040` and `REPORT-AGGREGATE:REQ-041`.
- `REQ-041`: REMOVED (2026-12-20) — Stability section (`_render_stability` in `src/zrb_llm_evaluator/reporter.py`) tracked under `report-aggregate`.
- `REQ-042`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-003` and `EXPERIMENT-RUNNER:REQ-017`.

## Non-Functional Requirements

- `NFR-001`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:NFR-001`.
- `NFR-002`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:NFR-002`.
- `NFR-003`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-003` and `REPORT-AGGREGATE:NFR-003`.
- `NFR-004`: REMOVED (2026-12-20) — superseded by `EXPERIMENT-RUNNER:REQ-027` and `REPORT-AGGREGATE:REQ-042`.

## Design & Contracts

Superseded. See:
- `.sdlc/specs/experiment-runner/spec.md` for CLI, runner, adapter, loader, model, and per-trial report contracts.
- `.sdlc/specs/report-aggregate/spec.md` for Markdown report aggregate sections (`Overall Status`, `By Model`, `By Test Case`, `Grid`, `Stability`, `Failing / Timeout Trials`).
- `.sdlc/docs/architecture.md` and `.sdlc/docs/adr/ADR-1.md`–`ADR-9.md` for architecture decisions.

## Test Plan

Superseded. All unit, integration, and end-to-end test cases (including the coverage additions from `quickfix-2026-05-27T06-26-31.md`) are owned by `.sdlc/specs/experiment-runner/spec.md` and `.sdlc/specs/report-aggregate/spec.md`.

---
*Retired in place on 2026-12-20. Originally documented from code at 2026-05-27T06-16-43 (commit `8a52af8`).*
