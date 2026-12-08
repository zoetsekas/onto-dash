# WS-06: Security and governance

- ADRs: 0009, 0010
- Goal: safe access to financial data and a complete audit trail.

## Scope
User and role model, row-level security and entitlements placement, read-only execution, audit log of
specs and queries, handling of delayed or restricted data, review gate for custom components.

## Current state
Parameterized filters with an injection test; SQLite opened read-only in the renderer. Nothing else.

## Exit criteria
Entitlement tests pass for each role; audit log reproduces any displayed number from stored spec and query.

## Blocked on
ADR 0010 (where RLS lives) and the real data source.
