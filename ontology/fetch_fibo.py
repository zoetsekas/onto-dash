"""Download and extract a focused FIBO ontology slice for onto-dash (WS-01).

Fetches selected EDM Council FIBO RDF/OWL modules from GitHub, parses them with
rdflib, and writes a compact Turtle summary (`ontology/fibo_slice.ttl`) containing
real FIBO URIs, labels, definitions, and synonyms for reference and alignment.
"""
from __future__ import annotations

import urllib.request
from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS
from rdflib.namespace import OWL, SKOS

ROOT = Path(__file__).resolve().parent.parent
FIBO_DIR = ROOT / "ontology" / "fibo"
OUT_TTL = ROOT / "ontology" / "fibo_slice.ttl"

FIBO_BASE = "https://raw.githubusercontent.com/edmcouncil/fibo/master/"
FIBO_MODULES = [
    "FBC/ProductsAndServices/ClientsAndAccounts.rdf",
    "SEC/Securities/SecuritiesIdentification.rdf",
    "SEC/Equities/EquityInstruments.rdf",
    "FND/Accounting/CurrencyAmount.rdf",
    "IND/MarketIndices/BasketIndices.rdf",
]

AV = Namespace("https://www.omg.org/spec/Commons/AnnotationVocabulary/")
FIBO_AV = Namespace("https://spec.edmcouncil.org/fibo/ontology/FND/Utilities/AnnotationVocabulary/")


def download_fibo(force: bool = False) -> list[Path]:
    FIBO_DIR.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for rel in FIBO_MODULES:
        dest = FIBO_DIR / Path(rel).name
        if force or not dest.exists():
            url = FIBO_BASE + rel
            print(f"Downloading {url} -> {dest.name}")
            req = urllib.request.Request(url, headers={"User-Agent": "onto-dash/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                dest.write_bytes(resp.read())
        paths.append(dest)
    return paths


def extract_slice(rdf_paths: list[Path], out_path: Path = OUT_TTL) -> Graph:
    src = Graph()
    for p in rdf_paths:
        src.parse(p, format="xml")

    out = Graph()
    out.bind("rdfs", RDFS)
    out.bind("owl", OWL)
    out.bind("skos", SKOS)

    for s in set(src.subjects(RDF.type, OWL.Class)) | set(src.subjects(RDF.type, OWL.DatatypeProperty)) | set(src.subjects(RDF.type, OWL.ObjectProperty)):
        if not str(s).startswith("https://spec.edmcouncil.org/fibo/"):
            continue
        rdf_type = src.value(s, RDF.type)
        label = src.value(s, RDFS.label)
        if not label:
            continue
        out.add((s, RDF.type, rdf_type))
        out.add((s, RDFS.label, label))
        defn = src.value(s, SKOS.definition)
        if defn:
            out.add((s, SKOS.definition, defn))
        for syn in list(src.objects(s, AV.synonym)) + list(src.objects(s, FIBO_AV.synonym)):
            out.add((s, SKOS.altLabel, syn))

    out.serialize(destination=out_path, format="turtle")
    print(f"Wrote {len(out)} triples to {out_path}")
    return out


if __name__ == "__main__":
    files = download_fibo()
    extract_slice(files)
