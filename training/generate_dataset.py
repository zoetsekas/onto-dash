"""Generate compiler-verified training and WS-07 evaluation datasets.

Every generated spec is validated against `spec/dashboard.schema.json`, compiled
through `compiler/compile.py`, and executed against `data/sample.sqlite`.
"""
from __future__ import annotations

import json
import random
import sqlite3
from pathlib import Path

from compiler.catalog import Catalog
from compiler.compile import compile_spec
from data.build_sample_db import build as build_db
from training.prompt_builder import build_messages, extract_term_infos, retrieve_ontology_slice

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_DB = ROOT / "data" / "sample.sqlite"

PORTFOLIOS = ["AQA_AGGRESSIVE", "AQA_BALANCED", "AQA_DEFENSIVE"]
STRATEGIES = ["Aggressive", "Balanced", "Defensive"]
SECTORS = ["Technology", "Financials", "Energy", "Health Care", "Consumer Staples", "Fixed Income", "Commodities"]
ASSET_CLASSES = ["Equity", "ETF"]
TICKERS = ["AAPL", "MSFT", "JPM", "XOM", "JNJ", "PG", "AGG", "GLD"]
RATINGS = ["AAA", "AA+", "AA", "AA-", "A+"]
DATES = ["2026-09-30", "2026-10-31", "2026-11-30"]

SYN_MAP = {
    "Market Value": ["market value", "MV", "AUM", "assets under management", "notional value"],
    "Book Value": ["book value", "cost basis", "invested capital"],
    "Unrealized PnL": ["unrealized PnL", "mark-to-market PnL", "unrealized gain", "paper profit"],
    "Total Quantity": ["total quantity", "shares held", "units"],
    "Position Count": ["position count", "number of positions", "holdings count"],
    "Average Price": ["average price", "avg price", "mean price"],
    "Portfolio Return": ["portfolio return", "daily return", "total return"],
    "Benchmark Return": ["benchmark return", "index return"],
    "Risk-Free Rate": ["risk-free rate", "T-bill rate", "rf"],
    "Daily Volatility": ["daily volatility", "volatility", "sigma"],
    "Tracking Error": ["tracking error", "active risk"],
    "Portfolio Beta": ["portfolio beta", "beta", "market sensitivity"],
    "Portfolio": ["portfolio", "fund", "book"],
    "Strategy": ["strategy", "investment strategy", "risk profile"],
    "Manager": ["manager", "portfolio manager", "PM"],
    "Benchmark": ["benchmark", "benchmark index"],
    "Sector": ["sector", "GICS sector", "industry sector"],
    "Asset Class": ["asset class", "asset type"],
    "Ticker": ["ticker", "symbol"],
    "ISIN": ["ISIN", "ISIN code"],
    "Currency": ["currency", "ccy"],
    "Credit Rating": ["credit rating", "rating"],
    "As-of Date": ["as-of date", "valuation date", "date"],
}


def _pick_syn(rng: random.Random, canonical: str, use_canonical_prob: float = 0.35) -> str:
    if rng.random() < use_canonical_prob or canonical not in SYN_MAP:
        return canonical
    return rng.choice(SYN_MAP[canonical])


def _make_filter(rng: random.Random) -> tuple[str, dict]:
    choice = rng.choice(["latest", "portfolio", "strategy", "sector", "asset_class", "tickers_in", "rating"])
    date_phr = _pick_syn(rng, "As-of Date")
    if choice == "latest":
        return f"as of the latest {date_phr}", {"term": "As-of Date", "op": "=", "value": "@latest"}
    if choice == "portfolio":
        p = rng.choice(PORTFOLIOS)
        return f"for {_pick_syn(rng, 'Portfolio')} {p}", {"term": "Portfolio", "op": "=", "value": p}
    if choice == "strategy":
        s = rng.choice(STRATEGIES)
        return f"in the {s} {_pick_syn(rng, 'Strategy')}", {"term": "Strategy", "op": "=", "value": s}
    if choice == "sector":
        sec = rng.choice(SECTORS)
        return f"within the {sec} {_pick_syn(rng, 'Sector')}", {"term": "Sector", "op": "=", "value": sec}
    if choice == "asset_class":
        ac = rng.choice(ASSET_CLASSES)
        return f"for {ac} {_pick_syn(rng, 'Asset Class')}", {"term": "Asset Class", "op": "=", "value": ac}
    if choice == "tickers_in":
        picks = rng.sample(TICKERS, rng.randint(2, 3))
        return f"for {_pick_syn(rng, 'Ticker')} in {', '.join(picks)}", {"term": "Ticker", "op": "in", "value": picks}
    r = rng.choice(RATINGS)
    return f"with {_pick_syn(rng, 'Credit Rating')} {r}", {"term": "Credit Rating", "op": "=", "value": r}


