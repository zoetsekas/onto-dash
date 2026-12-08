# ADR 0016: Gemma-4-E4B LoRA authoring track and Gradio ML workbench

- Status: Accepted
- Date: 2026-12-07
- Workstreams: WS-03, WS-04, WS-07
- Relates to: ADR 0007, ADR 0013

## Context
We want a local, low-latency, privacy-preserving model (`google/gemma-4-E4B-it`) fine-tuned with LoRA to translate finance analyst requests (using FIBO business terms and MathJSON formulas) into valid dashboard specs, plus an interactive environment to test the model, inspect compiled SQL/lineage, and preview the rendered dashboard. At the same time, ADR 0013 establishes React + TypeScript + Vite (`web/`) as the sole widget renderer so we do not maintain duplicate Python and React chart implementations.

## Decision
- **LoRA authoring track:** Fine-tune `google/gemma-4-E4B-it` with LoRA on `(analyst_request, retrieved_ontology_slice) -> JSON dashboard spec` pairs.
  - Prompts include only the retrieved FIBO/ontology slice (labels, synonyms, definitions, measure/dimension markers) and schema rules—never R2RML, physical table/column names (ADR 0002), or React/Vite code (ADR 0013).
  - Every synthetic training example must pass `validate_spec` and `compile_widget` against the sample database before entering the training set.
  - Per ADR 0007, record a baseline score on the WS-07 held-out evaluation set (base model + JSON Schema constrained decoding) and measure LoRA gains against it.
- **Gradio ML workbench (Option 1):** Build a Gradio app for ML experimentation and evaluation that:
  1. Loads the fine-tuned `gemma-4-E4B-it` LoRA adapter,
  2. Displays the retrieved FIBO ontology slice, generated JSON spec, compiled SQL, lineage, and sample query output, and
  3. Embeds/previews the React + Vite `web/` application (via `<iframe>`) rather than implementing separate Python chart widgets.

## Alternatives considered
- **Gradio as a standalone chart renderer:** Faster short-term, but duplicates widget rendering outside `web/`, recreating the maintenance split rejected in ADR 0013.
- **Memorizing the full FIBO ontology in LoRA weights without retrieval:** Fragile whenever `ontology/*.ttl` changes and scales poorly for a 4B model.

## Consequences
- Preserves ADR 0013's single-renderer rule while giving ML engineers a fast Python workbench in Gradio.
- Requires standing up a minimal `web/` React + Vite spec-previewer and FastAPI backend alongside the Gradio workbench.
- Training dependencies (PyTorch, `transformers`, `peft`, `trl`, `gradio`) are isolated from the lightweight runtime/compiler dependencies in `requirements.txt`.
