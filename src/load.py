import os
from datetime import date

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL"))

STOCK_INFO = [
    ("TCS.NS", "Tata Consultancy Services", "IT"),
    ("INFY.NS", "Infosys", "IT"),
    ("HDFCBANK.NS", "HDFC Bank", "Banking"),
    ("SBIN.NS", "State Bank of India", "Banking"),
    ("RELIANCE.NS", "Reliance Industries", "Energy"),
    ("MARUTI.NS", "Maruti Suzuki", "Auto"),
    ("AXISBANK.NS", "Axis Bank", "Auto"),
    ("ITC.NS", "ITC", "FMCG"),
    ("HINDUNILVR.NS", "Hindustan Unilever", "FMCG"),
    ("LT.NS", "Larsen & Toubro", "Infra"),
    ("BHARTIARTL.NS", "Bharti Airtel", "Telecom"),
    ("SUNPHARMA.NS", "Sun Pharma", "Pharma"),
    ("^NSEI", "NIFTY 50", "Index"),
]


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
    print("Stocks list loaded")


def load_prices():
    df = pd.read_csv("data/clean/prices_clean.csv")
    df["date"] = pd.to_datetime(df["date"]).dt.date

    # incremental loading: only keep days newer than what is already stored
    with engine.connect() as conn:
        last = pd.read_sql(
            text("SELECT symbol, MAX(date) AS last_date FROM daily_prices GROUP BY symbol"),
            conn,
        )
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
    load_stocks()
    load_prices()