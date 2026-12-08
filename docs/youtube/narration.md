# YouTube Narration Script — onto-dash: Finance Analytical Dashboard

## Chapter 1: Architecture & The Problem (00:00)
"Welcome to onto-dash, an open-source finance analytical dashboard system built around a strict rule: the LLM never writes SQL, never sees physical table names, and never writes UI code. Instead, it translates a finance analyst's request into a declarative JSON dashboard specification using governed business terms—and everything downstream is deterministic, testable code."

## Chapter 2: FIBO Ontology, R2RML & MathJSON (00:22)
"Business terms, synonyms, and definitions live in an OWL and SKOS ontology aligned with EDM Council's FIBO standard, while R2RML maps those concepts to relational tables and joins. For complex financial math like Sharpe Ratios, Information Ratios, and annualized compound returns, we use a strict MathJSON subset that compiles safely into parameterized SQL with divide-by-zero guards and full column lineage."

## Chapter 3: Fine-Tuning Gemma-4-E4B with LoRA (00:46)
"To run locally with low latency, we generated 2,400 compiler-verified training pairs and 120 held-out evaluation examples. On our 25-example WS-07 benchmark, base Gemma-4-E4B-it produced valid JSON 80 percent of the time, but zero percent compiled. After one epoch of LoRA fine-tuning on an RTX 5090, valid JSON, compiler pass rate, SQLite execution, and exact MathJSON measure accuracy all jumped from zero to 100 percent."

## Chapter 4: Using the Gradio Workbench & Prompt Builder (01:12)
"Inside the Finance Analytical Dashboard workbench, analysts can pick from pre-defined prompts, use inline LSP autocomplete with arrow keys and Tab, or compose multi-widget queries visually in the Prompt Builder tab. You can also inspect the Ontology and R2RML tabs, tune temperature and ontology slice limits, and follow the four-step progress indicator from ontology retrieval to SQL compilation."

## Chapter 5: React + Vite Preview & Open Source (01:38)
"Finally, the FastAPI backend executes the compiled SQL against SQLite and renders the live KPI cards, bar charts, and tables inside a single React, TypeScript, and Vite application—alongside the generated spec and SQL code for full auditability. Check out the full source code, ADRs, and LoRA pipeline on GitHub at zoetsekas/onto-dash."
