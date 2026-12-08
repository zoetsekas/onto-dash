"""Load the ontology and R2RML mapping and resolve business terms to table columns.

The R2RML mapping is the single source of truth for where each ontology property lives.
Measures (aggregates) are declared in the ontology, because R2RML maps rows, not aggregates.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path

from rdflib import RDF, RDFS, Graph, Namespace, URIRef
from rdflib.namespace import SKOS

FIN = Namespace("http://example.org/finance#")
RR = Namespace("http://www.w3.org/ns/r2rml#")
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
ROOT = Path(__file__).resolve().parent.parent


class UnknownTerm(ValueError):
    def __init__(self, term: str, suggestions: list[str]):
        self.term, self.suggestions = term, suggestions
        hint = f" Did you mean: {', '.join(suggestions)}?" if suggestions else ""
        super().__init__(f"Unknown business term '{term}'.{hint}")


class SpecError(ValueError):
    pass


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _ident(name: str) -> str:
    if not IDENT.match(name):
        raise SpecError(f"Unsafe identifier in mapping: {name!r}")
    return name


@dataclass
class TriplesMap:
    uri: URIRef
    table: str
    cls: URIRef | None
    columns: dict[URIRef, str] = field(default_factory=dict)
    refs: dict[URIRef, tuple[URIRef, str, str]] = field(default_factory=dict)  # pred -> (parent, child, parent col)


@dataclass
class Measure:
    uri: URIRef
    label: str
    aggregation: str
    expression: str
    on_class: URIRef
    definition: str = ""


class Catalog:
    def __init__(self, ontology: Path | None = None, mapping: Path | None = None):
        ontology = ontology or ROOT / "ontology" / "finance.ttl"
        mapping = mapping or ROOT / "mappings" / "finance.r2rml.ttl"
        self.onto = Graph().parse(ontology, format="turtle")
        self.maps: dict[URIRef, TriplesMap] = {}
        self._load_mapping(Graph().parse(mapping, format="turtle"))
        self.binding: dict[URIRef, tuple[TriplesMap, str]] = {}
        for tm in self.maps.values():
            for pred, col in tm.columns.items():
                self.binding.setdefault(pred, (tm, col))
        self.labels: dict[str, URIRef] = {}
        self.display: dict[URIRef, str] = {}
        self._index_terms()
        self.measures = self._load_measures()

    # -- loading ---------------------------------------------------------------
    def _load_mapping(self, g: Graph) -> None:
        for tm in g.subjects(RDF.type, RR.TriplesMap):
            table = _ident(str(g.value(g.value(tm, RR.logicalTable), RR.tableName)))
            cls = g.value(g.value(tm, RR.subjectMap), RR["class"])
            t = TriplesMap(tm, table, cls)
            for pom in g.objects(tm, RR.predicateObjectMap):
                pred, om = g.value(pom, RR.predicate), g.value(pom, RR.objectMap)
                col = g.value(om, RR.column)
                if col is not None:
                    t.columns[pred] = _ident(str(col))
                else:
                    parent = g.value(om, RR.parentTriplesMap)
                    jc = g.value(om, RR.joinCondition)
                    t.refs[pred] = (parent, _ident(str(g.value(jc, RR.child))), _ident(str(g.value(jc, RR.parent))))
            self.maps[tm] = t

    def _index_terms(self) -> None:
        for s in set(self.onto.subjects(RDF.type, FIN.Dimension)) | set(self.onto.subjects(RDF.type, FIN.Measure)):
            label = str(self.onto.value(s, RDFS.label))
            self.display[s] = label
            names = [label, str(s).split("#")[-1]] + [str(a) for a in self.onto.objects(s, SKOS.altLabel)]
            for n in names:
                self.labels.setdefault(norm(n), s)

    def _load_measures(self) -> dict[URIRef, Measure]:
        out = {}
        for m in self.onto.subjects(RDF.type, FIN.Measure):
            agg = str(self.onto.value(m, FIN.aggregation)).upper()
            if agg not in {"SUM", "COUNT", "AVG", "MIN", "MAX"}:
                raise SpecError(f"Unsupported aggregation {agg}")
            out[m] = Measure(m, str(self.onto.value(m, RDFS.label)), agg,
                             str(self.onto.value(m, FIN.expression)), self.onto.value(m, FIN.onClass),
                             str(self.onto.value(m, SKOS.definition) or ""))
        return out

    # -- resolution ------------------------------------------------------------
    def resolve(self, term: str) -> URIRef:
        key = norm(term)
        if key in self.labels:
            return self.labels[key]
        cands = difflib.get_close_matches(key, list(self.labels), n=3, cutoff=0.6)
        raise UnknownTerm(term, sorted({self.display[self.labels[c]] for c in cands}))

    def measure(self, term: str) -> Measure:
        uri = self.resolve(term)
        if uri not in self.measures:
            raise SpecError(f"'{term}' is a dimension, not a measure")
        return self.measures[uri]

    def dimension(self, term: str) -> URIRef:
        uri = self.resolve(term)
        if uri in self.measures:
            raise SpecError(f"'{term}' is a measure; use it as the widget measure")
        return uri

    def map_for_class(self, cls: URIRef) -> TriplesMap:
        for tm in self.maps.values():
            if tm.cls == cls:
                return tm
        raise SpecError(f"No R2RML mapping for class {cls}")

    def property_by_local_name(self, name: str) -> URIRef:
        return FIN[name]

    def all_terms(self) -> dict[str, list[str]]:
        dims = sorted(self.display[s] for s in self.display if s not in self.measures)
        return {"measures": sorted(m.label for m in self.measures.values()), "dimensions": dims}
