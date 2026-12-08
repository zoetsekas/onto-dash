# ADR 0011: Live chat-and-preview editing with spec patches

- Status: Accepted
- Date: 2026-12-07
- Workstreams: WS-09, WS-04, WS-05

## Context
Users should describe a dashboard in chat, see it update almost immediately, and adjust visual aspects
(chart type, colors, layout, formats) either by chat or by direct controls. The LLM call is the slow step
(seconds); compiling a spec and rendering it is fast. The current spec (ADR 0002) describes data only, not
appearance.

## Decision
1. **The spec stays the single source of truth.** Chat and direct controls both edit the same server-held
   spec. The server keeps a versioned history, which gives undo and redo.
2. **Edits are patches, not rewrites.** The LLM emits an RFC 6902 JSON Patch against the current spec
   (or a small set of typed edit operations that map to one). The property panel emits the same patches
   without calling the LLM. Every patch is validated against the schema and the catalog before it is applied.
3. **Add a bounded `presentation` section to the spec schema:** named theme and palette, per-widget options
   (chart type, orientation, stacked or grouped, number and date formats, axis labels, legend, color mapping),
   and grid placement and size. The LLM may only choose from these options. Free-form CSS or code is not
   accepted; requests outside the options are refused or flagged.
4. **Only changed widgets are re-queried.** The server recompiles affected widgets, serves results from a
   cache keyed by compiled SQL, parameters and data version, and debounces rapid edits.
5. **After every edit the server returns an interpretation echo that states what changed in business terms**,
   so a visual tweak is visibly separate from a change in data meaning.
6. **Ambiguous visual requests** ("make it cleaner") get a few preset choices, not a guess.

## Alternatives considered
- Regenerate the full spec on every chat turn: slower, and risks unrelated changes between turns.
- Let the LLM emit CSS or component code for visual changes: unbounded and hard to review (see ADR 0006).

## Consequences
- Direct controls feel instant because they bypass the LLM.
- The schema, compiler and renderer must all support `presentation`; it needs its own versioning.
- Patch validity and "did the data meaning change" become evaluation targets (WS-07).
