# Design documentation

Design is captured here first; implementation follows the workstreams.

- [`adr/`](adr/) Architecture Decision Records. One decision per file, immutable once accepted
  (supersede with a new ADR rather than editing history).
- [`workstreams/`](workstreams/) Units of implementation work, each tied to the ADRs it depends on.

## ADR index
| ADR | Title | Status |
|---|---|---|
| [0001](adr/0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](adr/0002-llm-produces-dashboard-spec.md) | The LLM produces a dashboard spec, not SQL or app code | Accepted |
| [0003](adr/0003-ontology-and-r2rml-as-semantic-source-of-truth.md) | Ontology plus R2RML is the semantic source of truth | Accepted |
| [0004](adr/0004-measures-defined-in-ontology.md) | Measures are declared in the ontology, not in R2RML | Accepted (execution layer open) |
| [0005](adr/0005-deterministic-spec-compiler.md) | Deterministic compiler from spec to SQL | Accepted |
| [0006](adr/0006-spec-interpreting-renderer-before-code-generation.md) | Spec-interpreting renderer first, code generation later | Accepted (amended by 0012) |
| [0007](adr/0007-llm-adaptation-strategy.md) | Prompting and tools before skills, plugins or LoRA | Proposed |
| [0008](adr/0008-guided-prompting-ux.md) | Ontology-driven guidance for users | Proposed |
| [0009](adr/0009-security-and-governance.md) | Security, entitlements and auditability | Accepted |
| [0010](adr/0010-query-execution-backend.md) | Query execution backend (in-process SQL now; metrics layer on triggers) | Accepted |
| [0011](adr/0011-live-chat-and-preview-editing.md) | Live chat-and-preview editing with spec patches | Accepted |
| [0012](adr/0012-fastapi-react-websocket-ui-stack.md) | FastAPI, React and WebSockets as the primary UI stack | Accepted (Streamlit clause superseded by 0013) |
| [0013](adr/0013-nodejs-react-frontend-no-streamlit.md) | Node.js and React front end; Streamlit removed | Accepted |
| [0014](adr/0014-language-server-for-business-terms.md) | Language server (LSP) for business-term autocomplete and diagnostics | Accepted (client details open) |
| [0015](adr/0015-mathjson-derived-formulas.md) | MathJSON subset for ad-hoc derived measure formulas | Accepted |
| [0016](adr/0016-gemma-lora-and-gradio-workbench.md) | Gemma-4-E4B LoRA authoring track and Gradio ML workbench | Accepted |

## Workstream index
| WS | Title | Status |
|---|---|---|
| [WS-01](workstreams/WS-01-ontology-and-mappings.md) | Ontology and mappings | Started (prototype slice) |
| [WS-02](workstreams/WS-02-spec-and-compiler.md) | Spec and compiler | Started (prototype slice) |
| [WS-03](workstreams/WS-03-renderers.md) | Renderers (Streamlit, then FastAPI + Node UI) | Started (Streamlit only) |
| [WS-04](workstreams/WS-04-llm-authoring.md) | LLM authoring layer | Not started |
| [WS-05](workstreams/WS-05-guided-ux.md) | Guided user experience | Not started |
| [WS-06](workstreams/WS-06-security-governance.md) | Security and governance | Not started |
| [WS-07](workstreams/WS-07-evaluation.md) | Evaluation and quality | Started (unit tests only) |
| [WS-08](workstreams/WS-08-platform.md) | Platform and developer experience | Not started |
| [WS-09](workstreams/WS-09-live-editing.md) | Live chat-and-preview editing | Not started |
| [WS-10](workstreams/WS-10-language-service.md) | Language service (LSP) | Not started |

"Started" means a thin prototype slice exists in this repo; it does not mean the workstream is done.
