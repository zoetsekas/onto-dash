# ADR 0002: The LLM produces a dashboard spec, not SQL or application code

- Status: Accepted
- Date: 2026-12-07
- Workstreams: WS-02, WS-04

## Context
Finance users describe dashboards in business terms. An LLM could write SQL and UI code directly, but
free-form SQL against raw schemas risks wrong joins, wrong metric definitions, entitlement bypass and
unreviewable output. The numbers must be trustworthy and auditable.

## Decision
The LLM's output is a **dashboard spec**: JSON validated against `spec/dashboard.schema.json`, using only
business terms from the ontology (measures, dimensions, filters, chart types). It never sees physical table
names and never writes SQL. Everything downstream of the spec is deterministic code.

## Alternatives considered
- LLM writes SQL (text-to-SQL): flexible, but metric definitions drift between requests and correctness is
  hard to guarantee.
- LLM writes the whole application: hardest to review, test and secure.

## Consequences
- The LLM task becomes narrow and checkable: valid spec rate and term accuracy are measurable (WS-07).
- Anything the spec language cannot express is out of scope until the spec grows; this is deliberate.
- The spec is the source of truth for a dashboard: users edit the spec, and the app is regenerated from it.
