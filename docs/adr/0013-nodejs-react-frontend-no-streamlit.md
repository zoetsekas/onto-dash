# ADR 0013: Node.js and React front end; Streamlit removed

- Status: Accepted
- Date: 2026-12-07
- Workstreams: WS-03, WS-09, WS-08
- Supersedes: the "Streamlit stays as a reference renderer" clause of ADR 0012

## Context
The product owner prefers a Node.js and React solution over Streamlit. ADR 0012 had already chosen React,
FastAPI and WebSockets for live editing, but kept Streamlit as a demo renderer. Keeping a second UI means a
second implementation of every widget to maintain and test.

## Decision
- The user interface is a **React + TypeScript** application, built and tested with **Node.js** tooling
  (Vite, a TypeScript test runner, ESLint). It lives in `web/`.
- **Streamlit is removed** from the repository (`app/` deleted; dependency dropped). It stays available in
  git history as a reference for widget behavior.
- The **backend remains Python (FastAPI)** for now, because the catalog, R2RML parsing (rdflib), spec
  validation and compiler are Python and already tested. The WebSocket protocol in ADR 0012 is
  language-neutral.
- The **spec JSON Schema is the shared contract**: TypeScript types are generated from
  `spec/dashboard.schema.json`, and the client validates specs and patches with ajv before sending.

## Alternatives considered
- **Full Node.js backend.** One language end to end, but it requires porting the catalog and compiler:
  Turtle and R2RML parsing (for example with N3.js), JSON Schema validation (ajv), and SQL building, plus
  re-creating the test suite. It duplicates working code and delays the UI. Not chosen now.
- **Keep Streamlit as a demo.** Rejected: a second widget implementation to maintain.

## Consequences
- Two toolchains (Python and Node) in one repository; CI must run both (WS-08).
- Widget behavior now lives only in React, so shared test cases for the spec-to-widget mapping matter.
- The backend language can be revisited later without changing the UI, provided the protocol and schema
  stay the contract. If a Node backend is preferred, say so and a follow-up ADR will cover the port.
