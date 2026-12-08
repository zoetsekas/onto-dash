# WS-02: Spec and compiler

- ADRs: 0002, 0004, 0005, 0010, 0015
- Goal: a spec language rich enough for the first dashboards, compiled deterministically.

## Scope
- Spec schema versioning.
- Strict MathJSON subset (`Add`, `Subtract`, `Multiply`, `Divide`, `Power`, `Sqrt`, `Ln`, `Exp`, `Abs`, `Negate`) in `spec/dashboard.schema.json` and `compiler/compile.py` with safe division (`NULLIF(..., 0)`) and combined lineage (ADR 0015).
- Multi-hop joins, time grains and date ranges, top-N, comparisons (period over period, vs benchmark).
- Derived and weighted measures (ratios, weighted averages, as-of handling) inside the compiler; metrics-layer triggers are in ADR 0010.
- Structured errors usable by an LLM retry loop.
- Executor interface with DuckDB and SQLite executors, dialect handling (evaluate sqlglot), and a later PostgreSQL executor (ADR 0010).
- Entitlement injection hook: policy predicates added to every compiled query (ADR 0009).

## Deliverables
Schema versions, compiler with golden tests, error format, backend interface.

## Current state
JSON schema, single-hop joins, parameterized filters, `@latest`, sort and limit, lineage, interpretation echo.
13 passing tests.

## Exit criteria
First-use-case dashboards expressible in the spec; compiled SQL covered by golden and property tests.
