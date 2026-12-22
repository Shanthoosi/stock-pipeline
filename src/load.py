import os
from datetime import date, timedelta

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import bindparam, create_engine, text

from stocks_list import STOCK_INFO

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL"))


def create_tables():
    with open("sql/schema.sql") as f:
        sql = f.read()
    with engine.begin() as conn:
        conn.execute(text(sql))
    print("Tables ready")


def load_stocks():
    with engine.begin() as conn:
        for symbol, name, sector in STOCK_INFO:
            conn.execute(
                text("""INSERT INTO stocks (symbol, company_name, sector)
                        VALUES (:s, :n, :c)
                        ON CONFLICT (symbol) DO NOTHING"""),
                {"s": symbol, "n": name, "c": sector},
            )
    print(f"Stocks list loaded ({len(STOCK_INFO)} symbols)")


def prune_removed():
    """Delete stocks that are no longer in stocks_list.py (children tables first)."""
    keep = [s for s, _, _ in STOCK_INFO]
    removed = 0
    with engine.begin() as conn:
        for table in ("insights", "metrics", "daily_prices", "stocks"):
            stmt = text(f"DELETE FROM {table} WHERE symbol NOT IN :keep").bindparams(
                bindparam("keep", expanding=True)
            )
            result = conn.execute(stmt, {"keep": keep})
            if table == "stocks":
                removed = result.rowcount
    if removed:
        print(f"Removed {removed} stocks that are no longer in the list")


def load_prices():
    df = pd.read_csv("data/clean/prices_clean.csv")
    df["date"] = pd.to_datetime(df["date"]).dt.date

    # keep only symbols that exist in the stocks table
    known = {s for s, _, _ in STOCK_INFO}
    df = df[df["symbol"].isin(known)]

    # self-healing: forget the last 7 days first, so a missed day or a half-finished
    # day (stored while the market was still open) is loaded again with the final prices
    with engine.begin() as conn:
        newest = conn.execute(text("SELECT MAX(date) FROM daily_prices")).scalar()
        if newest is not None:
            cutoff = pd.to_datetime(newest).date() - timedelta(days=7)
            conn.execute(text("DELETE FROM daily_prices WHERE date >= :c"), {"c": cutoff})

    # incremental loading: only keep days newer than what is already stored
    with engine.connect() as conn:
        last = pd.read_sql(
            text("SELECT symbol, MAX(date) AS last_date FROM daily_prices GROUP BY symbol"),
            conn,
        )
    last["last_date"] = pd.to_datetime(last["last_date"]).dt.date
    last_map = dict(zip(last["symbol"], last["last_date"]))
    keep = df.apply(lambda r: r["date"] > last_map.get(r["symbol"], date.min), axis=1)
    new_rows = df[keep]

    if new_rows.empty:
        print("No new rows to load")
        return
    new_rows.to_sql("daily_prices", engine, if_exists="append", index=False)
    print(f"Loaded {len(new_rows)} new rows")


if __name__ == "__main__":
    create_tables()
    prune_removed()
    load_stocks()
    load_prices()