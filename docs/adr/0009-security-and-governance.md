# ADR 0009: Security, entitlements and auditability

- Status: Proposed
- Date: 2026-12-07
- Workstreams: WS-06

## Context
Dashboards expose financial data. Prompts cannot be relied on to enforce access control.

## Decision
- Entitlements and row-level security are enforced in the compiler and database, never in the prompt.
- Query execution uses read-only credentials; the prototype opens SQLite read-only.
- All filter values are parameters (already implemented and tested).
- Log every spec, compiled query and requesting user for audit; show lineage to the user.
- The only path for unreviewed code is the optional custom-component phase of ADR 0006, which must be
  sandboxed and flagged.
- Public vs delayed data distinctions (for example delayed model portfolios) must be representable as
  mapping or measure-level entitlements; to be designed.

## Consequences
Needs a user and role model and a policy decision on where RLS lives (database vs compiler). Open until
ADR 0010 settles the execution backend.
