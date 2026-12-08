# ADR 0012: FastAPI, React and WebSockets as the primary UI stack

- Status: Accepted; Streamlit clause superseded by ADR 0013
- Date: 2026-12-07
- Workstreams: WS-03, WS-09
- Amends: ADR 0006 (changes the order of renderer phases)

## Context
Live editing (ADR 0011) needs partial updates, drag-and-drop layout and rich property panels. Streamlit
reruns its script on each interaction and offers coarse layout control, which makes these awkward.

## Decision
- **Backend: FastAPI (Python).** It reuses `compiler/` directly and owns sessions, spec history, query
  execution, caching and the LLM calls.
- **Front end: React.** It renders the spec with a fixed widget library, a drag-and-drop grid, a property
  panel and a chat panel.
- **Transport: one WebSocket per editing session** for chat, patches, spec updates and streamed widget data.
  Plain HTTP endpoints remain for loading and saving dashboards and for the vocabulary.
- **Streamlit stays** as a small reference renderer and demo, not the product UI.

Sketch of the WebSocket protocol (to be finalized in WS-09):

| Direction | Message | Purpose |
|---|---|---|
| client to server | `chat {text}` | Ask the LLM for a patch |
| client to server | `patch {base_version, ops}` | Direct edit from controls |
| client to server | `undo` / `redo` | Move through spec history |
| server to client | `spec {version, spec}` | Current spec after an accepted edit |
| server to client | `widget_data {id, version, columns, rows}` | Data for one widget, streamed as ready |
| server to client | `interpretation {widget_id, text}` | Business-language echo and change summary |
| server to client | `error {code, message, suggestions}` | Rejected patch or unknown term |

A patch carries `base_version`; if it no longer matches the server version, the server rejects it and
sends the current spec, so chat and controls cannot overwrite each other silently.

## Alternatives considered
- Streamlit only: simplest, but limited for drag-and-drop and fine-grained visual editing.
- Server-sent events plus REST: workable, but bidirectional editing and streaming fit WebSockets better.

## Consequences
- More moving parts than Streamlit: two codebases, a build step, and a protocol to maintain.
- The spec-to-UI mapping must exist in React as well as Streamlit; widget behavior needs shared test cases.
- Authentication and per-session authorization move to the API layer (ADR 0009).

## Open questions
- Charting library (for example a declarative grammar versus a React chart library); decide in WS-03.
- Whether the Python-generated standalone export from ADR 0006 phase 2 is still needed.
