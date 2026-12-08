# ADR 0010: Query execution backend

- Status: Accepted
- Date: 2026-12-07
- Workstreams: WS-01, WS-02, WS-07, WS-08

## Context
The prototype resolves terms from R2RML in-process and emits SQL directly. Alternatives are to execute the
mappings elsewhere (Ontop), to add a metrics layer for complex measures, or to materialize triples. The first
data store is DuckDB or SQLite, on a single machine.

## Options considered
1. **In-process compiler to SQL (current).** Simple and fast; we own join logic and limits.
2. **Ontop virtual knowledge graph.** Reads the same R2RML and answers SPARQL by rewriting to SQL. Standards
   aligned, but aggregates and time series over large position and price tables may perform poorly, and
   complex measures are awkward.
3. **Metrics layer (Cube or dbt MetricFlow) linked to ontology terms.** Fits complex finance measures and
   caching, but adds a component and a second place measures are defined unless generated from the ontology.
4. **Materialize triples (Morph-KGC, RMLMapper).** Easy SPARQL, but copies data and goes stale.

## Decision
- **Use option 1 now.** The compiler remains the only path from spec to query. Ontop and triple
  materialization are not adopted.
- **Introduce an executor interface** between the compiler and the database: the compiler produces a
  dialect-neutral query plan or SQL for a named dialect, and an executor runs it. The first executors are
  DuckDB and SQLite. A PostgreSQL executor is expected when multi-user production begins. A SQL transpilation
  library (for example sqlglot) may be used for dialects; evaluate in WS-02.
- **Extend measures inside the compiler first** (ADR 0004): ratios of measures, weighted averages and
  as-of handling, defined declaratively in the ontology.
- **Revisit a metrics layer** (option 3) when any of these triggers is met, as shown by WS-07 benchmarks
  or the measure backlog:
  - a required measure needs window functions, time-weighted returns or similar logic that the
    declarative expression form cannot express cleanly;
  - p95 widget query time on realistic data exceeds the latency target agreed in WS-09;
  - the number of derived measures makes compiler-side definitions hard to maintain.

## Consequences
- Fastest path to a working product, with the least new infrastructure.
- Measure expressiveness is bounded by what the compiler supports; this is a known limit with explicit
  revisit triggers.
- DuckDB and SQLite run on one machine and are read-only for dashboards; concurrency and scale limits
  must be measured in WS-07.
- Row-level security cannot rely on the database engine at this stage (see ADR 0009).
