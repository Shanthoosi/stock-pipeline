import yfinance as yf

stocks = ["TCS.NS", "RELIANCE.NS", "^NSEI"]

for symbol in stocks:
    df = yf.download(symbol, period="1mo", progress=False)
    print("\n", symbol)
    print(df.tail(3))
    print("Rows:", len(df))