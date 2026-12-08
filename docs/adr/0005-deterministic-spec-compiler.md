# ADR 0005: Deterministic compiler from spec to SQL

- Status: Accepted
- Date: 2026-12-07
- Workstreams: WS-02, WS-06

## Context
Given a valid spec, query generation must be reproducible, testable and safe.

## Decision
`compiler/` validates the spec (JSON Schema plus term resolution) and emits parameterized SQL.
- Every term resolves through the catalog; unknown terms raise an error with close-match suggestions,
  which can be fed back to the LLM or user. Terms are never silently substituted.
- Filter values are bound as parameters, never interpolated.
- Joins are derived from R2RML reference object maps; only a single hop from the measure's table is
  supported today.
- Each compiled widget carries lineage (term to `table.column`) for display and audit.

## Alternatives considered
- Let the LLM emit SPARQL or SQL: see ADR 0002.
- Always go through SPARQL and a virtual graph: see ADR 0010.

## Consequences
- Same spec yields the same SQL, which makes golden tests and audit straightforward.
- New capabilities (multi-hop joins, time grains, derived measures) require compiler changes, not
  prompt changes.
