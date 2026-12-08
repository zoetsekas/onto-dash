# ADR 0015: MathJSON subset for ad-hoc derived measure formulas

- Status: Accepted
- Date: 2026-12-07
- Workstreams: WS-02, WS-04, WS-07
- Extends: ADR 0004, ADR 0005

## Context
Finance analysts frequently ask for ad-hoc arithmetic combinations of governed measures—such as ratios (`X / Y`), spreads (`X - Y`), weighted metrics, Sharpe-like risk-adjusted returns, and compound growth rates—without waiting for a new measure to be added to `ontology/*.ttl`. ADR 0004 noted that single-table aggregates alone cannot express these, and ADR 0002 forbids letting the LLM emit raw SQL.

## Decision
- Extend `widget.measure` in `spec/dashboard.schema.json` to accept either:
  - a single ontology measure name (`string`), or
  - a **strict MathJSON subset** (`["Op", arg1, ...]`) whose leaves are ontology measure names (`string`) or finite numeric constants (`number`).
- The allowed MathJSON operators are explicitly allowlisted in the schema and compiler:
  `Add`, `Subtract`, `Multiply`, `Divide`, `Power`, `Sqrt`, `Ln`, `Exp`, `Abs`, `Negate`.
- `compiler/compile.py` resolves every measure leaf through `Catalog`, compiles each aggregate sub-expression deterministically, guards division with `NULLIF(..., 0)`, guards `Sqrt`/`Ln` domains where needed, and aggregates lineage across all referenced measures.
- Standard, reusable KPIs still belong in `ontology/*.ttl` (ADR 0004); ad-hoc spec formulas are for analyst-composed expressions over those governed measures.

## Alternatives considered
- **Free-form infix string / FEEL parser:** Harder to constrain with JSON Schema decoding on a 4B local model and requires a custom expression parser.
- **Raw SQL expressions in the spec:** Rejected under ADR 0002 and ADR 0009 (SQL injection and metric drift risk).
- **OpenMath / Content MathML:** XML/RDF-heavy for JSON dashboard specs; better suited for ontology-level semantics if needed later.

## Consequences
- Every valid formula in a dashboard spec is standard MathJSON, easy to grammar-constrain during LLM inference and easy to render as readable math in the React UI.
- Measure leaves are restricted to compatible-grain measures until multi-CTE / external metrics-layer support (ADR 0010) is added.
