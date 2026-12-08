# ADR 0003: Ontology plus R2RML is the semantic source of truth

- Status: Accepted
- Date: 2026-12-07
- Workstreams: WS-01

## Context
Business terms ("market value", "sector", "AUM") must map to relational columns in a way that is explicit,
reviewable and independent of any one tool. We want standards-based artifacts that other tools can read.

## Decision
- Business concepts, labels (`rdfs:label`), synonyms (`skos:altLabel`) and definitions (`skos:definition`)
  live in an OWL/SKOS ontology (`ontology/*.ttl`). Reuse FIBO where it fits; add local terms otherwise.
- Binding of ontology classes and properties to tables and columns, including joins via
  `rr:parentTriplesMap` and `rr:joinCondition`, lives in R2RML (`mappings/*.r2rml.ttl`).
- The compiler reads these files directly; there is no second, hand-maintained term-to-column table.
- People own the ontology and mappings. An LLM may draft them, but changes require review, because an
  incorrect mapping silently changes every dashboard that uses the term.

## Alternatives considered
- Custom YAML semantic model: simpler, but not interoperable, and duplicates what R2RML already expresses.
- No ontology, schema-level descriptions only: loses synonyms, definitions and relationships.

## Consequences
- Lineage from business term to `table.column` is available for display and audit.
- Learning curve for Turtle/R2RML. Mitigation: LLM-assisted drafting plus review (WS-01, WS-04).
- Mappings must be unique per property for the compiler (first binding wins today); this needs a SHACL or
  lint check (WS-01).
