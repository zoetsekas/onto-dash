"""Build compact ontology-slice prompts for Gemma-4-E4B LoRA training and inference.

Strictly adheres to ADR 0002 & ADR 0016: only business terms (labels, synonyms,
definitions) and spec/MathJSON rules are included—never R2RML, SQL, or React code.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from rdflib import RDFS
from rdflib.namespace import SKOS

from compiler.catalog import Catalog, norm

SYSTEM_PROMPT = (
    "You are an analytical dashboard specification generator for finance analysts.\n"
    "Convert the analyst's request into a valid JSON dashboard spec using ONLY the "
    "measures and dimensions in the provided Ontology Slice.\n"
    "Rules:\n"
    "- Widget types: kpi, bar, line, table (kpi cannot have 'by').\n"
    "- Filter operators: =, !=, >=, <=, >, <, in. Use \"@latest\" for the latest date.\n"
    "- For derived math formulas over measures, use MathJSON arrays with allowed operators: "
    "Add, Subtract, Multiply, Divide, Power, Sqrt, Ln, Exp, Abs, Negate.\n"
    "- When a widget uses a MathJSON measure and sorts by the computed metric, set sort.by to \"value\".\n"
    "- Output ONLY valid JSON matching the dashboard spec schema."
)


@dataclass
class TermInfo:
    label: str
    kind: str  # "Measure" or "Dimension"
    synonyms: list[str]
    definition: str


def extract_term_infos(cat: Catalog) -> list[TermInfo]:
    """Extract all measures and dimensions with their SKOS synonyms and definitions."""
    infos: list[TermInfo] = []
    for uri, label in sorted(cat.display.items(), key=lambda kv: kv[1]):
        kind = "Measure" if uri in cat.measures else "Dimension"
        syns = [str(a) for a in cat.onto.objects(uri, SKOS.altLabel)]
        defn = str(cat.onto.value(uri, SKOS.definition) or "")
        infos.append(TermInfo(label=label, kind=kind, synonyms=syns, definition=defn))
    return infos


def retrieve_ontology_slice(
    cat: Catalog,
    query: str,
    required_labels: set[str] | None = None,
    max_measures: int = 8,
    max_dimensions: int = 8,
) -> list[TermInfo]:
    """Retrieve relevant ontology terms (plus distractors) for a user request."""
    infos = extract_term_infos(cat)
    q_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
    q_norm = norm(query)

    def score(info: TermInfo) -> tuple[int, int]:
        if required_labels and info.label in required_labels:
            return (100, 0)
        hits = 0
        for text in [info.label] + info.synonyms + [info.definition]:
            t_tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
            hits += len(q_tokens & t_tokens)
            if norm(text) and norm(text) in q_norm:
                hits += 3
        return (hits, 0)

    measures = sorted([i for i in infos if i.kind == "Measure"], key=score, reverse=True)[:max_measures]
    dims = sorted([i for i in infos if i.kind == "Dimension"], key=score, reverse=True)[:max_dimensions]
    return measures + dims


def format_ontology_slice(terms: list[TermInfo]) -> str:
    lines = ["Measures:"]
    for t in terms:
        if t.kind == "Measure":
            syn = f" (synonyms: {', '.join(t.synonyms)})" if t.synonyms else ""
            lines.append(f"- {t.label}{syn}")
    lines.append("\nDimensions:")
    for t in terms:
        if t.kind == "Dimension":
            syn = f" (synonyms: {', '.join(t.synonyms)})" if t.synonyms else ""
            lines.append(f"- {t.label}{syn}")
    return "\n".join(lines)


def build_user_prompt(request: str, terms: list[TermInfo]) -> str:
    return f"### Ontology Slice\n{format_ontology_slice(terms)}\n\n### Analyst Request\n{request}"


def build_messages(request: str, terms: list[TermInfo], target_json: str | None = None) -> list[dict]:
    msgs = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_prompt(request, terms)},
    ]
    if target_json is not None:
        msgs.append({"role": "assistant", "content": target_json})
    return msgs
