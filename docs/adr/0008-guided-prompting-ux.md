# ADR 0008: Ontology-driven guidance for users

- Status: Proposed
- Date: 2026-12-07
- Workstreams: WS-05

## Context
Finance users should not need to guess what the system understands or learn prompt engineering.

## Decision
Derive guidance from the ontology and compiler:
- Browsable glossary with definitions and synonyms; autocomplete in the prompt box that inserts term chips (implemented through the language server of ADR 0014).
- Role-based template gallery and example prompts generated from the ontology with real values.
- Optional guided-slot builder ("Show [measure] by [dimension] for [filter] over [period] as [chart]").
- Clarifying questions for ambiguous terms instead of guessing; explicit message plus suggestions for
  unknown terms.
- Interpretation echo: restate the spec in business language alongside every result, with clickable parts.
- Suggested next steps from valid measure and dimension combinations.
- Log failed or corrected requests and feed them into synonyms and few-shot examples.

## Alternatives considered
- Free-text only: highest friction, most silent misinterpretation.

## Consequences
Requires the ontology to carry good labels, synonyms and definitions, which raises the bar on WS-01 content.
The interpretation echo already exists in the prototype (`compiler.compile.interpretation`).
