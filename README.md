# onto-dash — Finance Analytical Dashboard

Business-terminology analytical dashboards over relational data, powered by **FIBO / OWL / SKOS**, **R2RML**, **MathJSON**, a deterministic **SQL compiler**, a **`google/gemma-4-E4B-it` LoRA** adapter, an **LSP autocomplete service**, and a **React + TypeScript + Vite** renderer inside a **Gradio ML Workbench**.

> **Core rule ([ADR 0002](docs/adr/0002-llm-produces-dashboard-spec.md)):** The LLM only produces a JSON dashboard spec using ontology business terms and MathJSON formulas. It never sees physical table/column names and never writes SQL or UI code. Everything downstream is deterministic, tested code.

---

## Architecture & Pipeline

```text
Finance Analyst Request (with inline LSP autocomplete & Prompt Builder)
  │
  ▼  1. Ontology Slice Retrieval (FIBO + OWL/SKOS labels & synonyms)
google/gemma-4-E4B-it + LoRA
  │
  ▼  2. JSON Dashboard Spec + MathJSON Formulas (schema-validated)
Deterministic Compiler (compiler/compile.py + mappings/finance.r2rml.ttl)
  │
  ▼  3. Parameterized SQL + Lineage -> SQLite (data/sample.sqlite)
FastAPI Backend (backend/app.py) -> React + TypeScript + Vite UI (web/)
```

---

## Screenshots

### Generated Dashboard (Gemma-4 LoRA + MathJSON + Compiled SQL + React Preview)
![Generated Dashboard](docs/images/workbench-generated.png)

### Guided Prompt Builder & Ontology Inspector
| Initial Workbench | Prompt Builder | Ontology (FIBO + Finance) |
|---|---|---|
| ![Initial Workbench](docs/images/workbench-initial.png) | ![Prompt Builder](docs/images/prompt-builder.png) | ![Ontology Tab](docs/images/ontology-tab.png) |

---

## WS-07 Evaluation Results (`google/gemma-4-E4B-it`, 25 held-out examples)

| Metric | Base `gemma-4-E4B-it` | Fine-Tuned LoRA (1 epoch, 2,400 verified pairs) |
|---|---:|---:|
| Valid JSON Rate | 80.0% | **100.0%** |
| Compiler Pass Rate | 0.0% | **100.0%** |
| SQLite Execution Rate | 0.0% | **100.0%** |
| Exact Measure / MathJSON Match | 0.0% | **100.0%** |

---

## Repository Layout

- `ontology/` — `finance.ttl` (FIBO-aligned OWL/SKOS measures & dimensions), `fetch_fibo.py` (EDM Council FIBO downloader), `fibo_slice.ttl`
- `mappings/` — `finance.r2rml.ttl` (R2RML bindings from ontology properties to tables/columns/joins)
- `spec/` — `dashboard.schema.json` (JSON Schema with strict MathJSON subset) and examples
- `compiler/` — `catalog.py`, `compile.py`, `cli.py` (deterministic spec validator & parameterized SQL compiler with lineage)
- `data/` — `build_sample_db.py` (deterministic SQLite generator), `train.jsonl` (2,400 verified pairs), `eval_ws07.jsonl` (120 held-out pairs)
- `training/` — `prompt_builder.py`, `generate_dataset.py`, `train_lora.py`, `eval_ws07.py`
- `lsp_server/` — `server.py` (pygls LSP + FastAPI WebSocket/REST autocomplete for business terms, UI elements, and MathJSON operators)
- `backend/` — `app.py` (FastAPI API + static serving of `web/dist`)
- `web/` — React + TypeScript + Vite dashboard renderer (`kpi`, `bar`, `line`, `table` + SQL/lineage inspector)
- `workbench/` — `gradio_app.py` (Finance Analytical Dashboard workbench with presets, inline LSP autocomplete, 4-step progress indicator, LLM settings, Prompt Builder, Ontology/R2RML tabs, and User Guide)
- `docs/` — Architecture Decision Records (`docs/adr/0001`–`0016`), Workstreams (`docs/workstreams/WS-01`–`WS-10`), and screenshots (`docs/images/`)
- `tests/` — `pytest` suite (`test_compiler.py`, `test_lsp.py`, `test_backend.py`)

---

## Quick Start

### 1. Core Compiler & Tests
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m data.build_sample_db
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m compiler.cli spec/examples/portfolio_overview.json
```

### 2. Build React + Vite Frontend
```powershell
cd web
npm install
npm run build
cd ..
```

### 3. ML / LoRA Training & Workbench
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-train.txt
# Optional: re-fetch FIBO modules and regenerate compiler-verified datasets
.\.venv\Scripts\python.exe -m ontology.fetch_fibo
.\.venv\Scripts\python.exe -m training.generate_dataset

# Train LoRA on google/gemma-4-E4B-it (requires HuggingFace access/HF_TOKEN)
.\.venv\Scripts\python.exe -m training.train_lora --epochs 1 --batch-size 1
.\.venv\Scripts\python.exe -m training.eval_ws07 --adapter checkpoints/gemma4-e4b-onto-dash-lora --limit 25

# Launch Finance Analytical Dashboard (Gradio on :7860 + FastAPI/React on :8010)
.\.venv\Scripts\python.exe -m workbench.gradio_app
```

---

## Design Documentation
All design decisions and implementation tracking live in [`docs/`](docs/README.md) (ADRs `0001`–`0016` and Workstreams `WS-01`–`WS-10`).
