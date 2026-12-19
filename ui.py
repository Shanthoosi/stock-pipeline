"""Look and feel: light and dark colours, CSS and the small helpers every page uses."""
from types import SimpleNamespace

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

import market_data as data

LIGHT = dict(bg="#f1f4f9", panel="#ffffff", ink="#14213d", mute="#5a6a85", line="#dbe2ee",
             up="#12795a", down="#c62f3f", acc="#b86e00", blue="#2956d6", heat_up="18,121,90", heat_down="198,47,63")
DARK = dict(bg="#0b1220", panel="#131d33", ink="#e6ecf7", mute="#93a3bf", line="#25344f",
            up="#22c58b", down="#ff6b7a", acc="#f5a524", blue="#6f9bff", heat_up="34,197,139", heat_down="255,107,122")
P = SimpleNamespace(dark=False, **LIGHT)  # the colours in use right now: P.up, P.blue, ...

CSS = """<style>
.block-container{padding-top:4.5rem;max-width:1280px}
.stApp,[data-testid="stHeader"]{background:@bg}
[data-testid="stSidebar"]{background:@panel;border-right:1px solid @line}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,.stApp li,
[data-testid="stMetricValue"],[data-testid="stMetricLabel"]{color:@ink}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] *{color:@mute!important}
[data-testid="stAlert"] *{color:#14213d!important}
[data-testid="stMarkdownContainer"]{color:@ink}
[data-testid="stMetricDelta"],[data-testid="stMetricDelta"] *{color:#12795a!important}
[data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Down"]),[data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Down"]) *{color:#c62f3f!important}
[data-baseweb="select"] *,input,textarea{color:@ink!important}
[data-baseweb="select"]>div,[data-baseweb="input"],[data-baseweb="base-input"],input{background:@panel!important;border-color:@line!important}
[data-baseweb="popover"] *{background:@panel!important;color:@ink!important}
[data-testid="stVerticalBlockBorderWrapper"]{border-color:@line!important}
.tape{overflow:hidden;white-space:nowrap;border:1px solid @line;border-radius:10px;background:@panel;color:@ink!important;margin-bottom:14px}
.tape div{display:inline-block;padding:8px 0;animation:tp 60s linear infinite}
.tape span{margin:0 18px;font-weight:600}
@keyframes tp{to{transform:translateX(-50%)}}
.card{background:@panel;color:@ink;border:1px solid @line;border-radius:12px;padding:14px;margin-bottom:12px}
.card h4{margin:0 0 8px;font-size:13px;color:@mute!important;text-transform:uppercase;letter-spacing:.06em}
.kv{display:flex;justify-content:space-between;padding:6px 0;border-top:1px solid @line}
.heat{display:grid;gap:8px;grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}
.tile{display:block;border-radius:10px;padding:12px;border:1px solid @line;text-decoration:none!important;color:@ink!important;min-height:84px}
.chip{display:inline-block;font-weight:700;font-size:13px;padding:2px 10px;border-radius:99px}
.Low{background:color-mix(in srgb,@up 16%,transparent);color:@up!important}
.Medium{background:color-mix(in srgb,@acc 16%,transparent);color:@acc!important}
.High{background:color-mix(in srgb,@down 16%,transparent);color:@down!important}
.meter{height:8px;border-radius:99px;background:linear-gradient(90deg,@up,@acc,@down);position:relative;margin:10px 0 4px}
.meter i{position:absolute;top:-4px;width:4px;height:16px;border-radius:2px;background:@ink}
.say{border-left:3px solid @acc;padding-left:12px;margin:10px 0;color:@ink}
.up{color:@up!important}.down{color:@down!important}.mute{color:@mute!important}
</style>"""
DARK_ONLY = '<style>[data-testid="stDataFrame"]{filter:invert(.9) hue-rotate(180deg)}</style>'  # dark tables


def _template(dark):
    t = go.layout.Template(pio.templates["plotly_dark" if dark else "plotly_white"])
    t.layout.paper_bgcolor = t.layout.plot_bgcolor = "rgba(0,0,0,0)"
    return t


def apply_style(dark=False):
    """Switch every colour (page, cards, charts) to light or dark."""
    colours = DARK if dark else LIGHT
    vars(P).update(colours, dark=dark)
    css = CSS + (DARK_ONLY if dark else "")
    for name in sorted(colours, key=len, reverse=True):
        css = css.replace("@" + name, colours[name])
    st.markdown(css, unsafe_allow_html=True)


def show(fig, **_):
    """Draw a chart in the current light or dark colours."""
    fig.update_layout(template=_template(P.dark))
    st.plotly_chart(fig, width="stretch", theme=None)


def pc(x):
    """Percent with a green up arrow or a red down arrow."""
    return f'<span class="{"up" if x >= 0 else "down"}">{"▲" if x >= 0 else "▼"} {abs(x):.2f}%</span>'


def heat(x):
    """Tile colour: greener for bigger gains, redder for bigger falls."""
    a = .12 + .45 * min(abs(x) / 3, 1)
    return f"rgba({P.heat_up},{a})" if x >= 0 else f"rgba({P.heat_down},{a})"


def md(html):
    st.markdown(html, unsafe_allow_html=True)


def metric(label, value, change=None, where=st):
    """A number box: small label, big value, and an optional green/red change in %."""
    delta = f'<div style="font-size:15px;margin-top:2px">{pc(change)}</div>' if change is not None else ""
    where.markdown(f'<div style="margin-bottom:10px"><div style="color:{P.mute};font-size:14px">{label}</div>'
                   f'<div style="color:{P.ink};font-size:32px;font-weight:600;line-height:1.2">{value}</div>{delta}</div>',
                   unsafe_allow_html=True)


def card(title, rows):
    body = "".join(f'<div class="kv"><span>{k}</span><b>{v}</b></div>' for k, v in rows)
    md(f'<div class="card"><h4>{title}</h4>{body}</div>')


def line(traces, height=420, ytitle=None):
    """Line chart. traces = [(name, x, y, colour), ...]"""
    fig = go.Figure([go.Scatter(x=x, y=y, name=n, line=dict(color=c, width=2)) for n, x, y, c in traces])
    fig.update_layout(height=height, yaxis_title=ytitle,
                      margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h"))
    return fig


def add_ma(df):
    """Add the 7-day and 30-day average price columns."""
    df = df.copy()
    df["ma7"], df["ma30"] = df.close.rolling(7).mean(), df.close.rolling(30).mean()
    return df


def analyze(df):
    """Today's move, yearly swing (risk), risk label and trend of one stock."""
    df = add_ma(df)
    day = (df.close.iloc[-1] / df.close.iloc[-2] - 1) * 100
    vol = df.close.pct_change().tail(30).std() * 252 ** .5 * 100
    risk = "Low" if vol < 18 else "Medium" if vol < 28 else "High"
    p, a, b = df.close.iloc[-1], df.ma7.iloc[-1], df.ma30.iloc[-1]
    trend = ("Uptrend", "Low") if p > b and a > b else ("Downtrend", "High") if p < b and a < b else ("Sideways", "Medium")
    return df, day, vol, risk, trend


def search_box(key, label):
    """Type a name, pick from NSE/BSE matches. Returns (symbol, name) or None."""
    term = st.text_input(label, key=key + "t").strip()
    if not term:
        st.info("Type a name above. It searches companies listed on NSE and BSE.")
        return None
    found = data.search(term)
    if not found:
        sym = data.indian_symbol(term)
        return sym, sym
    options = {f"{n} ({s})": (s, n) for s, n in found}
    return options[st.selectbox("Pick the right one", list(options), key=key + "s")]