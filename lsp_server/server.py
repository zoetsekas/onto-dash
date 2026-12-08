"""Language Server (LSP) for onto-dash business terms, UI elements, and MathJSON (ADR 0014 / WS-10).

Provides:
- Completion for ontology measures, dimensions, synonyms, UI widget types/clauses, and MathJSON operators
- Hover documentation (SKOS definitions, synonyms, and R2RML table.column lineage)
- Diagnostics for spec JSON (schema + UnknownTerm suggestions) and prompt term mentions

Can run over stdio (`python -m lsp_server.server`) or be imported by the FastAPI backend.
"""
from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass
from typing import Any

from rdflib.namespace import SKOS

from compiler.catalog import Catalog, SpecError, UnknownTerm, norm
from compiler.compile import validate_spec

UI_ELEMENTS = [
    ("kpi", "Widget type", "Single-value KPI card (cannot have 'by' dimensions)."),
    ("bar", "Widget type", "Bar chart grouped by 1-3 dimensions."),
    ("line", "Widget type", "Time-series / ordered line chart."),
    ("table", "Widget type", "Tabular breakdown with up to 3 dimensions."),
    ("by", "Spec clause", "Group-by dimensions list (max 3)."),
    ("filters", "Spec clause", "List of {term, op, value} filter predicates."),
    ("sort", "Spec clause", "Sort order: {by, dir: 'asc'|'desc'}."),
    ("limit", "Spec clause", "Maximum rows/bars to return (1-1000)."),
    ("@latest", "Filter value", "Resolves to MAX(date) on the measure's table."),
]

MATHJSON_OPS = [
    ("Add", "MathJSON", "Add(a, b, ...) -> a + b + ..."),
    ("Subtract", "MathJSON", "Subtract(a, b) -> a - b"),
    ("Multiply", "MathJSON", "Multiply(a, b, ...) -> a * b * ..."),
    ("Divide", "MathJSON", "Divide(a, b) -> a / NULLIF(b, 0)"),
    ("Power", "MathJSON", "Power(base, exp) -> POWER(base, exp)"),
    ("Sqrt", "MathJSON", "Sqrt(x) -> SQRT(x) (non-negative guard)"),
    ("Ln", "MathJSON", "Ln(x) -> natural log LN(x) (positive guard)"),
    ("Exp", "MathJSON", "Exp(x) -> EXP(x)"),
    ("Abs", "MathJSON", "Abs(x) -> ABS(x)"),
    ("Negate", "MathJSON", "Negate(x) -> -x"),
]


@dataclass
class CompletionItemData:
    label: str
    kind: str  # "Measure" | "Dimension" | "UI" | "MathJSON"
    detail: str
    documentation: str


