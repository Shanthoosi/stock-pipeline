import yfinance as yf
import pandas as pd

STOCKS = [
    "TCS.NS", "INFY.NS", "HDFCBANK.NS", "SBIN.NS", "RELIANCE.NS",
    "MARUTI.NS", "AXISBANK.NS", "ITC.NS", "HINDUNILVR.NS",
    "LT.NS", "BHARTIARTL.NS", "SUNPHARMA.NS",
]
INDEX = "^NSEI"  # NIFTY 50


def fetch(symbol, period="1y"):
    df = yf.download(symbol, period=period, auto_adjust=True, progress=False)
    if df.empty:
        return None
    df.columns = df.columns.get_level_values(0)  # flatten column names
    df = df.reset_index()
    df["symbol"] = symbol
    return df


def main():
    frames = []
    for symbol in STOCKS + [INDEX]:
        df = fetch(symbol)
        if df is None:
            print(f"FAILED  {symbol}: no data returned")
        else:
            print(f"OK      {symbol}: {len(df)} rows")
            frames.append(df)

    all_data = pd.concat(frames, ignore_index=True)
    all_data.to_csv("data/raw/prices_raw.csv", index=False)
    print("\nSaved", len(all_data), "rows to data/raw/prices_raw.csv")


if __name__ == "__main__":
    main()