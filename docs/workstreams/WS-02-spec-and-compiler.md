# WS-02: Spec and compiler

- ADRs: 0002, 0004, 0005, 0010
- Goal: a spec language rich enough for the first dashboards, compiled deterministically.

## Scope
- Spec schema versioning.
- Multi-hop joins, time grains and date ranges, top-N, comparisons (period over period, vs benchmark).
- Derived and weighted measures (depends on ADR 0010).
- Structured errors usable by an LLM retry loop.
- Optional SPARQL or Ontop backend if ADR 0010 selects it.

## Deliverables
Schema versions, compiler with golden tests, error format, backend interface.

## Current state
JSON schema, single-hop joins, parameterized filters, `@latest`, sort and limit, lineage, interpretation echo.
13 passing tests.

## Exit criteria
First-use-case dashboards expressible in the spec; compiled SQL covered by golden and property tests.
