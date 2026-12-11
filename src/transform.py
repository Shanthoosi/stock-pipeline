import pandas as pd


def clean(df):
    report = {"rows_before": len(df)}

    # 1. consistent column names
    df = df.copy()
    df.columns = [c.lower() for c in df.columns]

    # 2. proper date format
    df["date"] = pd.to_datetime(df["date"], format="mixed", dayfirst=True).dt.date

    # 3. remove duplicate rows
    before = len(df)
    df = df.drop_duplicates(subset=["symbol", "date"])
    report["duplicates_removed"] = before - len(df)

    # 4. remove rows with missing close price
    before = len(df)
    df = df.dropna(subset=["close"])
    report["missing_removed"] = before - len(df)

    # 5. remove invalid prices (zero or negative)
    before = len(df)
    df = df[(df["close"] > 0) & (df["open"] > 0)]
    report["invalid_removed"] = before - len(df)

    # 6. tidy up
    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
    for col in ["open", "high", "low", "close"]:
        df[col] = df[col].round(2)
    df["volume"] = df["volume"].fillna(0).astype(int)

    report["rows_after"] = len(df)
    return df, report


def main():
    raw = pd.read_csv("data/raw/prices_raw.csv")
    clean_df, report = clean(raw)

    clean_df.to_csv("data/clean/prices_clean.csv", index=False)

    print("Cleaning report")
    for key, value in report.items():
        print(f"  {key}: {value}")
    print("\nSaved data/clean/prices_clean.csv")
    print(clean_df.head())


if __name__ == "__main__":
    main()