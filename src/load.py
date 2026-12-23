import os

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
    """Add new days and correct old ones. Stored prices are never deleted here, so if
    Yahoo leaves out a day, the prices we already have for that day stay safe."""
    df = pd.read_csv("data/clean/prices_clean.csv")
    df["date"] = pd.to_datetime(df["date"]).dt.date

    # keep only symbols that exist in the stocks table
    known = {s for s, _, _ in STOCK_INFO}
    df = df[df["symbol"].isin(known)]
    if df.empty:
        raise RuntimeError("no clean prices to load")

    cols = ["symbol", "date", "open", "high", "low", "close", "volume"]
    df = df[cols].astype(object)
    rows = df.where(df.notna(), None).to_dict("records")

    # one transaction: either everything is saved or nothing changes
    with engine.begin() as conn:
        before = conn.execute(text("SELECT COUNT(*) FROM daily_prices")).scalar()
        conn.execute(
            text("""INSERT INTO daily_prices (symbol, date, open, high, low, close, volume)
                    VALUES (:symbol, :date, :open, :high, :low, :close, :volume)
                    ON CONFLICT (symbol, date) DO UPDATE SET
                        open = EXCLUDED.open, high = EXCLUDED.high, low = EXCLUDED.low,
                        close = EXCLUDED.close, volume = EXCLUDED.volume"""),
            rows,
        )
        after = conn.execute(text("SELECT COUNT(*) FROM daily_prices")).scalar()
    print(f"Checked {len(rows)} rows, {after - before} of them new")


if __name__ == "__main__":
    create_tables()
    prune_removed()
    load_stocks()
    load_prices()