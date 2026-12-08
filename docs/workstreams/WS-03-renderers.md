# WS-03: Renderers

- ADRs: 0006, 0012, 0013, 0016
- Goal: render any valid spec in the target UI stacks.

## Scope
- Streamlit is removed (ADR 0013).
- React + TypeScript renderer for the spec's widget library (`kpi`, `bar`, `line`, `table`), built with Node tooling (Vite) and served with the FastAPI backend (ADRs 0012, 0013); the live-editing behavior is WS-09.
- Gradio ML workbench (ADR 0016) embeds the `web/` React preview rather than implementing separate Python chart widgets.
- TypeScript types generated from `spec/dashboard.schema.json`; client-side validation with ajv.
- Optional later: deterministic template generation of standalone apps, if still needed.
- Phase 3 (only if needed): sandboxed LLM-written custom components.
- Layout, filters shared across widgets, export, theming.

## Current state
The earlier Streamlit prototype (kpi, bar, line, table, lineage and SQL views) was removed; it remains in git history as a reference for widget behavior. No React code yet.

## Exit criteria
The React app renders the agreed widget set from any valid spec.

## Open questions
Which charting library; export formats; whether standalone generated apps are still needed.
