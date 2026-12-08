"""Build a small deterministic SQLite database for demos and tests."""
import random
import sqlite3
import sys
from pathlib import Path

SCHEMA = """
DROP TABLE IF EXISTS position; DROP TABLE IF EXISTS security; DROP TABLE IF EXISTS portfolio;
CREATE TABLE portfolio (portfolio_id INTEGER PRIMARY KEY, name TEXT NOT NULL, strategy TEXT NOT NULL);
CREATE TABLE security  (security_id INTEGER PRIMARY KEY, ticker TEXT NOT NULL, sector TEXT NOT NULL,
                        asset_class TEXT NOT NULL, currency TEXT NOT NULL);
CREATE TABLE position  (position_id INTEGER PRIMARY KEY, portfolio_id INTEGER NOT NULL REFERENCES portfolio,
                        security_id INTEGER NOT NULL REFERENCES security, as_of_date TEXT NOT NULL,
                        quantity REAL NOT NULL, price REAL NOT NULL);
"""

PORTFOLIOS = [(1, "AQA_AGGRESSIVE", "Aggressive"), (2, "AQA_BALANCED", "Balanced"), (3, "AQA_DEFENSIVE", "Defensive")]
SECURITIES = [
    (1, "AAPL", "Technology", "Equity", "USD"), (2, "MSFT", "Technology", "Equity", "USD"),
    (3, "JPM", "Financials", "Equity", "USD"), (4, "XOM", "Energy", "Equity", "USD"),
    (5, "JNJ", "Health Care", "Equity", "USD"), (6, "PG", "Consumer Staples", "Equity", "USD"),
    (7, "AGG", "Fixed Income", "ETF", "USD"), (8, "GLD", "Commodities", "ETF", "USD"),
]
DATES = ["2026-10-31", "2026-11-30"]
BASE_PRICE = {1: 190.0, 2: 410.0, 3: 200.0, 4: 110.0, 5: 155.0, 6: 165.0, 7: 98.0, 8: 215.0}


def build(path: str) -> None:
    rng = random.Random(42)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO portfolio VALUES (?,?,?)", PORTFOLIOS)
    con.executemany("INSERT INTO security VALUES (?,?,?,?,?)", SECURITIES)
    pid = 1
    for port_id, _, _ in PORTFOLIOS:
        held = rng.sample([s[0] for s in SECURITIES], 6)
        for sec_id in held:
            qty = rng.randint(50, 500)
            for i, d in enumerate(DATES):
                price = round(BASE_PRICE[sec_id] * (1 + 0.03 * i + rng.uniform(-0.02, 0.02)), 2)
                con.execute("INSERT INTO position VALUES (?,?,?,?,?,?)", (pid, port_id, sec_id, d, qty, price))
                pid += 1
    con.commit()
    con.close()


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).with_name("sample.sqlite"))
    build(out)
    print(f"wrote {out}")
