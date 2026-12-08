"""Build a deterministic SQLite database for demos, compiler tests, and LoRA evaluation."""
import random
import sqlite3
import sys
from pathlib import Path

SCHEMA = """
DROP TABLE IF EXISTS position; DROP TABLE IF EXISTS security; DROP TABLE IF EXISTS portfolio;
CREATE TABLE portfolio (
    portfolio_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    strategy TEXT NOT NULL,
    manager TEXT NOT NULL,
    benchmark TEXT NOT NULL
);
CREATE TABLE security (
    security_id INTEGER PRIMARY KEY,
    ticker TEXT NOT NULL,
    isin TEXT NOT NULL,
    sector TEXT NOT NULL,
    asset_class TEXT NOT NULL,
    currency TEXT NOT NULL,
    credit_rating TEXT NOT NULL
);
CREATE TABLE position (
    position_id INTEGER PRIMARY KEY,
    portfolio_id INTEGER NOT NULL REFERENCES portfolio,
    security_id INTEGER NOT NULL REFERENCES security,
    as_of_date TEXT NOT NULL,
    quantity REAL NOT NULL,
    price REAL NOT NULL,
    book_cost REAL NOT NULL,
    daily_return REAL NOT NULL,
    benchmark_return REAL NOT NULL,
    risk_free_rate REAL NOT NULL,
    daily_volatility REAL NOT NULL,
    tracking_error REAL NOT NULL,
    beta REAL NOT NULL
);
"""

PORTFOLIOS = [
    (1, "AQA_AGGRESSIVE", "Aggressive", "Elena Vance", "NASDAQ-100"),
    (2, "AQA_BALANCED", "Balanced", "Marcus Chen", "S&P 500"),
    (3, "AQA_DEFENSIVE", "Defensive", "Priya Nair", "Bloomberg US Agg"),
]
SECURITIES = [
    (1, "AAPL", "US0378331005", "Technology", "Equity", "USD", "AA+"),
    (2, "MSFT", "US5949181045", "Technology", "Equity", "USD", "AAA"),
    (3, "JPM", "US46625H1005", "Financials", "Equity", "USD", "A+"),
    (4, "XOM", "US30231G1022", "Energy", "Equity", "USD", "AA-"),
    (5, "JNJ", "US4781601046", "Health Care", "Equity", "USD", "AAA"),
    (6, "PG", "US7427181091", "Consumer Staples", "Equity", "USD", "AA-"),
    (7, "AGG", "US4642872265", "Fixed Income", "ETF", "USD", "AA"),
    (8, "GLD", "US78463V1070", "Commodities", "ETF", "USD", "NR"),
]
DATES = ["2026-09-30", "2026-10-31", "2026-11-30"]
BASE_PRICE = {1: 190.0, 2: 410.0, 3: 200.0, 4: 110.0, 5: 155.0, 6: 165.0, 7: 98.0, 8: 215.0}
BASE_BETA = {1: 1.22, 2: 1.15, 3: 1.08, 4: 0.92, 5: 0.65, 6: 0.58, 7: 0.12, 8: 0.18}


def build(path: str) -> None:
    rng = random.Random(42)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO portfolio VALUES (?,?,?,?,?)", PORTFOLIOS)
    con.executemany("INSERT INTO security VALUES (?,?,?,?,?,?,?)", SECURITIES)
    pid = 1
    for port_id, _, _, _, _ in PORTFOLIOS:
        held = rng.sample([s[0] for s in SECURITIES], 6)
        for sec_id in held:
            qty = rng.randint(50, 500)
            book_cost = round(BASE_PRICE[sec_id] * rng.uniform(0.82, 0.98), 2)
            for i, d in enumerate(DATES):
                price = round(BASE_PRICE[sec_id] * (1 + 0.03 * i + rng.uniform(-0.02, 0.02)), 2)
                daily_ret = round(rng.uniform(-0.008, 0.015), 6)
                bench_ret = round(rng.uniform(-0.005, 0.010), 6)
                rf = 0.00018
                vol = round(rng.uniform(0.008, 0.025), 6)
                te = round(rng.uniform(0.003, 0.014), 6)
                beta = round(BASE_BETA[sec_id] + rng.uniform(-0.05, 0.05), 3)
                con.execute(
                    "INSERT INTO position VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (pid, port_id, sec_id, d, qty, price, book_cost, daily_ret, bench_ret, rf, vol, te, beta),
                )
                pid += 1
    con.commit()
    con.close()


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).with_name("sample.sqlite"))
    build(out)
    print(f"wrote {out}")
