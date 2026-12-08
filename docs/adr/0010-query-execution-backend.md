# ADR 0010: Query execution backend

- Status: Proposed
- Date: 2026-12-07
- Workstreams: WS-01, WS-02, WS-08

## Context
The prototype resolves terms from R2RML in-process and emits SQL directly. Alternatives exist that execute
mappings elsewhere or add richer measure semantics.

## Options
1. **In-process compiler to SQL (current).** Simple and fast; we own join logic and limits.
2. **Ontop virtual knowledge graph.** Reads the same R2RML, answers SPARQL by rewriting to SQL, no data
   copy. Standards-aligned, but aggregates and time-series over large position and price tables may perform
   poorly and complex measures are awkward.
3. **Metrics layer (Cube or dbt MetricFlow) linked to ontology terms.** Best fit for complex finance
   measures and caching; adds a component and a second place measures are defined unless generated from
   the ontology.
4. **Materialize triples (Morph-KGC, RMLMapper).** Easy SPARQL, but copies data and goes stale.

## Decision
Not yet made. Working hypothesis: keep option 1 for the prototype, and evaluate a hybrid where the
ontology and R2RML provide vocabulary, joins and lineage while a metrics layer executes complex measures.
Decide after WS-07 benchmarks on realistic data volumes.

## Consequences
Until decided, measure support stays limited (ADR 0004) and RLS placement (ADR 0009) stays open.
