# YouTube Upload Metadata

## Title
FIBO + R2RML + Gemma-4-E4B LoRA: Building a Deterministic Finance Analytical Dashboard (MathJSON + LSP + React)

## Description
In this walkthrough, we build **onto-dash** (`Finance Analytical Dashboard`)—an end-to-end system that turns natural-language finance analyst requests into auditable, deterministic dashboards without ever letting the LLM write SQL or UI code.

🔗 **GitHub Repository:** https://github.com/zoetsekas/onto-dash

### What We Built
- **Semantic Source of Truth:** OWL/SKOS finance ontology aligned with EDM Council **FIBO** (`ontology/finance.ttl`, `ontology/fibo_slice.ttl`) and **R2RML** table/column/join mappings (`mappings/finance.r2rml.ttl`).
- **Deterministic Compiler + MathJSON:** Strict MathJSON subset (`Add`, `Subtract`, `Multiply`, `Divide`, `Power`, `Sqrt`, `Ln`, `Exp`, `Abs`, `Negate`) compiled into parameterized SQL with `NULLIF` division guards and full term-to-column lineage (`compiler/compile.py`).
- **Gemma-4-E4B-it LoRA Fine-Tuning:** Trained on 2,400 compiler-verified `(request, ontology_slice) -> JSON spec` pairs on an RTX 5090. On our WS-07 held-out benchmark, compiler pass rate and exact MathJSON accuracy jumped from **0% (base)** to **100% (LoRA)**.
- **LSP Autocomplete:** `pygls` + FastAPI WebSocket/REST language service for business terms, UI elements, and MathJSON operators (`lsp_server/server.py`).
- **Gradio Workbench + React/Vite Renderer:** Presets, inline `Up`/`Down`/`Tab` LSP autocomplete, 4-step progress indicator, Guided Prompt Builder, Ontology/R2RML inspector tabs, and a React + TypeScript + Vite dashboard renderer (`web/`).

### Chapters
00:00 Architecture & Why the LLM Never Writes SQL
00:26 FIBO Ontology, R2RML Mappings & MathJSON Formulas
01:00 Fine-Tuning Gemma-4-E4B-it with LoRA (0% to 100% on WS-07)
01:38 Using the Gradio Workbench, LSP Autocomplete & Prompt Builder
02:04 React + Vite Preview, Generated Code & GitHub Repo

### Tags
FIBO, R2RML, Gemma 4, LoRA, Fine-Tuning, MathJSON, Gradio, React, Vite, FastAPI, LSP, Finance Analytics, Semantic Layer, Knowledge Graph, PyTorch
