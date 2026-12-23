from datetime import timedelta

import pandas as pd
import yfinance as yf

from stocks_list import STOCK_INFO

SYMBOLS = [symbol for symbol, _, _ in STOCK_INFO]
PRICES = ["Open", "High", "Low", "Close", "Volume"]


def fetch(symbol, period="1y"):
    df = yf.download(symbol, period=period, auto_adjust=True, progress=False)
    if df is None or df.empty:
        return None
    df.columns = df.columns.get_level_values(0)  # flatten column names
    df = df.reset_index()
    df["symbol"] = symbol
    return df


def missing_days(df):
    """Weekdays of the last 7 days (before today) that have no closing price."""
    today = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None).normalize()
    have = set(pd.to_datetime(df.dropna(subset=["Close"])["Date"]).dt.normalize())
    week = pd.bdate_range(today - timedelta(days=7), today - timedelta(days=1))
    return [day for day in week if day not in have]


def fill_missing(symbol, df):
    """Yahoo sometimes leaves out a recent day. Build that day from its hourly prices."""
    days = missing_days(df)
    if not days:
        return df
    try:
        hourly = yf.download(symbol, period="1mo", interval="60m", auto_adjust=True, progress=False)
        if hourly is None or hourly.empty:
            return df
        hourly.columns = hourly.columns.get_level_values(0)
        hourly = hourly.dropna(subset=["Close"])
        hourly["Date"] = hourly.index.tz_convert("Asia/Kolkata").tz_localize(None).normalize()
        daily = hourly.groupby("Date")[PRICES].agg(
            {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}
        ).reset_index()
    except Exception as error:  # a failed repair must not stop the pipeline
        print(f"        {symbol}: could not get hourly prices ({error})")
        return df

    found = daily[daily["Date"].isin(days)].copy()
    if found.empty:  # no hourly prices either, for example a market holiday
        return df
    found["symbol"] = symbol
    print(f"        {symbol}: filled {', '.join(str(d.date()) for d in found['Date'])}")
    df = df[~df["Date"].isin(found["Date"])]
    return pd.concat([df, found], ignore_index=True).sort_values("Date")


def main():
    frames = []
    failed = []
    for symbol in SYMBOLS:
        df = fetch(symbol)
        if df is None:
            print(f"FAILED  {symbol}: no data returned")
            failed.append(symbol)
        else:
            df = fill_missing(symbol, df)
            print(f"OK      {symbol}: {len(df)} rows")
            frames.append(df)

    if not frames:
        raise RuntimeError("Yahoo returned no data for any symbol")
    all_data = pd.concat(frames, ignore_index=True)
    all_data.to_csv("data/raw/prices_raw.csv", index=False)
    print(f"\nSaved {len(all_data)} rows for {len(frames)} symbols to data/raw/prices_raw.csv")
    if failed:
        print("These failed and were skipped:", ", ".join(failed))


if __name__ == "__main__":
    main()