# ADR 0004: Measures are declared in the ontology, not in R2RML

- Status: Accepted (execution layer settled by ADR 0010)
- Date: 2026-12-07
- Workstreams: WS-01, WS-02

## Context
R2RML maps rows to entities and columns to properties. It has no notion of aggregation, ratios,
time-series logic or as-of semantics, which finance measures (market value, weights, returns, exposure,
tracking error) need.

## Decision
Measures are instances of `fin:Measure` in the ontology, with `fin:onClass`, `fin:aggregation` and
`fin:expression`. The expression refers to datatype properties of the class as `{localName}`; the compiler
substitutes columns through the R2RML binding. Labels and synonyms work as for dimensions. Only simple
single-table aggregates (SUM, COUNT, AVG, MIN, MAX) are supported in the prototype.

## Alternatives considered
- SQL views or `rr:sqlQuery` in R2RML: pushes metric logic into mappings and hides it from the vocabulary.
- An external metrics layer (Cube, dbt MetricFlow): likely the right home for complex measures; revisit
  triggers are in ADR 0010.

## Consequences
- Weighted and ratio measures, time-weighted returns and point-in-time logic are not expressible yet.
  This is the main known limitation and drives ADR 0010.
- Measure definitions are reviewable text next to the vocabulary.
