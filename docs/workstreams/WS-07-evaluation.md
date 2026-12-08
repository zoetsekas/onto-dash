# WS-07: Evaluation and quality

- ADRs: 0007, 0015, 0016
- Goal: measure whether the system is right, so tuning decisions rest on evidence.

## Scope
- Held-out set of (business request, expected spec) pairs covering FIBO synonyms, widget types, filter operators, and MathJSON formulas.
- Metrics: valid-spec rate, term accuracy, measure/dimension accuracy, MathJSON AST accuracy, clarification rate.
- Baseline vs. LoRA comparison for `google/gemma-4-E4B-it` (with JSON Schema constrained decoding).
- Numeric reconciliation of compiled queries against trusted hand-written SQL.
- Benchmarks of query latency on DuckDB and SQLite at realistic data volumes; they decide the metrics-layer triggers in ADR 0010.
- Negative entitlement tests: users must never see rows, terms or cached results outside their policy (ADR 0009).
- Regression suite in CI.

## Current state
13 pytest tests for the compiler, including reconciliation against hand-written SQL on a sample database.
No request set, no LLM evaluation, no performance benchmarks.

## Exit criteria
Evaluation set of agreed size, baseline scores recorded, benchmark report supporting ADR 0010.
