"""Compile a validated dashboard spec into parameterized SQL.

No LLM is involved here: every business term must resolve through the ontology and the
R2RML mapping, otherwise compilation fails with a suggestion list.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import jsonschema
from rdflib import URIRef

from .catalog import ROOT, Catalog, SpecError, TriplesMap

SCHEMA = json.loads((ROOT / "spec" / "dashboard.schema.json").read_text(encoding="utf-8"))
OPS = {"=", "!=", ">=", "<=", ">", "<"}
PLACEHOLDER = re.compile(r"\{(\w+)\}")


@dataclass
class Compiled:
    widget_id: str
    sql: str
    params: list
    columns: list[str]
    lineage: dict[str, str] = field(default_factory=dict)  # business term -> table.column


def validate_spec(spec: dict) -> None:
    try:
        jsonschema.validate(spec, SCHEMA)
    except jsonschema.ValidationError as e:
        path = "/".join(str(p) for p in e.absolute_path) or "<root>"
        raise SpecError(f"Spec invalid at {path}: {e.message}") from e
    ids = [w["id"] for w in spec["widgets"]]
    if len(ids) != len(set(ids)):
        raise SpecError("Widget ids must be unique")


class _Query:
    def __init__(self, cat: Catalog, base: TriplesMap):
        self.cat, self.base = cat, base
        self.aliases: dict[URIRef, str] = {base.uri: "t0"}
        self.joins: list[str] = []
        self.lineage: dict[str, str] = {}

    def col(self, prop: URIRef, term_label: str) -> str:
        if prop not in self.cat.binding:
            raise SpecError(f"Term '{term_label}' has no R2RML mapping")
        tm, column = self.cat.binding[prop]
        if tm.uri not in self.aliases:
            self._join(tm, term_label)
        self.lineage[term_label] = f"{tm.table}.{column}"
        return f'{self.aliases[tm.uri]}."{column}"'

    def _join(self, tm: TriplesMap, term_label: str) -> None:
        for pred, (parent, child_col, parent_col) in self.base.refs.items():
            if parent == tm.uri:
                alias = f"t{len(self.aliases)}"
                self.aliases[tm.uri] = alias
                self.joins.append(f'JOIN "{tm.table}" {alias} ON {alias}."{parent_col}" = t0."{child_col}"')
                return
        raise SpecError(f"'{term_label}' cannot be reached from {self.base.table} with a single join")


def _collect_measures(cat: Catalog, expr: str | list) -> list:
    """Resolve all Measure objects referenced by a measure name or MathJSON AST."""
    if isinstance(expr, str):
        return [cat.measure(expr)]
    if isinstance(expr, (int, float)) and not isinstance(expr, bool):
        return []
    if not isinstance(expr, list) or len(expr) < 2:
        raise SpecError(f"Invalid MathJSON expression: {expr!r}")
    out = []
    for arg in expr[1:]:
        if isinstance(arg, (str, list)):
            out.extend(_collect_measures(cat, arg))
    return out


def _compile_measure_leaf(cat: Catalog, q: _Query, base: TriplesMap, m) -> str:
    """Compile a single ontology Measure into its SQL aggregate expression."""
    def sub(match: re.Match) -> str:
        prop = cat.property_by_local_name(match.group(1))
        return q.col(prop, cat.display.get(prop, match.group(1)))

    if m.expression == "*":
        agg_sql = "COUNT(*)"
    else:
        inner = PLACEHOLDER.sub(sub, m.expression)
        agg_sql = f"{m.aggregation}({inner})"
    q.lineage[m.label] = f"{m.aggregation}({m.expression}) on {base.table}"
    return agg_sql


def _compile_mathjson(cat: Catalog, q: _Query, base: TriplesMap, expr: str | int | float | list) -> str:
    """Compile a strict MathJSON AST into safe SQL over aggregate measures."""
    if isinstance(expr, str):
        return _compile_measure_leaf(cat, q, base, cat.measure(expr))
    if isinstance(expr, (int, float)) and not isinstance(expr, bool):
        return repr(float(expr)) if isinstance(expr, float) else str(expr)
    if not isinstance(expr, list) or len(expr) < 2:
        raise SpecError(f"Invalid MathJSON expression: {expr!r}")

    op, args = expr[0], expr[1:]
    compiled_args = [_compile_mathjson(cat, q, base, a) for a in args]

    if op == "Add":
        if len(compiled_args) < 2:
            raise SpecError("MathJSON 'Add' requires at least 2 arguments")
        return "(" + " + ".join(compiled_args) + ")"
    if op == "Multiply":
        if len(compiled_args) < 2:
            raise SpecError("MathJSON 'Multiply' requires at least 2 arguments")
        return "(" + " * ".join(compiled_args) + ")"
    if op == "Subtract":
        if len(compiled_args) != 2:
            raise SpecError("MathJSON 'Subtract' requires exactly 2 arguments")
        return f"({compiled_args[0]} - {compiled_args[1]})"
    if op == "Divide":
        if len(compiled_args) != 2:
            raise SpecError("MathJSON 'Divide' requires exactly 2 arguments")
        return f"(CAST({compiled_args[0]} AS REAL) / NULLIF({compiled_args[1]}, 0))"
    if op == "Power":
        if len(compiled_args) != 2:
            raise SpecError("MathJSON 'Power' requires exactly 2 arguments")
        return f"POWER({compiled_args[0]}, {compiled_args[1]})"
    if op == "Sqrt":
        if len(compiled_args) != 1:
            raise SpecError("MathJSON 'Sqrt' requires exactly 1 argument")
        return f"SQRT(CASE WHEN {compiled_args[0]} >= 0 THEN {compiled_args[0]} END)"
    if op == "Ln":
        if len(compiled_args) != 1:
            raise SpecError("MathJSON 'Ln' requires exactly 1 argument")
        return f"LN(CASE WHEN {compiled_args[0]} > 0 THEN {compiled_args[0]} END)"
    if op == "Exp":
        if len(compiled_args) != 1:
            raise SpecError("MathJSON 'Exp' requires exactly 1 argument")
        return f"EXP({compiled_args[0]})"
    if op == "Abs":
        if len(compiled_args) != 1:
            raise SpecError("MathJSON 'Abs' requires exactly 1 argument")
        return f"ABS({compiled_args[0]})"
    if op == "Negate":
        if len(compiled_args) != 1:
            raise SpecError("MathJSON 'Negate' requires exactly 1 argument")
        return f"(-({compiled_args[0]}))"
    raise SpecError(f"Unsupported MathJSON operator: {op!r}")


def _format_mathjson(cat: Catalog, expr: str | int | float | list) -> str:
    """Format a measure name or MathJSON AST into readable business-language text."""
    if isinstance(expr, str):
        return cat.measure(expr).label
    if isinstance(expr, (int, float)) and not isinstance(expr, bool):
        return str(expr)
    op, args = expr[0], [_format_mathjson(cat, a) for a in expr[1:]]
    symbols = {"Add": " + ", "Subtract": " - ", "Multiply": " * ", "Divide": " / "}
    if op in symbols:
        return f"({symbols[op].join(args)})"
    if op == "Power":
        return f"({args[0]} ^ {args[1]})"
    if op == "Negate":
        return f"(-{args[0]})"
    return f"{op}({', '.join(args)})"


def compile_widget(cat: Catalog, w: dict) -> Compiled:
    raw_measure = w["measure"]
    is_formula = isinstance(raw_measure, list)
    measures = _collect_measures(cat, raw_measure)
    if not measures:
        raise SpecError("Measure expression must reference at least one ontology measure")
    on_classes = {m.on_class for m in measures}
    if len(on_classes) != 1:
        raise SpecError("All measures in a MathJSON formula must share the same ontology class")

    base = cat.map_for_class(measures[0].on_class)
    q = _Query(cat, base)
    agg_sql = _compile_mathjson(cat, q, base, raw_measure)
    measure_col = "value" if is_formula else measures[0].label

    dims = [(cat.dimension(t), t) for t in w.get("by", [])]
    select_cols, group_cols, names = [], [], []
    for uri, _ in dims:
        label = cat.display[uri]
        c = q.col(uri, label)
        select_cols.append(f'{c} AS "{label}"')
        group_cols.append(c)
        names.append(label)
    select_cols.append(f'{agg_sql} AS "{measure_col}"')
    names.append(measure_col)

    where, params = [], []
    for f in w.get("filters", []):
        uri = cat.dimension(f["term"])
        label = cat.display[uri]
        c = q.col(uri, label)
        op, val = f["op"], f["value"]
        if op == "in":
            if not isinstance(val, list) or not val:
                raise SpecError(f"Filter '{label}' with 'in' needs a non-empty list")
            where.append(f"{c} IN ({', '.join('?' for _ in val)})")
            params.extend(val)
        elif val == "@latest":
            tm, column = cat.binding[uri]
            if op != "=" or tm.uri != base.uri:
                raise SpecError("@latest is only supported as '=' on a column of the measure's own table")
            where.append(f'{c} = (SELECT MAX("{column}") FROM "{tm.table}")')
        elif op in OPS:
            where.append(f"{c} {op} ?")
            params.append(val)
        else:
            raise SpecError(f"Unsupported operator {op}")

    sql = f'SELECT {", ".join(select_cols)}\nFROM "{base.table}" t0'
    if q.joins:
        sql += "\n" + "\n".join(q.joins)
    if where:
        sql += "\nWHERE " + " AND ".join(where)
    if group_cols:
        sql += "\nGROUP BY " + ", ".join(group_cols)

    order = w.get("sort")
    if order:
        if is_formula and order["by"] == "value":
            key = "value"
        else:
            key = cat.display.get(cat.resolve(order["by"]))
        if key not in names:
            raise SpecError(f"Sort term '{order['by']}' must be the measure or one of the 'by' terms")
        sql += f'\nORDER BY "{key}" {order.get("dir", "desc").upper()}'
    elif group_cols and w["type"] != "line":
        sql += f'\nORDER BY "{measure_col}" DESC'
    if w.get("limit"):
        sql += f"\nLIMIT {int(w['limit'])}"
    if w["type"] == "kpi" and w.get("by"):
        raise SpecError("A kpi widget cannot have 'by' dimensions")
    return Compiled(w["id"], sql, params, names, q.lineage)


def compile_spec(cat: Catalog, spec: dict) -> list[Compiled]:
    validate_spec(spec)
    return [compile_widget(cat, w) for w in spec["widgets"]]


def interpretation(cat: Catalog, w: dict) -> str:
    """Business-language echo of what the widget will show."""
    text = _format_mathjson(cat, w["measure"])
    if w.get("by"):
        text += " by " + ", ".join(cat.display[cat.dimension(t)] for t in w["by"])
    parts = []
    for f in w.get("filters", []):
        label = cat.display[cat.dimension(f["term"])]
        val = "latest available" if f["value"] == "@latest" else f["value"]
        parts.append(f"{label} {f['op']} {val}")
    return text + (" | " + "; ".join(parts) if parts else "")


def load_spec(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
