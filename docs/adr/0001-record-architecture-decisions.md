# ADR 0001: Record architecture decisions

- Status: Accepted
- Date: 2026-12-07
- Workstreams: all

## Context
The system combines ontologies, R2RML, an LLM and generated UI. Decisions here are easy to lose and
expensive to reverse. The team wants to capture design before implementation.

## Decision
Keep Architecture Decision Records in `docs/adr/`, one file per decision, numbered, using
`0000-template.md`. Accepted ADRs are not edited except for typos and status; a changed decision gets a
new ADR that supersedes the old one. Implementation work is tracked as workstreams in `docs/workstreams/`
that reference ADRs.

## Alternatives considered
- Wiki pages: drift from the code and carry no review history.
- Design only in issues: hard to find later.

## Consequences
Small overhead per decision, in exchange for a reviewable history that lives with the code.
