import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL"))

INDEX = "^NSEI"   # NIFTY 50
MONTH = 21        # about one month of trading days


def month_return(group):
    group = group.sort_values("date")
    if len(group) <= MONTH:
        return None
    return (group["close"].iloc[-1] / group["close"].iloc[-1 - MONTH] - 1) * 100


def make_sentence(name, date, day_ret, close, ma30, diff, label):
    day = pd.to_datetime(date).strftime("%d %b")
    direction = "rose" if day_ret >= 0 else "fell"
    s = f"{name} {direction} {abs(day_ret):.1f}% on {day}"
    if pd.notna(ma30):
        s += f" and is {'above' if close >= ma30 else 'below'} its 30-day average"
    s += "."
    s += f" Over the last month it {'beat' if diff >= 0 else 'trailed'} the NIFTY 50 by {abs(diff):.1f} points."
    if label:
        s += f" Risk level: {label}."
    return s


def main():
    # make sure the insights table exists
    with open("sql/schema.sql") as f:
        schema = f.read()
    with engine.begin() as conn:
        conn.execute(text(schema))

    m = pd.read_sql(
        text("""SELECT symbol, date, close::float AS close, daily_return::float AS daily_return,
                       ma30::float AS ma30, risk_label
                FROM metrics ORDER BY symbol, date"""),
        engine,
    )
    names = pd.read_sql(text("SELECT symbol, company_name FROM stocks"), engine)
    name_map = dict(zip(names["symbol"], names["company_name"]))

    returns = {sym: month_return(g) for sym, g in m.groupby("symbol")}
    nifty_ret = returns.get(INDEX)
    if nifty_ret is None:
        print("NIFTY data not found. Run the earlier scripts first.")
        return

    rows = []
    for sym, g in m.groupby("symbol"):
        if sym == INDEX or returns[sym] is None:
            continue
        last = g.sort_values("date").iloc[-1]
        diff = returns[sym] - nifty_ret
        rows.append({
            "symbol": sym,
            "date": last["date"],
            "month_return": round(returns[sym], 2),
            "vs_nifty": round(diff, 2),
            "result": "Outperformed" if diff >= 0 else "Underperformed",
            "insight": make_sentence(
                name_map.get(sym, sym), last["date"], last["daily_return"],
                last["close"], last["ma30"], diff, last["risk_label"],
            ),
        })

    out = pd.DataFrame(rows)
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM insights"))
        out.to_sql("insights", conn, if_exists="append", index=False)

    print(f"NIFTY 50 1-month return: {nifty_ret:.2f}%")
    print(f"Saved insights for {len(out)} stocks\n")
    for s in out["insight"]:
        print("-", s)


if __name__ == "__main__":
    main()