"""Generic renderer: reads a dashboard spec and draws it. No per-dashboard code.

Run:  streamlit run app/streamlit_app.py
"""
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from compiler.catalog import Catalog, SpecError, UnknownTerm  # noqa: E402
from compiler.compile import compile_widget, interpretation, load_spec, validate_spec  # noqa: E402
from data.build_sample_db import build  # noqa: E402

DB_PATH = Path(os.environ.get("ONTO_DASH_DB", ROOT / "data" / "sample.sqlite"))
SPEC_DIR = Path(os.environ.get("ONTO_DASH_SPECS", ROOT / "spec" / "examples"))


@st.cache_resource
def get_catalog() -> Catalog:
    return Catalog()


def run_query(sql: str, params: list) -> pd.DataFrame:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)  # read-only connection
    try:
        return pd.read_sql_query(sql, con, params=params)
    finally:
        con.close()


def render(w: dict, df: pd.DataFrame, cols: list[str]) -> None:
    kind, measure = w["type"], cols[-1]
    if kind == "kpi":
        st.metric(w.get("title", measure), f"{df.iloc[0, 0]:,.0f}" if len(df) and df.iloc[0, 0] is not None else "n/a")
    elif kind == "table":
        st.dataframe(df, width="stretch", hide_index=True)
    elif not len(cols) > 1:
        st.dataframe(df, width="stretch", hide_index=True)
    elif kind == "bar":
        st.bar_chart(df.pivot_table(index=cols[0], values=measure, aggfunc="sum") if len(cols) == 2
                     else df.pivot_table(index=cols[0], columns=cols[1], values=measure, aggfunc="sum"))
    elif kind == "line":
        st.line_chart(df.pivot_table(index=cols[0], values=measure, aggfunc="sum") if len(cols) == 2
                      else df.pivot_table(index=cols[0], columns=cols[1], values=measure, aggfunc="sum"))


def main() -> None:
    st.set_page_config(page_title="onto-dash", layout="wide")
    if not DB_PATH.exists():
        build(str(DB_PATH))
    cat = get_catalog()

    specs = sorted(SPEC_DIR.glob("*.json"))
    choice = st.sidebar.selectbox("Dashboard", specs, format_func=lambda p: p.stem.replace("_", " ").title())
    with st.sidebar.expander("Business vocabulary"):
        terms = cat.all_terms()
        st.write("**Measures**")
        st.write(", ".join(terms["measures"]))
        st.write("**Dimensions**")
        st.write(", ".join(terms["dimensions"]))

    spec = load_spec(choice)
    try:
        validate_spec(spec)
    except SpecError as e:
        st.error(str(e))
        return
    st.title(spec["title"])
    if spec.get("description"):
        st.caption(spec["description"])

    cols = st.columns(2)
    for i, w in enumerate(spec["widgets"]):
        with cols[i % 2]:
            st.subheader(w.get("title", w["id"]))
            try:
                c = compile_widget(cat, w)
                st.caption("Showing: " + interpretation(cat, w))
                render(w, run_query(c.sql, c.params), c.columns)
                with st.expander("Lineage and SQL"):
                    st.json(c.lineage)
                    st.code(c.sql, language="sql")
            except (UnknownTerm, SpecError) as e:
                st.error(str(e))


main()
