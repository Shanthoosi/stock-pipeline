"""NiftyLens Pro, the website. market_data.py gets the data, ui.py has the look, this file has the pages."""
import plotly.graph_objects as go
import streamlit as st

import market_data as data
from ui import P, add_ma, analyze, apply_style, card, heat, line, md, metric, pc, search_box, show

INDEX = data.INDEX
TIMEFRAMES = {"Daily": "1d", "1 min": "1m", "5 min": "5m", "15 min": "15m", "30 min": "30m", "1 hour": "60m"}
EXTRAS = {"SENSEX": "^BSESN", "Bank Nifty": "^NSEBANK", "Nifty IT": "^CNXIT", "Nifty Auto": "^CNXAUTO",
          "Nifty Pharma": "^CNXPHARMA", "Nifty FMCG": "^CNXFMCG",
          "Gold ETF (GOLDBEES)": "GOLDBEES.NS", "Nifty ETF (NIFTYBEES)": "NIFTYBEES.NS"}
SECTOR_INDEX = {"Banking": ("^NSEBANK", "Nifty Bank"), "IT": ("^CNXIT", "Nifty IT"),
                "Auto": ("^CNXAUTO", "Nifty Auto"), "Pharma": ("^CNXPHARMA", "Nifty Pharma"),
                "FMCG": ("^CNXFMCG", "Nifty FMCG"), "Energy": ("^CNXENERGY", "Nifty Energy"),
                "Metals": ("^CNXMETAL", "Nifty Metal")}

st.set_page_config(page_title="NiftyLens Pro", page_icon="📈", layout="wide")
st.sidebar.title("📈 NiftyLens Pro")
dark = st.sidebar.toggle("🌙 Dark mode", value=st.query_params.get("dark") == "1", key="dark")
apply_style(dark)


# ---------- ticker at the top ----------
_lt = data.latest()
_items = "".join(f"<span>{r.symbol.replace('.NS', '')} {r.close:,.2f} {pc(r.daily_return)}</span>"
                 for r in _lt[_lt.symbol != INDEX].itertuples())
md(f'<div class="tape"><div>{_items}{_items}</div></div>')

# clicking a heatmap tile opens that stock
if "sym" in st.query_params:
    hit = data.stocks()[lambda d: d.symbol == st.query_params["sym"]]
    if not hit.empty:
        st.session_state["nav"], st.session_state["stock_name"] = "Stock", hit.company_name.iloc[0]
    st.query_params.clear()
if dark:  # remember the choice in the web address, so a tile click keeps it
    st.query_params["dark"] = "1"
elif "dark" in st.query_params:
    del st.query_params["dark"]


# ---------- page 1: Home ----------
def page_home():
    st.title("Home: market overview")
    idx, stk = _lt[_lt.symbol == INDEX], _lt[_lt.symbol != INDEX]
    n, adv = len(stk), int((stk.daily_return >= 0).sum())
    mood = "Strong" if adv >= n * .67 else "Positive" if adv >= n * .5 else "Mixed" if adv >= n * .33 else "Weak"

    a, b = st.columns(2)
    with a:
        if not idx.empty:
            metric("NIFTY 50", f"{idx.close.iloc[0]:,.2f}", idx.daily_return.iloc[0])
        h = data.prices(INDEX).tail(90)
        show(line([("NIFTY 50", h.date, h.close, P.blue)], 230), width="stretch")
    with b:
        g = stk.sort_values("daily_return", ascending=False)
        for title, part in (("Top gainers", g.head(3)), ("Top losers", g.tail(3).iloc[::-1])):
            card(title, [(r.company_name, pc(r.daily_return)) for r in part.itertuples()])

    pct = adv / n * 100 if n else 0
    md(f'Market mood: <b>{mood}</b> · {adv} stocks up, {n - adv} down'
       f'<div class="meter" style="background:linear-gradient(90deg,{P.up} {pct}%,{P.down} {pct}%)"></div>')

    sector = st.radio("Sector", ["All"] + sorted(stk.sector.unique()), horizontal=True)
    shown = stk if sector == "All" else stk[stk.sector == sector]
    keep = "&dark=1" if P.dark else ""
    tiles = "".join(f'<a class="tile" target="_self" href="?sym={r.symbol}{keep}" style="background:{heat(r.daily_return)}">'
                    f'<b>{r.company_name}</b><span class="mute">{r.sector}</span>'
                    f'<div style="font-size:20px;font-weight:800">{r.close:,.0f}</div>{pc(r.daily_return)}</a>'
                    for r in shown.itertuples())
    md(f'<div class="card"><h4>Sector heatmap (click a tile)</h4><div class="heat">{tiles}</div></div>')


