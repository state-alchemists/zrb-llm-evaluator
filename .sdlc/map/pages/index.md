# Code Map — zrb-llm-evaluator

Start here if you are new to the codebase and want to predict what happens from CLI command to disk artifacts before opening source files.

Design intent and decision history live in [architecture.md](../../docs/architecture.md) and ADRs (`ADR-1`–`ADR-9`). This map tracks what is actually running today (contract in [MAP.md](../MAP.md)).

## Reading Order (New Joiner)

1. **[zrb-llm-evaluator system map](systems/evaluator.md)** — module responsibilities, seams, enforced vs. unenforced invariants, and deadfall.
2. **[Running an experiment (`zrb-llm-evaluator run`)](stories/run-experiment.md)** — hop-by-hop trace from Typer CLI entry through adapter resolution, isolated subprocess execution, timeout kill, validation, atomic resume, and report rendering.
3. **[Re-generating a report (`zrb-llm-evaluator report`)](stories/regenerate-report.md)** — loading `<dir>/experiment.json` and rendering deterministic Markdown reports without re-running trials.
4. **[Listing trial results (`zrb-llm-evaluator list`)](stories/list-results.md)** — reading `<dir>/results.json` and printing the tabular trial summary.
5. **[Architecture & ADRs](../../docs/architecture.md)** — why Typer, asyncio, Pydantic v2, `ValidatorProtocol`, nested `workdir/`, and pure-Markdown aggregates were chosen.

## Quick Verification Commands

```bash
poetry run pytest                          # 181 unit & integration tests
poetry run ruff check && poetry run mypy src/
sdlc check                                 # traceability, EARS, layout & shape
sdlc map check                             # map path, symbol, structure & unknowns gates
```

## Not Yet Mapped

None — all three CLI entry points (`run`, `report`, `list`) are mapped.
