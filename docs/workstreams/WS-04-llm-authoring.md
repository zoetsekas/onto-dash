# WS-04: LLM authoring layer

- ADRs: 0002, 0007, 0015, 0016
- Goal: reliably turn business requests into valid specs.

## Scope
- Prompt design with FIBO/ontology slice retrieval, schema-constrained decoding and a validate-and-retry loop.
- Synthetic `(analyst_request, ontology_slice) -> spec` training data generator verified end-to-end by `compiler/` (covering widget types, filters, FIBO synonyms, and MathJSON formulas).
- LoRA fine-tuning pipeline for `google/gemma-4-E4B-it` in an isolated PyTorch/PEFT/TRL environment (`requirements-train.txt`), benchmarked against base model on WS-07.
- Gradio ML workbench (ADR 0016) to load the fine-tuned LoRA, inspect ontology slices, generated specs, SQL, lineage, and embed the `web/` React preview.
- MCP server exposing `search_terms`, `get_measure_definition`, `validate_spec`, `compile_and_preview`.
- Skill (and optional plugin packaging) for authoring ontology terms, mappings and widget templates.

## Current state
Not started. `mcp_server/` and `skills/` are placeholders.

## Exit criteria
Meets the accuracy targets set in WS-07 on the held-out request set.

## Dependencies
WS-02 error format, WS-07 evaluation set.
