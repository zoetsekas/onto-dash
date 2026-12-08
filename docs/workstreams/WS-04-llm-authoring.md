# WS-04: LLM authoring layer

- ADRs: 0002, 0007
- Goal: reliably turn business requests into valid specs.

## Scope
- Prompt design with ontology retrieval, schema-constrained decoding and a validate-and-retry loop.
- MCP server exposing `search_terms`, `get_measure_definition`, `validate_spec`, `compile_and_preview`.
- Skill (and optional plugin packaging) for authoring ontology terms, mappings and widget templates.
- Model selection: hosted vs local (14-32B class) per cost and latency; LoRA only if WS-07 justifies it.

## Current state
Not started. `mcp_server/` and `skills/` are placeholders.

## Exit criteria
Meets the accuracy targets set in WS-07 on the held-out request set.

## Dependencies
WS-02 error format, WS-07 evaluation set.