class LanguageService:
    """Core language service backed by compiler.catalog.Catalog."""

    def __init__(self, cat: Catalog | None = None):
        self.cat = cat or Catalog()
        self._items = self._build_items()

    def _build_items(self) -> list[CompletionItemData]:
        items: list[CompletionItemData] = []
        for uri, label in sorted(self.cat.display.items(), key=lambda kv: kv[1]):
            is_measure = uri in self.cat.measures
            syns = [str(a) for a in self.cat.onto.objects(uri, SKOS.altLabel)]
            defn = str(self.cat.onto.value(uri, SKOS.definition) or "")
            if is_measure:
                m = self.cat.measures[uri]
                lineage = f"{m.aggregation}({m.expression})"
                detail = f"Measure • {lineage}"
            else:
                binding = self.cat.binding.get(uri)
                lineage = f"{binding[0].table}.{binding[1]}" if binding else "unmapped"
                detail = f"Dimension • {lineage}"
            doc_parts = [defn] if defn else []
            if syns:
                doc_parts.append(f"Synonyms: {', '.join(syns)}")
            doc_parts.append(f"Lineage: `{lineage}`")
            items.append(
                CompletionItemData(
                    label=label,
                    kind="Measure" if is_measure else "Dimension",
                    detail=detail,
                    documentation="\n\n".join(doc_parts),
                )
            )
        for name, kind, doc in UI_ELEMENTS:
            items.append(CompletionItemData(label=name, kind="UI", detail=kind, documentation=doc))
        for op, kind, doc in MATHJSON_OPS:
            items.append(CompletionItemData(label=op, kind="MathJSON", detail=kind, documentation=doc))
        return items

    def complete(self, prefix: str = "", limit: int = 20) -> list[dict[str, str]]:
        p = norm(prefix)
        scored: list[tuple[int, CompletionItemData]] = []
        for item in self._items:
            n = norm(item.label)
            if not p or n.startswith(p):
                scored.append((0, item))
            elif p in n:
                scored.append((1, item))
            else:
                ratio = difflib.SequenceMatcher(None, p, n).ratio()
                if ratio >= 0.5:
                    scored.append((2, item))
        scored.sort(key=lambda pair: (pair[0], pair[1].label))
        return [
            {
                "label": it.label,
                "kind": it.kind,
                "detail": it.detail,
                "documentation": it.documentation,
            }
            for _, it in scored[:limit]
        ]

    def hover(self, token: str) -> str | None:
        for item in self._items:
            if norm(item.label) == norm(token):
                return f"**{item.label}** ({item.detail})\n\n{item.documentation}"
        try:
            uri = self.cat.resolve(token)
            label = self.cat.display[uri]
            return self.hover(label)
        except UnknownTerm:
            return None

    def diagnose_text(self, text: str) -> list[dict[str, Any]]:
        """Validate either a JSON spec or highlight unknown quoted/backticked terms."""
        stripped = text.strip()
        if stripped.startswith("{"):
            try:
                spec = json.loads(stripped)
                validate_spec(spec)
                for w in spec.get("widgets", []):
                    self._check_measure(w["measure"])
                    for dim in w.get("by", []):
                        self.cat.dimension(dim)
                    for flt in w.get("filters", []):
                        self.cat.dimension(flt["term"])
                return []
            except (json.JSONDecodeError, SpecError, UnknownTerm) as exc:
                return [{"severity": "error", "message": str(exc)}]
        return []

    def _check_measure(self, expr: str | list) -> None:
        if isinstance(expr, str):
            self.cat.measure(expr)
        elif isinstance(expr, list):
            for arg in expr[1:]:
                if isinstance(arg, (str, list)):
                    self._check_measure(arg)


def run_stdio_server() -> None:
    """Start pygls LSP server over stdio for VS Code or LSP test clients."""
    from lsprotocol import types as lsp
    from pygls.lsp.server import LanguageServer

    service = LanguageService()
    server = LanguageServer("onto-dash-lsp", "0.1.0")

    @server.feature(lsp.TEXT_DOCUMENT_COMPLETION)
    def completions(params: lsp.CompletionParams) -> lsp.CompletionList:
        doc = server.workspace.get_text_document(params.text_document.uri)
        line = doc.lines[params.position.line][: params.position.character] if params.position.line < len(doc.lines) else ""
        m = re.search(r"([A-Za-z0-9_@ -]+)$", line)
        prefix = m.group(1).strip() if m else ""
        kind_map = {
            "Measure": lsp.CompletionItemKind.Variable,
            "Dimension": lsp.CompletionItemKind.Field,
            "UI": lsp.CompletionItemKind.Keyword,
            "MathJSON": lsp.CompletionItemKind.Function,
        }
        items = [
            lsp.CompletionItem(
                label=c["label"],
                kind=kind_map.get(c["kind"], lsp.CompletionItemKind.Text),
                detail=c["detail"],
                documentation=c["documentation"],
            )
            for c in service.complete(prefix)
        ]
        return lsp.CompletionList(is_incomplete=False, items=items)

    @server.feature(lsp.TEXT_DOCUMENT_HOVER)
    def hover(params: lsp.HoverParams) -> lsp.Hover | None:
        doc = server.workspace.get_text_document(params.text_document.uri)
        word = doc.word_at_position(params.position)
        md = service.hover(word) if word else None
        if not md:
            return None
        return lsp.Hover(contents=lsp.MarkupContent(kind=lsp.MarkupKind.Markdown, value=md))

    @server.feature(lsp.TEXT_DOCUMENT_DID_CHANGE)
    def did_change(params: lsp.DidChangeTextDocumentParams) -> None:
        doc = server.workspace.get_text_document(params.text_document.uri)
        diags = [
            lsp.Diagnostic(
                range=lsp.Range(start=lsp.Position(0, 0), end=lsp.Position(0, 1)),
                message=d["message"],
                severity=lsp.DiagnosticSeverity.Error,
            )
            for d in service.diagnose_text(doc.source)
        ]
        server.text_document_publish_diagnostics(lsp.PublishDiagnosticsParams(uri=doc.uri, diagnostics=diags))

    server.start_io()


if __name__ == "__main__":
    run_stdio_server()
