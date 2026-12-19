"""All data access: our PostgreSQL database and live Yahoo Finance."""
import os

import pandas as pd
import streamlit as st
import yfinance as yf
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
INDEX = "^NSEI"  # NIFTY 50


@st.cache_resource
def _engine():
        return create_engine(os.getenv("DATABASE_URL"), pool_pre_ping=True, pool_recycle=240,
                         connect_args={"connect_timeout": 30})


@st.cache_data(ttl=300)
def q(sql, **params):
    """Run a SQL query on our database and return a table."""
    return pd.read_sql(text(sql), _engine(), params=params)


def stocks():
    """The companies stored in our database."""
    return q("""SELECT symbol, company_name, sector FROM stocks
                WHERE symbol <> :i AND symbol IN (SELECT DISTINCT symbol FROM daily_prices)
                ORDER BY company_name""", i=INDEX)


def latest():
    """The newest day's price, change and risk label for every stock."""
    return q("""SELECT m.symbol, s.company_name, s.sector, m.close::float AS close,
                       m.daily_return::float AS daily_return, m.risk_label
                FROM metrics m JOIN stocks s ON s.symbol = m.symbol
                WHERE m.date = (SELECT MAX(date) FROM metrics x WHERE x.symbol = m.symbol)""")


def prices(sym):
    """Daily open, high, low, close and volume of one stored stock."""
    df = q("""SELECT date, open::float AS open, high::float AS high, low::float AS low,
                     close::float AS close, volume
              FROM daily_prices WHERE symbol = :s ORDER BY date""", s=sym)
    df["date"] = pd.to_datetime(df["date"])
    return df


def insight(sym):
    """The plain-English sentence our pipeline wrote for this stock."""
    r = q("SELECT insight FROM insights WHERE symbol = :s", s=sym)
    return r.insight.iloc[0] if not r.empty else None


def runs():
    """Recent pipeline runs (shown on the How it works page)."""
    return q("""SELECT run_id, run_time, status, steps_ok, rows_in_db, latest_date, message
                FROM pipeline_runs ORDER BY run_id DESC LIMIT 10""")


WINDOW = {"1d": "2y", "1m": "5d", "5m": "1mo", "15m": "1mo", "30m": "1mo", "60m": "3mo"}


@st.cache_data(ttl=300)
def live(symbol, interval="1d"):
    """Prices of ANY symbol, fetched live from Yahoo Finance (not stored)."""
    try:
        df = yf.download(symbol, period=WINDOW[interval], interval=interval,
                         auto_adjust=False, progress=False)
    except Exception:
        return None
    if df is None or df.empty:
        return None
    df.columns = df.columns.get_level_values(0)
    df = df.reset_index().rename(columns=str.lower)
    df = df.rename(columns={df.columns[0]: "date"})[["date", "open", "high", "low", "close", "volume"]]
    df["date"] = pd.to_datetime(df["date"])
    if df["date"].dt.tz is not None:  # minute data: show Indian time
        df["date"] = df["date"].dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    return df.dropna()


@st.cache_data(ttl=3600)
def search(term):
    """Find Indian (NSE/BSE) companies by name. Returns [(symbol, name), ...]."""
    try:
        quotes = yf.Search(term, max_results=20).quotes
    except Exception:
        return []
    found = [(r["symbol"], r.get("shortname") or r["symbol"]) for r in quotes
             if r.get("symbol", "").endswith((".NS", ".BO"))]
    return sorted(found, key=lambda x: not x[0].endswith(".NS"))  # NSE first


def indian_symbol(text_):
    """AXISBANK -> AXISBANK.NS (indices like ^NSEI and .NS/.BO symbols stay as they are)."""
    s = text_.strip().upper()
    return s if s.startswith("^") or s.endswith((".NS", ".BO")) else s + ".NS"