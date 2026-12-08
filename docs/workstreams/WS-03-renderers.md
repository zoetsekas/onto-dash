# WS-03: Renderers

- ADRs: 0006, 0012
- Goal: render any valid spec in the target UI stacks.

## Scope
- Streamlit interpreter as a reference renderer and demo (exists).
- Primary UI: React renderer for the spec's widget library, served by the FastAPI backend (ADR 0012); the live-editing behavior is WS-09.
- Optional later: deterministic template generation of standalone apps, if still needed.
- Phase 3 (only if needed): sandboxed LLM-written custom components.
- Layout, filters shared across widgets, export, theming.

## Current state
Streamlit renderer with kpi, bar, line, table, lineage and SQL expanders. Smoke-tested headlessly.

## Exit criteria
Phase 1 covers the agreed widget set; Phase 2 produces a runnable app from the same spec.

## Open questions
Which charting library; export formats; whether standalone generated apps are still needed.
