# WS-06: Security and governance

- ADRs: 0009, 0010
- Goal: safe access to financial data and a complete audit trail.

## Scope
- OIDC single sign-on: token validation for HTTP and WebSocket, role and group claims mapped to entitlements.
- Declarative entitlement policy (row, term and recency rules), fail-closed, version-controlled, with a review process.
- Compiler enforcement: predicate injection, term access checks, cache keys including the entitlement fingerprint.
- Database enforcement when the engine supports it (PostgreSQL row-level security or per-role views); read-only connections now.
- Append-only audit log of specs, patches, compiled queries and policy versions.
- Vocabulary and value filtering for the LLM tools and the language server.
- Review gate and sandbox for custom components.

## Current state
Parameterized filters with an injection test; SQLite opened read-only in the renderer. Nothing else.

## Exit criteria
Entitlement tests pass for each role; audit log reproduces any displayed number from stored spec and query.

## Go-live condition
Multi-user production requires a database with native row-level security (ADR 0009). Until then the compiler
is the only enforcement and the data file must not be directly reachable by users.

## Open questions
Policy file format and ownership; identity provider and claim names; whether restricted terms are hidden
or shown as unavailable.
