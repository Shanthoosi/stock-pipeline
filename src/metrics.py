import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL"))


def risk_label(vol):
    if pd.isna(vol):
        return None
    if vol < 18:
        return "Low"
    if vol < 28:
        return "Medium"
    return "High"


def compute(df):
    df = df.sort_values("date").copy()
    df["daily_return"] = df["close"].pct_change() * 100          # % change from yesterday
    df["ma7"] = df["close"].rolling(7).mean()                    # 7-day average price
    df["ma30"] = df["close"].rolling(30).mean()                  # 30-day average price
    df["volatility"] = df["daily_return"].rolling(30).std() * (252 ** 0.5)  # yearly risk in %
    df["risk_label"] = df["volatility"].apply(risk_label)
    return df


def main():
    # make sure the metrics table exists
    with open("sql/schema.sql") as f:
        schema = f.read()
    with engine.begin() as conn:
        conn.execute(text(schema))

    prices = pd.read_sql(
        text("SELECT symbol, date, close::float AS close FROM daily_prices ORDER BY symbol, date"),
        engine,
    )

    parts = [compute(group) for _, group in prices.groupby("symbol")]
    out = pd.concat(parts, ignore_index=True)

    out["daily_return"] = out["daily_return"].round(3)
    out["ma7"] = out["ma7"].round(2)
    out["ma30"] = out["ma30"].round(2)
    out["volatility"] = out["volatility"].round(2)

    # recalculate everything each run, so replace the old metrics
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM metrics"))
        out.to_sql("metrics", conn, if_exists="append", index=False)

    print(f"Calculated metrics for {out['symbol'].nunique()} symbols, {len(out)} rows")


if __name__ == "__main__":
    main()