# Feature Spec: {{FEATURE_NAME}}

**Feature Key:** {{KEY}}

## Requirements
*Cite `AC-*` from the problem brief (omit only when no brief exists). Uppercase canonical EARS, one SHALL per requirement. Retire in place: ``- `REQ-NNN` (AC-NNN): REMOVED ({{TODAY}}) — reason``.*

- `REQ-001` (AC-NNN): WHEN {{trigger}}, the {{system}} SHALL {{response}}.
- `REQ-002` (AC-NNN): The {{system}} SHALL {{invariant}}.

## Non-Functional Requirements
| ID | Requirement | Target | Validated By |
|----|-------------|--------|--------------|
| NFR-001 | {{NFR}} | {{Target}} | {{test / infra}} |

## NFRs Validated Outside Code
*Delete if unused. Only this heading exempts `NFR-*` from `IMPLEMENTS:`/`COVERS:`.*
- `NFR-NNN`: {{NFR}} — validated by {{mechanism}}

## Requirements With No In-Code Verification
*Delete if unused. Only this heading exempts `REQ-*` when no executable check can reach it.*
- `REQ-NNN`: {{REQ}} — {{why and what verifies it}}

## Code Layout
*Navigable hierarchy (high-level to low-level). `Depends on` is enforced by `sdlc check`.*

| Path | Owns | Depends on |
|------|------|------------|
| `{{path/to/module/}}` | {{one responsibility}} | {{allowed dependencies}} |

## Design & Contracts
- **API / CLI surface:** {{endpoints, commands, request/response, errors}}
- **Correctness:** {{only applicable properties: round-trip, uniqueness, atomicity, validation, idempotency}}
- **Entities:** see `.sdlc/requirements/entity-dictionary.md` — {{EntityA}}, {{EntityB}}.

## Test Plan
*Naming convention from `test-strategy.md`: {{convention}}*

| ID | Req | Test Name | Scenario / Assertion |
|----|-----|-----------|----------------------|
| UT-001 | REQ-001 | test_{{unit}}_{{condition}} | {{input -> expected}} |
| IT-001 | REQ-002 | test_{{boundary}}_{{behaviour}} | {{setup -> assert}} |
