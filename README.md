# onto-dash

Business-terminology dashboards over relational data.

Pipeline: business request -> dashboard spec (JSON, ontology terms) -> deterministic compiler
(spec -> SQL using R2RML term bindings) -> React UI served by a FastAPI backend.

The LLM only produces the spec. Everything below it is fixed, testable code.

## Layout
- `ontology/`  finance ontology (Turtle) + SHACL shapes
- `mappings/`  R2RML mapping (Turtle) binding ontology terms to tables/columns
- `spec/`      dashboard spec JSON schema + examples
- `compiler/`  spec validator and SQL compiler
- `web/`       (planned) React + TypeScript front end, built with Node tooling
- `data/`      sample SQLite database builder
- `tests/`     pytest suite

## Quick start
```
pip install -r requirements.txt
python -m pytest
python -m compiler.cli spec/examples/portfolio_overview.json
```

## Design first
Design decisions are in `docs/` (ADRs and workstreams); start at `docs/README.md`.