# ---------- page 2: Sectors ----------
def page_sectors():
    st.title("Sectors")
    st.caption("Pick a sector to see its index and every stock in it.")
    stk = _lt[_lt.symbol != INDEX]
    sectors = [s for s in SECTOR_INDEX if s in set(stk.sector)]
    if not sectors:
        st.warning("No sector data yet. Run the pipeline first.")
        return
    sec = st.radio("Sector", sectors, horizontal=True)
    part = stk[stk.sector == sec].sort_values("daily_return", ascending=False)
    idx_sym, idx_name = SECTOR_INDEX[sec]

    a, b = st.columns([1.6, 1])
    with a:
        ix = data.live(idx_sym)
        if ix is not None and len(ix) > 5:
            ix = ix.tail(126)
            metric(idx_name, f"{ix.close.iloc[-1]:,.2f}", (ix.close.iloc[-1] / ix.close.iloc[-2] - 1) * 100)
            show(line([(idx_name, ix.date, ix.close, P.blue)], 250), width="stretch")
        else:
            st.info(f"{idx_name} index data is not available right now.")
    with b:
        up = int((part.daily_return >= 0).sum())
        card(f"{sec} summary", [("Stocks", len(part)), ("Up / down today", f"{up} / {len(part) - up}"),
                                ("Average move", pc(part.daily_return.mean())),
                                ("Best", part.company_name.iloc[0]), ("Weakest", part.company_name.iloc[-1])])

    bar = go.Figure(go.Bar(x=part.company_name, y=part.daily_return,
                           marker_color=[P.up if x >= 0 else P.down for x in part.daily_return]))
    bar.update_layout(height=300, yaxis_title="Today (%)", margin=dict(l=0, r=0, t=10, b=0))
    show(bar, width="stretch")

    st.subheader(f"All {sec} stocks, last 3 months")
    traces = []
    for sym, name in zip(part.symbol, part.company_name):
        d = data.prices(sym).tail(63)
        traces.append((name, d.date, d.close / d.close.iloc[0] * 100, None))
    show(line(traces, 380, "Growth (starts at 100)"), width="stretch")
    st.dataframe(part[["company_name", "close", "daily_return", "risk_label"]].rename(
        columns={"company_name": "Company", "close": "Price (Rs)", "daily_return": "Today (%)", "risk_label": "Risk"}),
        hide_index=True, width="stretch")


