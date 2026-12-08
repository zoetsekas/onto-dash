# WS-01: Ontology and mappings

- ADRs: 0003, 0004, 0010
- Goal: a reviewed finance vocabulary and R2RML bindings for the real schema.

## Scope
- Finance ontology: classes, dimensions, measures, labels, synonyms, definitions. Align with FIBO where it fits.
- R2RML mappings for the production schema, including joins.
- SHACL shapes and lint checks: every dimension has exactly one binding, labels and synonyms are unique,
  every measure has a definition, expressions reference real properties.
- Process for LLM-drafted terms and mappings with human review.

## Deliverables
Ontology and mapping files, SHACL shapes, a `catalog lint` command, authoring guide.

## Current state
Prototype ontology (3 classes, 7 dimensions, 4 measures) and R2RML for a sample schema. No SHACL, no lint.

## Exit criteria
Production schema covered for the agreed first use cases; lint passes in CI; a domain expert has reviewed
all labels, synonyms and measure definitions.

## Open questions
Which FIBO modules to import; who owns the ontology; how synonyms are proposed and approved.
