# ADR 0014: A language server (LSP) for business-term autocomplete and diagnostics

- Status: Accepted (editor client and transport details open)
- Date: 2026-12-07
- Workstreams: WS-10, WS-05, WS-01

## Context
Users type requests in business language. They should get autocomplete while typing, see definitions on
hover, and be told about unknown terms before sending. Ontology and mapping authors and anyone editing
specs directly would also benefit from editor support. The vocabulary already exists in one place, the
catalog built from the ontology and R2RML (ADR 0003).

## Decision
Build one **language service** on top of the catalog and expose it through the Language Server Protocol.

**Capabilities**
- *Completion:* labels and synonyms of measures and dimensions, ranked by fuzzy match. Context-aware:
  after a measure, offer "by"; after "by", offer dimensions that are valid for that measure; after a
  dimension in a filter position, offer its operators and known values. Accepting an item inserts a term chip.
- *Hover:* definition, synonyms, and lineage (term to `table.column`) for a term.
- *Diagnostics:* unknown or ambiguous terms are marked with suggestions (reusing the compiler's
  `UnknownTerm` errors); for specs, JSON Schema violations and unresolved terms.
- *Code actions:* one-click replacement with a suggested term.
- *Semantic tokens:* distinguish measures, dimensions and values visually.

**Two document types**
1. *Prompt text* (free business language in the chat box): the server recognizes term mentions by
   longest-match over labels and synonyms. Diagnostics here are soft, because the text is not a formal
   grammar.
2. *Spec JSON* and, later, *ontology and mapping Turtle*: structured completion and diagnostics for authors.

**Transport and clients**
- Server implemented in Python (for example pygls) in the same process family as the backend, so it
  shares the catalog and compiler.
- Web app: LSP over a WebSocket, using a browser editor with an LSP client (Monaco with
  monaco-languageclient, or CodeMirror 6 with an LSP plugin; choose in WS-10).
- Authors: the same server over stdio for VS Code.
- For the chat input specifically, a plain completion endpoint is an acceptable fallback if embedding an
  editor proves too heavy; the language service core stays the same.

## Alternatives considered
- A custom autocomplete API only: simpler for the chat box, but no hover, diagnostics or editor reuse.
- Client-side only completion from a downloaded vocabulary: fast, but cannot honor entitlements for values
  and drifts from the server catalog.

## Consequences
- One vocabulary source feeds the compiler, the LLM tools (ADR 0007) and the editor experience.
- Value completion (for example portfolio names) needs queries; results must be cached and filtered by
  the user's entitlements (ADR 0009), and must never leak values the user cannot see.
- A code editor in the chat box is heavier than a text area (bundle size, mobile behavior); validate with
  users before committing to it as the only input.
- Term-mention recognition in prose will produce false positives and negatives; measure it in WS-07.