# ---------- page 3: Stock ----------
def page_stock():
    st.title("Stock details")
    if st.radio("Find a company", ["From our database", "Search any company"], horizontal=True) == "From our database":
        s = data.stocks()
        name = st.selectbox("Choose a company (type to search)", s.company_name, key="stock_name")
        sym, sector = s[s.company_name == name][["symbol", "sector"]].iloc[0]
        df, said = data.prices(sym), data.insight(sym)
    else:
        found = search_box("st", "Type a company or bank name (example: Axis Bank, Kotak, Wipro, ONGC)")
        if not found:
            return
        sym, name = found
        sector, df, said = "Live from Yahoo", data.live(sym), None
        st.caption("This company is not in our database, so its data is fetched live and is not stored.")
    if df is None or len(df) < 31:
        st.warning("Not enough data for this one. Run the pipeline, or try another company.")
        return

    df, day, vol, risk, (tname, tcls) = analyze(df)
    last, prev, p = df.iloc[-1], df.iloc[-2], df.close.iloc[-1]
    said = said or (f"{name} {'rose' if day >= 0 else 'fell'} {abs(day):.1f}% on the last trading day and is "
                    f"{'above' if p >= last.ma30 else 'below'} its 30-day average.")

    main, side = st.columns([3, 1.3])
    with main:
        md(f'<div class="mute">{sector} · {sym}</div>'
           f'<div style="font-size:40px;font-weight:800;color:{P.ink}">₹{p:,.2f} <span style="font-size:18px">{pc(day)}</span></div>'
           f'<div><span class="chip {tcls}">{tname}</span> <span class="mute">trend from the 7 and 30 day averages</span></div>'
           f'<div class="say">{said}</div>')
        tf = st.radio("Time frame", list(TIMEFRAMES), horizontal=True)
        c1, c2, c3, c4 = st.columns([1.2, 1.2, 1, 1])
        kind = c1.radio("Chart", ["Candles", "Line"], horizontal=True)
        days = {"1M": 21, "3M": 63, "6M": 126, "1Y": 250}[c2.radio("Range (daily only)", ["1M", "3M", "6M", "1Y"], index=1, horizontal=True)]
        show7, show30 = c3.checkbox("MA 7", True), c4.checkbox("MA 30", True)

        v = df.tail(days)
        if tf != "Daily":
            m = data.live(sym, TIMEFRAMES[tf])
            if m is None or m.empty:
                st.warning("No intraday data right now (market closed, or the source is busy). Showing daily instead.")
                tf = "Daily"
            else:
                v = add_ma(m.tail(600))
                st.caption(f"Live {tf} candles for the latest sessions, in Indian time. Not stored, may be delayed a few minutes.")

        fig = go.Figure()
        if kind == "Candles":
            fig.add_trace(go.Candlestick(x=v.date, open=v.open, high=v.high, low=v.low, close=v.close,
                                         increasing_line_color=P.up, decreasing_line_color=P.down, name="Price"))
        else:
            fig.add_trace(go.Scatter(x=v.date, y=v.close, name="Price", line=dict(color=P.blue, width=2)))
        if show7:
            fig.add_trace(go.Scatter(x=v.date, y=v.ma7, name="MA 7", line=dict(color=P.acc, width=1.5)))
        if show30:
            fig.add_trace(go.Scatter(x=v.date, y=v.ma30, name="MA 30", line=dict(color=P.ink, width=1.5, dash="dash")))
        breaks = [dict(bounds=["sat", "mon"])] + ([] if tf == "Daily" else [dict(bounds=[15.5, 9.25], pattern="hour")])
        fig.update_xaxes(rangebreaks=breaks)
        fig.update_layout(height=430, xaxis_rangeslider_visible=False,
                          margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h"))
        show(fig, width="stretch")
        st.caption("Green candle = closed higher than it opened. MA lines are the average price of the last 7 and "
                   "30 trading days. They smooth out daily ups and downs.")

    with side:
        card("Today", [("Open", f"{last.open:,.2f}"), ("High", f"{last.high:,.2f}"), ("Low", f"{last.low:,.2f}"),
                       ("Prev close", f"{prev.close:,.2f}"), ("Volume", f"{int(last.volume):,}"),
                       ("6M high / low", f"{df.tail(126).high.max():,.0f} / {df.tail(126).low.min():,.0f}")])
        md(f'<div class="card"><h4>Risk meter</h4><span class="chip {risk}">{risk}</span> '
           f'<span class="mute">{vol:.0f}% yearly swing</span>'
           f'<div class="meter"><i style="left:calc({min(vol / 40, 1) * 100}% - 2px)"></i></div></div>')
        with st.container(border=True):
            st.markdown("**What if I had invested?**")
            amt = st.slider("Amount (₹)", 5000, 100000, 25000, 5000)
            mon = st.slider("Months ago", 1, 6, 3)
            if len(df) > mon * 21:
                now = amt * p / df.close.iloc[-1 - mon * 21]
                md(f'<div style="font-size:24px;font-weight:800;color:{P.ink}">₹{now:,.0f} {pc((now / amt - 1) * 100)}</div>'
                   '<div class="mute" style="font-size:13px">Past results only. Not a prediction.</div>')


# ---------- page 4: Compare ----------
def pick(label, default, key):
    """One side of the comparison. Returns (name, date+close table, source)."""
    db = data.stocks()
    options = list(db.company_name) + [f"{k} (from Yahoo)" for k, v in EXTRAS.items() if v not in set(db.symbol)]
    choice = st.selectbox(label, options + ["Search any Indian stock..."], index=default, key=key)
    if choice in set(db.company_name):
        return choice, data.prices(db[db.company_name == choice].symbol.iloc[0]), "our database"
    if choice.endswith("(from Yahoo)"):
        name = choice.replace(" (from Yahoo)", "")
        return name, data.live(EXTRAS[name]), "Yahoo (live)"
    found = search_box(key, "Type any Indian company name or NSE symbol (example: Tata Power, ONGC, IRCTC)")
    return (found[1], data.live(found[0]), "Yahoo (live)") if found else (None, None, None)


def page_compare():
    st.title("Compare anything")
    st.caption("Pick from our database, or choose an Indian index or ETF, or search any NSE/BSE company. "
               "Anything outside our database is fetched live and is not stored.")
    c1, c2, c3 = st.columns([2, 2, 1])
    with c1:
        na, da, sa = pick("First", 0, "ca")
    with c2:
        nb, db_, sb = pick("Second", 1, "cb")
    period = c3.radio("Period", ["3M", "6M", "1Y"], index=1)
    if na is None or nb is None:
        return st.info("Type a symbol to continue.")
    if da is None or db_ is None:
        return st.error("Could not find data for one of them. Check the spelling.")
    if na == nb:
        return st.info("Choose two different things.")

    m = da[["date", "close"]].merge(db_[["date", "close"]], on="date", suffixes=("_a", "_b"))
    m = m.sort_values("date").tail({"3M": 63, "6M": 126, "1Y": 250}[period])
    if len(m) < 10:
        return st.error("Not enough common trading days to compare.")

    def stats(s):  # return %, yearly swing %, biggest fall from a peak %
        return (s.iloc[-1] / s.iloc[0] - 1) * 100, s.pct_change().std() * 252 ** .5 * 100, ((s / s.cummax()) - 1).min() * 100
    (ra, va, da_), (rb, vb, db2) = stats(m.close_a), stats(m.close_b)
    win, lose = (na, nb) if ra >= rb else (nb, na)
    st.success(f"Over the last {period}, {win} did better ({max(ra, rb):+.1f}%) than {lose} ({min(ra, rb):+.1f}%).")
    show(line([(na, m.date, m.close_a / m.close_a.iloc[0] * 100, P.blue),
                          (nb, m.date, m.close_b / m.close_b.iloc[0] * 100, P.acc)], 420, "Growth (starts at 100)"),
                    width="stretch")
    st.dataframe({"": ["Return", "Yearly swing (risk)", "Biggest fall from a peak", "Data source"],
                  na: [f"{ra:+.1f}%", f"{va:.0f}%", f"{da_:.1f}%", sa],
                  nb: [f"{rb:+.1f}%", f"{vb:.0f}%", f"{db2:.1f}%", sb]}, hide_index=True, width="stretch")
    st.caption(f"Correlation of daily moves: {m.close_a.pct_change().corr(m.close_b.pct_change()):.2f} "
               "(close to 1 = they move together, close to 0 = independent). We compare % growth, not prices, "
               "so a cheap and an expensive stock can be compared fairly.")


# ---------- page 5: How it works ----------
def page_pipeline():
    st.title("How it works")
    steps = [("1. Collect", "Download the day's prices from a public source."), ("2. Clean", "Fix duplicates and remove wrong values."),
             ("3. Store", "Save everything in a PostgreSQL database."), ("4. Show", "Work out trends and risk, then draw them here.")]
    for col, (t, d) in zip(st.columns(4), steps):
        col.markdown(f'<div class="card"><b>{t}</b><div class="mute">{d}</div></div>', unsafe_allow_html=True)
    runs = data.runs()
    if runs.empty:
        return st.warning("The pipeline has not run yet.")
    r = runs.iloc[0]
    for col, (k, v) in zip(st.columns(4), [("Ran at", r.run_time.strftime("%d %b, %H:%M")), ("Status", r.status),
                                           ("Rows in database", f"{int(r.rows_in_db):,}"), ("Latest data date", str(r.latest_date))]):
        metric(k, v, where=col)
    (st.success if r.status == "Success" else st.warning)(r.message)
    st.dataframe(runs, hide_index=True, width="stretch")


# ---------- menu ----------
PAGES = {"Home": page_home, "Sectors": page_sectors, "Stock": page_stock,
         "Compare": page_compare, "How it works": page_pipeline}
PAGES[st.sidebar.radio("Go to", list(PAGES), key="nav")]()
st.sidebar.caption("Updated once a day after the market closes (end-of-day prices). Source: Yahoo Finance "
                   "(unofficial), so prices may differ slightly from NSE. For understanding only, not investment advice.")