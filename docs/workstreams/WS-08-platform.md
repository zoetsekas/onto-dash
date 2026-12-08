# WS-08: Platform and developer experience

- ADRs: 0010
- Goal: reproducible development and deployment.

## Scope
Local stack (DuckDB or SQLite files, a local OIDC provider for development), CI (tests, lint, schema validation),
configuration for data sources, packaging and deployment of the renderer, repository conventions.

## Current state
`requirements.txt`, sample database builder, pytest. No CI, no containers.

## Exit criteria
One command starts the full local stack; CI runs tests and ontology lint on every change.
