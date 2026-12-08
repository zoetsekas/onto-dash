# WS-09: Live chat-and-preview editing

- ADRs: 0011, 0012
- Goal: users chat and adjust visuals, and see the dashboard update almost immediately.

## Scope
- `presentation` section in the spec schema (themes, per-widget options, grid placement), with versioning.
- Patch model: JSON Patch validation, apply, versioned history, undo and redo, conflict handling.
- FastAPI service: sessions, WebSocket protocol (ADR 0012), per-widget recompile and re-query, result cache,
  debouncing, streamed widget data.
- LLM patch generation (shares prompts and tools with WS-04) and preset choices for ambiguous visual requests.
- React app: chat panel, live preview, drag-and-drop grid, property panel, interpretation echo with change summary.

## Deliverables
Schema v2 with `presentation`, patch engine with tests, API service, React client, protocol document.

## Current state
Not started. Design is in ADRs 0011 and 0012. The existing spec has no presentation fields.

## Exit criteria
- Direct control edits update the preview without an LLM call.
- A chat edit changes only the targeted widgets and returns a correct change summary.
- Stale patches are rejected cleanly; undo and redo restore exact prior specs.
- Latency targets agreed with users are met on realistic data (measured in WS-07).

## Dependencies
WS-02 (patch-aware errors, presentation compile pass), WS-04 (patch prompts), WS-06 (session auth).

## Open questions
Charting library; presets for visual ambiguity; how much of the layout the LLM may control.
