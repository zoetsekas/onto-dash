# ADR 0007: Prompting and tools before skills, plugins or LoRA

- Status: Proposed
- Date: 2026-12-07
- Workstreams: WS-04, WS-07

## Context
The LLM's job (ADR 0002) is narrow: map a request to a spec over a closed vocabulary. Options: prompt-only,
a skill file, an MCP server or plugin, or fine-tuning a small local model with LoRA.

## Decision (proposed order)
1. Prompt with the relevant ontology slice, constrain output to the spec JSON schema, add few-shot
   examples, and loop on compiler errors.
2. Expose the vocabulary and compiler as MCP tools (`search_terms`, `get_measure_definition`,
   `validate_spec`, `compile_and_preview`) so the model retrieves terms instead of holding them all.
3. Add a skill for authoring workflows (drafting ontology terms, R2RML from a schema, widget templates).
   A plugin is packaging for 2 and 3 together.
4. Consider a LoRA only if measured evaluation (WS-07) shows a gap: ontology too large for context, a small
   local model that fails after steps 1-3, or latency and cost at volume. Training data would be validated
   (request, spec) pairs collected from usage.

## Alternatives considered
- Fine-tune first: bakes in an early vocabulary and must be redone when the ontology changes.

## Consequences
Decision is gated on an evaluation set; without one (WS-07) we cannot justify any step beyond 1.