def _make_formula(rng: random.Random) -> tuple[str, str | list, set[str]]:
    kind = rng.choice(["simple", "vwap", "pnl_pct", "active_ret", "info_ratio", "sharpe", "cagr", "ratio_scaled"])
    if kind == "simple":
        m = rng.choice(
            ["Market Value", "Book Value", "Unrealized PnL", "Total Quantity", "Position Count", "Average Price", "Portfolio Return", "Portfolio Beta"]
        )
        return _pick_syn(rng, m), m, {m}
    if kind == "vwap":
        mv, qty = _pick_syn(rng, "Market Value"), _pick_syn(rng, "Total Quantity")
        phr = rng.choice([
            f"volume-weighted average price ({mv} divided by {qty})",
            f"{mv} divided by {qty}",
        ])
        return phr, ["Divide", "Market Value", "Total Quantity"], {"Market Value", "Total Quantity"}
    if kind == "pnl_pct":
        pnl, bv = _pick_syn(rng, "Unrealized PnL"), _pick_syn(rng, "Book Value")
        phr = rng.choice([
            f"return on cost ({pnl} divided by {bv} times 100)",
            f"percentage {pnl} over {bv} multiplied by 100",
        ])
        return phr, ["Multiply", ["Divide", "Unrealized PnL", "Book Value"], 100], {"Unrealized PnL", "Book Value"}
    if kind == "active_ret":
        pr, br = _pick_syn(rng, "Portfolio Return"), _pick_syn(rng, "Benchmark Return")
        return f"active return ({pr} minus {br})", ["Subtract", "Portfolio Return", "Benchmark Return"], {"Portfolio Return", "Benchmark Return"}
    if kind == "info_ratio":
        pr, br, te = _pick_syn(rng, "Portfolio Return"), _pick_syn(rng, "Benchmark Return"), _pick_syn(rng, "Tracking Error")
        return (
            f"information ratio (({pr} minus {br}) divided by {te})",
            ["Divide", ["Subtract", "Portfolio Return", "Benchmark Return"], "Tracking Error"],
            {"Portfolio Return", "Benchmark Return", "Tracking Error"},
        )
    if kind == "sharpe":
        pr, rf, vol = _pick_syn(rng, "Portfolio Return"), _pick_syn(rng, "Risk-Free Rate"), _pick_syn(rng, "Daily Volatility")
        return (
            f"annualized Sharpe ratio (({pr} minus {rf}) divided by {vol}, multiplied by sqrt of 252)",
            ["Multiply", ["Divide", ["Subtract", "Portfolio Return", "Risk-Free Rate"], "Daily Volatility"], ["Sqrt", 252]],
            {"Portfolio Return", "Risk-Free Rate", "Daily Volatility"},
        )
    if kind == "cagr":
        pr, cnt = _pick_syn(rng, "Portfolio Return"), _pick_syn(rng, "Position Count")
        return (
            f"annualized compound return ((1 + {pr}) raised to (252 / {cnt}) minus 1)",
            ["Subtract", ["Power", ["Add", 1, "Portfolio Return"], ["Divide", 252, "Position Count"]], 1],
            {"Portfolio Return", "Position Count"},
        )
    mv, cnt, beta = _pick_syn(rng, "Market Value"), _pick_syn(rng, "Position Count"), _pick_syn(rng, "Portfolio Beta")
    return (
        f"{mv} divided by {cnt} multiplied by {beta}",
        ["Multiply", ["Divide", "Market Value", "Position Count"], "Portfolio Beta"],
        {"Market Value", "Position Count", "Portfolio Beta"},
    )


