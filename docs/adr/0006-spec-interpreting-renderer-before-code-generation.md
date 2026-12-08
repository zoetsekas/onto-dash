# ADR 0006: Spec-interpreting renderer first, code generation later

- Status: Accepted; phase ordering amended by ADR 0012; Streamlit later removed by ADR 0013
- Date: 2026-12-07
- Workstreams: WS-03

## Context
The target is a Streamlit app, or a Node UI with a Python backend. We need to decide whether code is
generated per dashboard and by whom.

## Decision
1. **Phase 1 (current):** one hand-written generic renderer reads a spec at runtime and draws each widget
   with a fixed widget library (kpi, bar, line, table). A new dashboard is a new spec file; no code is
   generated.
2. **Phase 2:** deterministic template-based generation (for example Jinja2) renders a spec into standalone
   source for a FastAPI backend plus Node UI, for dashboards that must leave the platform or pass code
   review.
3. **Phase 3, only if needed:** LLM-written custom components for requests the widget library cannot
   express. These are flagged, reviewed and sandboxed, and are the only place unreviewed code can appear.

## Alternatives considered
- LLM generates all UI code per request: see ADR 0002.

## Consequences
Behavior is reproducible and reviewable. The widget set limits expressiveness until extended; new widget
types are added by humans (optionally LLM-drafted) and then trusted.
