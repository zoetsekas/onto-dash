# WS-10: Language service (LSP)

- ADRs: 0014, 0008
- Goal: autocomplete, hover and diagnostics for business terms, while typing and when authoring.

## Scope
- Language service core on the catalog: term index with fuzzy ranking, context-aware completion, hover with
  definitions and lineage, diagnostics with suggestions, code actions, semantic tokens.
- Autocomplete for **UI elements** (`kpi`, `bar`, `line`, `table`, `by`, `filters`, `sort`, `limit`, `@latest`, filter operators) and **MathJSON operators** (`Add`, `Subtract`, `Multiply`, `Divide`, `Power`, `Sqrt`, `Ln`, `Exp`, `Abs`, `Negate`) alongside business terms.
- LSP server (pygls or equivalent) with WebSocket and stdio transports; capability negotiation and tests
  using an LSP test client.
- Web integration: choose and integrate a browser editor with an LSP client; term chips; fallback to a plain
  completion endpoint.
- Value completion with caching and entitlement filtering.
- Authoring support: spec JSON, then ontology and R2RML Turtle; VS Code client configuration.

## Current state
Not started. The catalog already resolves labels and synonyms and produces suggestions for unknown terms
(`compiler/catalog.py`), which the service will reuse.

## Exit criteria
- Completion appears within an agreed latency (for example under 100 ms for term completion) on the full vocabulary.
- Hover and diagnostics match the compiler's behavior on a shared test set.
- Value completion never returns values outside the user's entitlements.
- Usable in the web app and in VS Code against the same server.

## Dependencies
WS-01 (labels, synonyms and definitions must be good), WS-02 (error format), WS-06 (entitlements),
WS-09 (web client shell).

## Open questions
Monaco versus CodeMirror 6; how prompts and chips are stored; whether prose diagnostics should block
sending or only warn.