def _generate_one(rng: random.Random, idx: int) -> tuple[str, dict, set[str]]:
    n_widgets = rng.choices([1, 2, 3], weights=[0.45, 0.35, 0.20])[0]
    widgets = []
    req_parts = []
    req_terms: set[str] = set()
    used_ids: set[str] = set()

    for wi in range(n_widgets):
        wtype = rng.choice(["kpi", "bar", "line", "table"])
        m_phr, measure, m_terms = _make_formula(rng)
        req_terms |= m_terms
        is_formula = isinstance(measure, list)

        wid = f"w_{idx}_{wi}_{wtype}"
        while wid in used_ids:
            wid += "_x"
        used_ids.add(wid)

        w: dict = {"id": wid, "type": wtype, "title": m_phr.capitalize()[:60], "measure": measure}
        by_dims: list[str] = []
        if wtype == "line":
            extra = rng.choice([[], ["Strategy"], ["Portfolio"], ["Asset Class"]])
            by_dims = ["As-of Date"] + extra
        elif wtype in {"bar", "table"}:
            pool = ["Portfolio", "Strategy", "Manager", "Benchmark", "Sector", "Asset Class", "Ticker", "Currency", "Credit Rating"]
            k = 1 if wtype == "bar" else rng.randint(1, 3)
            by_dims = rng.sample(pool, k)
        if by_dims:
            w["by"] = by_dims
            req_terms.update(by_dims)

        filters = []
        f_texts = []
        if wtype != "line" and rng.random() < 0.65:
            ft, fobj = _make_filter(rng)
            filters.append(fobj)
            f_texts.append(ft)
            req_terms.add(fobj["term"])
        if rng.random() < 0.35:
            ft2, fobj2 = _make_filter(rng)
            if fobj2["term"] != (filters[0]["term"] if filters else None):
                filters.append(fobj2)
                f_texts.append(ft2)
                req_terms.add(fobj2["term"])
        if filters:
            w["filters"] = filters

        limit_txt = ""
        if wtype in {"bar", "table"} and rng.random() < 0.35:
            lim = rng.choice([3, 5, 10])
            w["limit"] = lim
            limit_txt = f" (top {lim})"

        if wtype == "line":
            w["sort"] = {"by": "As-of Date", "dir": "asc"}
        elif by_dims and rng.random() < 0.4:
            sort_key = "value" if is_formula else measure
            direction = rng.choice(["desc", "asc"])
            w["sort"] = {"by": sort_key, "dir": direction}

        widgets.append(w)

        type_word = {"kpi": "a KPI", "bar": "a bar chart", "line": "a line chart over time", "table": "a table"}[wtype]
        by_txt = f" by {', '.join(_pick_syn(rng, d) for d in by_dims)}" if by_dims else ""
        flt_txt = f" {' and '.join(f_texts)}" if f_texts else ""
        req_parts.append(f"{type_word} of {m_phr}{by_txt}{flt_txt}{limit_txt}")

    opener = rng.choice(["Show me ", "Create a dashboard with ", "Build ", "Display "])
    request = opener + ("; and ".join(req_parts) if len(req_parts) > 1 else req_parts[0]) + "."
    spec = {"title": f"Finance dashboard {idx}", "widgets": widgets}
    return request, spec, req_terms


def build_datasets(train_n: int = 2400, eval_n: int = 120) -> tuple[Path, Path]:
    if not SAMPLE_DB.exists():
        build_db(str(SAMPLE_DB))
    cat = Catalog()
    con = sqlite3.connect(SAMPLE_DB)

    def make_split(n: int, seed: int, out_path: Path) -> None:
        rng = random.Random(seed)
        rows = []
        attempts = 0
        while len(rows) < n and attempts < n * 5:
            attempts += 1
            req, spec, req_terms = _generate_one(rng, len(rows) + 1)
            try:
                compiled = compile_spec(cat, spec)
                for c in compiled:
                    con.execute(c.sql, c.params).fetchall()
            except Exception:
                continue
            slice_terms = retrieve_ontology_slice(cat, req, required_labels=req_terms, max_measures=8, max_dimensions=8)
            spec_str = json.dumps(spec, separators=(",", ":"))
            msgs = build_messages(req, slice_terms, target_json=spec_str)
            rows.append({"messages": msgs, "request": req, "spec_json": spec_str})

        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        print(f"Wrote {len(rows)} compiler-verified examples to {out_path}")

    train_path = ROOT / "data" / "train.jsonl"
    eval_path = ROOT / "data" / "eval_ws07.jsonl"
    make_split(train_n, seed=101, out_path=train_path)
    make_split(eval_n, seed=999, out_path=eval_path)
    con.close()
    return train_path, eval_path


if __name__ == "__main__":
    build_datasets()
