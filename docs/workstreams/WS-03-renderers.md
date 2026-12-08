# WS-03: Renderers

- ADRs: 0006
- Goal: render any valid spec in the target UI stacks.

## Scope
- Phase 1: Streamlit interpreter with a fixed widget library.
- Phase 2: deterministic template generation of FastAPI backend plus Node UI.
- Phase 3 (only if needed): sandboxed LLM-written custom components.
- Layout, filters shared across widgets, export, theming.

## Current state
Streamlit renderer with kpi, bar, line, table, lineage and SQL expanders. Smoke-tested headlessly.

## Exit criteria
Phase 1 covers the agreed widget set; Phase 2 produces a runnable app from the same spec.

## Open questions
Streamlit only, or also the Node UI; which charting library; export formats.
