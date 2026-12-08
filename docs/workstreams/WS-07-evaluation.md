# WS-07: Evaluation and quality

- ADRs: 0007
- Goal: measure whether the system is right, so tuning decisions rest on evidence.

## Scope
- Held-out set of (business request, expected spec) pairs written with finance users.
- Metrics: valid-spec rate, term accuracy, measure and dimension accuracy, clarification rate.
- Numeric reconciliation of compiled queries against trusted hand-written SQL.
- Benchmarks of query latency at realistic data volumes (feeds ADR 0010).
- Regression suite in CI.

## Current state
13 pytest tests for the compiler, including reconciliation against hand-written SQL on a sample database.
No request set, no LLM evaluation, no performance benchmarks.

## Exit criteria
Evaluation set of agreed size, baseline scores recorded, benchmark report supporting ADR 0010.
