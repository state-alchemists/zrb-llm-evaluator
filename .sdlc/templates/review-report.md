# Review Report: {{FEATURE_NAME}} ({{KEY}})

## Review Context
{{Fresh session / in-session — which phase wrote the implementation (implement, quickfix, adopt Mode C), or "not applicable". Verdict is capped at COMMENT whenever the review ran in the session that wrote the code.}}

## Scoped Files
{{List of reviewed files}}

## Verification Evidence
| Gate | Command | Result | Notes |
|------|---------|--------|-------|
| Tests | `{{cmd}}` | {{PASS/FAIL}} | {{summary}} |
| Lint | `{{cmd or N/A}}` | {{PASS/FAIL/N/A}} | {{summary}} |
| Deterministic checks | `sdlc check --feature {{slug}} --strict` | {{N errors, M warnings, K info}} | {{key findings}} |
| Map checkers | `sdlc map check` | {{PASS/FAIL/N/A}} | {{includes `--self-test`}} |
| Runtime / Formal | `{{cmd or N/A}}` | {{PASS/FAIL/N/A}} | {{artifact or trace path if any}} |

## Spec Compliance
| Check | Status | Notes |
|-------|--------|-------|
| Traceability (validator) | {{status}} | {{notes}} |
| EARS Syntax (validator) | {{status}} | {{notes}} |
| Correctness | {{status}} | {{notes}} |
| Entity Fidelity | {{status}} | {{notes}} |
| ADR Compliance | {{status}} | {{notes}} |
| Rules Compliance | {{status}} | {{notes}} |
| Test Coverage | {{status}} | {{notes}} |
| Code Shape | {{status}} | {{notes}} |

## Findings
| Severity | File | Issue | If you merge this | How you would find out | Gate candidate |
|----------|------|-------|-------------------|------------------------|----------------|
| {{S}} | {{F}} | {{I}} | {{what fails, where}} | {{the test, the log line, the symptom}} | {{linter rule / `/sdlc-tend` checker / none}} |

## Verdict
- **{{Verdict}}** (APPROVE / REQUEST CHANGES / COMMENT)
