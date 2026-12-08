import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from compiler.catalog import Catalog, SpecError, UnknownTerm  # noqa: E402
from compiler.compile import compile_spec, compile_widget, interpretation, load_spec, validate_spec  # noqa: E402
from data.build_sample_db import build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "spec" / "examples" / "portfolio_overview.json"


@pytest.fixture(scope="module")
def cat():
    return Catalog()


@pytest.fixture()
def db(tmp_path):
    p = tmp_path / "t.sqlite"
    build(str(p))
    con = sqlite3.connect(p)
    yield con
    con.close()


def widget(**kw):
    base = {"id": "w", "type": "bar", "measure": "Market Value"}
    base.update(kw)
    return base


def test_synonyms_resolve_to_same_term(cat):
    assert cat.resolve("MV") == cat.resolve("market value") == cat.resolve("AUM")
    assert cat.resolve("gics sector") == cat.resolve("Sector")


def test_unknown_term_suggests_close_match(cat):
    with pytest.raises(UnknownTerm) as e:
        cat.resolve("Sectr")
    assert "Sector" in e.value.suggestions


def test_dimension_is_not_a_measure(cat):
    with pytest.raises(SpecError):
        cat.measure("Sector")
    with pytest.raises(SpecError):
        compile_widget(cat, widget(by=["Market Value"]))


def test_join_resolved_from_r2rml(cat):
    c = compile_widget(cat, widget(by=["Sector"]))
    assert 'JOIN "security"' in c.sql and "portfolio" not in c.sql
    assert c.lineage["Sector"] == "security.sector"


def test_filters_are_parameterized(cat):
    c = compile_widget(cat, widget(by=["Sector"], filters=[{"term": "Portfolio", "op": "=", "value": "x'; DROP TABLE position;--"}]))
    assert "DROP" not in c.sql and c.params == ["x'; DROP TABLE position;--"]


def test_in_filter(cat):
    c = compile_widget(cat, widget(filters=[{"term": "Ticker", "op": "in", "value": ["AAPL", "MSFT"]}]))
    assert "IN (?, ?)" in c.sql and c.params == ["AAPL", "MSFT"]


def test_schema_rejects_bad_spec():
    with pytest.raises(SpecError):
        validate_spec({"title": "x", "widgets": [{"id": "a", "type": "pie", "measure": "m"}]})
    with pytest.raises(SpecError):
        validate_spec({"title": "x", "widgets": [{"id": "a", "type": "bar", "measure": "m"}, {"id": "a", "type": "bar", "measure": "m"}]})


def test_kpi_cannot_group(cat):
    with pytest.raises(SpecError):
        compile_widget(cat, widget(type="kpi", by=["Sector"]))


def test_sort_must_reference_selected_term(cat):
    with pytest.raises(SpecError):
        compile_widget(cat, widget(by=["Sector"], sort={"by": "Ticker"}))


def test_example_spec_compiles_and_runs(cat, db):
    for c in compile_spec(cat, load_spec(EXAMPLE)):
        rows = db.execute(c.sql, c.params).fetchall()
        assert rows, c.widget_id
        assert len(rows[0]) == len(c.columns)


def test_numbers_match_hand_written_sql(cat, db):
    c = compile_widget(cat, widget(by=["Portfolio"], filters=[{"term": "As-of Date", "op": "=", "value": "@latest"}]))
    got = dict(db.execute(c.sql, c.params).fetchall())
    expected = dict(db.execute(
        """SELECT p.name, SUM(x.quantity * x.price) FROM position x JOIN portfolio p USING (portfolio_id)
           WHERE x.as_of_date = (SELECT MAX(as_of_date) FROM position) GROUP BY p.name""").fetchall())
    assert got == pytest.approx(expected)


def test_total_equals_sum_of_breakdown(cat, db):
    f = [{"term": "As-of Date", "op": "=", "value": "@latest"}]
    kpi = compile_widget(cat, widget(type="kpi", filters=f))
    parts = compile_widget(cat, widget(by=["Sector"], filters=f))
    total = db.execute(kpi.sql, kpi.params).fetchone()[0]
    assert total == pytest.approx(sum(r[1] for r in db.execute(parts.sql, parts.params)))


def test_interpretation_echo(cat):
    w = widget(by=["Sector"], filters=[{"term": "date", "op": "=", "value": "@latest"}])
    assert interpretation(cat, w) == "Market Value by Sector | As-of Date = latest available"


def test_mathjson_schema_and_execution(cat, db):
    spec = {
        "title": "Derived metrics",
        "widgets": [
            {
                "id": "vwap_by_ticker",
                "type": "bar",
                "measure": ["Divide", "Market Value", "Total Quantity"],
                "by": ["Ticker"],
                "filters": [{"term": "As-of Date", "op": "=", "value": "@latest"}],
                "sort": {"by": "value", "dir": "desc"},
            },
            {
                "id": "scaled_ratio",
                "type": "kpi",
                "measure": ["Multiply", ["Divide", "Market Value", "Position Count"], ["Sqrt", 4]],
                "filters": [{"term": "As-of Date", "op": "=", "value": "@latest"}],
            },
        ],
    }
    compiled = compile_spec(cat, spec)
    vwap, scaled = compiled[0], compiled[1]
    assert "NULLIF" in vwap.sql
    assert vwap.columns == ["Ticker", "value"]
    assert "Market Value" in vwap.lineage and "Total Quantity" in vwap.lineage

    got = dict(db.execute(vwap.sql, vwap.params).fetchall())
    expected = dict(
        db.execute(
            """SELECT s.ticker, CAST(SUM(x.quantity * x.price) AS REAL) / NULLIF(SUM(x.quantity), 0)
               FROM position x JOIN security s USING (security_id)
               WHERE x.as_of_date = (SELECT MAX(as_of_date) FROM position)
               GROUP BY s.ticker"""
        ).fetchall()
    )
    assert got == pytest.approx(expected)

    scaled_val = db.execute(scaled.sql, scaled.params).fetchone()[0]
    expected_scaled = db.execute(
        """SELECT (CAST(SUM(quantity * price) AS REAL) / NULLIF(COUNT(*), 0)) * 2.0
           FROM position WHERE as_of_date = (SELECT MAX(as_of_date) FROM position)"""
    ).fetchone()[0]
    assert scaled_val == pytest.approx(expected_scaled)


def test_mathjson_rejects_bad_operator_or_constant_only(cat):
    with pytest.raises(SpecError):
        validate_spec({"title": "x", "widgets": [{"id": "a", "type": "kpi", "measure": ["Sin", "Market Value"]}]})
    with pytest.raises(SpecError):
        compile_widget(cat, widget(type="kpi", measure=["Add", 1, 2]))


def test_mathjson_interpretation(cat):
    w = widget(type="kpi", measure=["Multiply", ["Divide", "MV", "Total Quantity"], 100])
    assert interpretation(cat, w) == "((Market Value / Total Quantity) * 100)"
