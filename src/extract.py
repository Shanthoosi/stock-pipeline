import pandas as pd
import yfinance as yf

from stocks_list import STOCK_INFO

SYMBOLS = [symbol for symbol, _, _ in STOCK_INFO]


def fetch(symbol, period="1y"):
    df = yf.download(symbol, period=period, auto_adjust=True, progress=False)
    if df is None or df.empty:
        return None
    df.columns = df.columns.get_level_values(0)  # flatten column names
    df = df.reset_index()
    df["symbol"] = symbol
    return df


def main():
    frames = []
    failed = []
    for symbol in SYMBOLS:
        df = fetch(symbol)
        if df is None:
            print(f"FAILED  {symbol}: no data returned")
            failed.append(symbol)
        else:
            print(f"OK      {symbol}: {len(df)} rows")
            frames.append(df)

    all_data = pd.concat(frames, ignore_index=True)
    all_data.to_csv("data/raw/prices_raw.csv", index=False)
    print(f"\nSaved {len(all_data)} rows for {len(frames)} symbols to data/raw/prices_raw.csv")
    if failed:
        print("These failed and were skipped:", ", ".join(failed))


if __name__ == "__main__":
    main()