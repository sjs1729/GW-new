"""Shared look and feel. Every page calls page_start(), then uses these parts."""
import base64
import io
from html import escape

import pandas as pd
import streamlit as st
from PIL import Image

from shared_functions import display_amount

NAV = [
    ("GroWealth.py", "Home"),
    ("pages/1_Retirement_Readiness_Score.py", "Retirement"),
    ("pages/2_Life_Goal_Planning.py", "Goals"),
    ("pages/3_MF_Screener.py", "Screener"),
    ("pages/4_Fact_Sheet.py", "Fact Sheet"),
    ("pages/6_Systematic_Investment_Calculators.py", "Calculators"),
]

CSS = """
<style>
:root { --ink:#0B1F17; --panel:#143026; --lime:#C9F04D; --green:#2F7D32; --soft:#B9C9BF;
        --display:'Barlow Condensed','Arial Narrow',sans-serif; }

/* page frame */
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"] { display:none; }
.stMainBlockContainer { max-width:1180px; padding:0 24px 56px; }

/* full-width dark header */
.st-key-gw_header { background:var(--ink); box-shadow:0 0 0 100vmax var(--ink);
  clip-path:inset(0 -100vmax -20px); padding:12px 0; }
.gw-brand { display:flex; align-items:center; gap:12px; color:#fff; white-space:nowrap; }
.gw-brand img { width:44px; height:44px; border-radius:12px; }
.gw-brand b { display:block; font:italic 700 26px/1 var(--display); }
.gw-brand span { font-size:13px; color:var(--soft); }
.st-key-gw_nav > * { flex:0 0 auto !important; width:auto !important; }
.st-key-gw_nav a { min-height:44px; padding:0 14px; border-radius:999px; display:flex; align-items:center; }
.st-key-gw_nav a p { color:#DCE6DF !important; font-weight:600; white-space:nowrap; }
.st-key-gw_nav a:hover { background:var(--panel); }
.st-key-gw_nav [class*="st-key-gw_here"] a { background:var(--panel); }

/* photo banner */
.gw-hero { position:relative; color:#fff; padding:56px 0; min-height:300px; display:flex; align-items:center;
  background:var(--ink); box-shadow:0 0 0 100vmax var(--ink); clip-path:inset(0 -100vmax); }
.gw-hero img { position:absolute; right:calc(50% - 50vw); top:0; width:min(58vw,900px); max-width:none; height:100%; object-fit:cover; object-position:50% 25%;
  -webkit-mask-image:linear-gradient(90deg,transparent,#000 55%); mask-image:linear-gradient(90deg,transparent,#000 55%); }
.gw-hero div { position:relative; max-width:min(460px,48%); }
.gw-hero h1 { font:italic 700 clamp(46px,8vw,84px)/.95 var(--display); color:#fff; margin:0 0 14px; padding:0;
  text-transform:uppercase; letter-spacing:0; }
.gw-hero p { font-size:18px; line-height:1.5; color:#DCE6DF; margin:0; }

/* headings, cards */
.gw-title { font:700 30px/1.1 var(--display); text-transform:uppercase; color:var(--ink); margin:12px 0 0; padding:0;
  display:flex; align-items:center; gap:10px; }
.gw-title::before { content:""; width:7px; height:24px; background:var(--green); transform:skewX(-14deg); }
[class*="st-key-gw_card"] { background:#fff; border:1px solid #D3D9CB; border-radius:16px; padding:24px;
  box-shadow:0 2px 8px rgba(11,31,23,.06); }
.gw-result { background:var(--ink); color:#fff; border-radius:16px; padding:28px; }
.gw-result .lbl { color:var(--soft); font-size:16px; }
.gw-result .big { font:italic 700 clamp(52px,9vw,72px)/1.05 var(--display); color:var(--lime);
  font-variant-numeric:tabular-nums; }
.gw-result .row { display:flex; justify-content:space-between; align-items:baseline; gap:16px; padding:14px 0;
  border-top:1px solid #2B4A3D; }
.gw-result .row b { font:700 26px/1 var(--display); white-space:nowrap; }
.gw-result .big + .row { margin-top:20px; }
.gw-bar { display:flex; gap:3px; height:14px; border-radius:7px; overflow:hidden; margin:12px 0; }
.gw-key { display:flex; gap:20px; font-weight:600; }
.gw-key i { display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:8px; }

/* plain banner (pages without a photo) */
.gw-hero.plain { min-height:0; padding:36px 0 40px; }
.gw-hero.plain div { max-width:640px; }
.gw-hero.plain h1 { font-size:clamp(42px,6vw,64px); }

/* key figures */
.gw-kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:1px; background:#D3D9CB;
  border:1px solid #D3D9CB; border-radius:16px; overflow:hidden; }
.gw-kpis div { background:#fff; padding:14px 16px; }
.gw-kpis span { display:block; font-size:14px; color:#4C6156; }
.gw-kpis b { font:700 24px/1.2 var(--display); color:var(--ink); overflow-wrap:anywhere; }

/* key beside the doughnut */
.gw-mix { display:grid; gap:2px; }
.gw-mix div { display:flex; align-items:center; gap:10px; padding:7px 0; border-top:1px solid #E3E7DB; }
.gw-mix i { width:12px; height:12px; border-radius:3px; flex:none; }
.gw-mix b { margin-left:auto; font-variant-numeric:tabular-nums; }

/* tables: rows on wide screens, stacked cards on phones */
.gw-table { width:100%; border-collapse:separate; border-spacing:0; background:#fff; border:1px solid #D3D9CB;
  border-radius:16px; overflow:hidden; font-variant-numeric:tabular-nums; }
.gw-table th { text-align:right; font-size:14px; font-weight:600; color:#4C6156; padding:12px 16px; background:#E8EBE0; }
.gw-table td { text-align:right; padding:12px 16px; border-top:1px solid #E3E7DB; }
.gw-table th:first-child, .gw-table td:first-child { text-align:left; font-weight:600; }
.gw-table tr.total td { font-weight:700; background:#F4F5EF; }

/* 20-day heat map */
.gw-heat { display:grid; grid-template-columns:repeat(5,1fr); gap:6px; text-align:center; font-size:14px; }
.gw-heat b { font-size:13px; color:#4C6156; font-weight:600; }
.gw-heat div { border-radius:10px; padding:8px 2px; min-height:54px; line-height:1.35; color:var(--ink); font-weight:600; }
.gw-heat div small { display:block; font-size:12px; font-weight:500; }

/* retirement score */
.gw-zone { position:relative; display:flex; gap:3px; height:12px; margin:18px 0 8px; }
.gw-zone span { border-radius:6px; }
.gw-zone i { position:absolute; top:-6px; width:6px; height:24px; margin-left:-3px; background:#fff; border-radius:3px;
  box-shadow:0 0 0 3px var(--ink); }

/* home page tool cards; the whole card is the link */
[class*="st-key-gw_tool"] { position:relative; background:#fff; border:1px solid #D3D9CB; border-radius:16px; overflow:hidden;
  gap:0; box-shadow:0 2px 8px rgba(11,31,23,.06); padding-bottom:18px; transition:box-shadow .15s; }
[class*="st-key-gw_tool"]:hover { box-shadow:0 6px 18px rgba(11,31,23,.16); }
.gw-tool-top { height:112px; display:flex; align-items:center; justify-content:center; }
.gw-tool-top img { height:76px; }
.gw-tool-text { padding:18px 20px 0; color:#4C6156; }
[class*="st-key-gw_tool"] [data-testid="stPageLink"] { padding:16px 20px 0; }
[class*="st-key-gw_tool"] [data-testid="stPageLink"] a { padding:0; background:none !important; }
[class*="st-key-gw_tool"] [data-testid="stPageLink"] p { font:700 28px/1.1 var(--display); text-transform:uppercase; color:var(--ink); }

/* fund cards; the whole card is the link */
[class*="st-key-gw_fund"] { position:relative; background:#fff; border:1px solid #D3D9CB; border-radius:16px;
  padding:16px 20px; gap:6px; }
[class*="st-key-gw_fund"]:hover { border-color:var(--green); }
[class*="st-key-gw_fund_on"] { border:2px solid var(--green); background:#F1F7E4; }
[class*="st-key-gw_fund"] [data-testid="stPageLink"] a { padding:0; background:none !important; }
[class*="st-key-gw_fund"] [data-testid="stPageLink"] p { font-size:18px; font-weight:700; color:var(--ink); white-space:normal; line-height:1.3; }
[class*="st-key-gw_tool"] a::after, [class*="st-key-gw_fund"] a::after { content:""; position:absolute; inset:0; z-index:1; }
[class*="st-key-gw_tool"] :is(.stElementContainer,[data-testid="stPageLink"],[data-testid="stPageLink"] *),
[class*="st-key-gw_fund"] :is(.stElementContainer,[data-testid="stPageLink"],[data-testid="stPageLink"] *) { position:static; }
.gw-fund { display:flex; justify-content:space-between; align-items:flex-end; gap:16px; flex-wrap:wrap; }
.gw-fund > span { color:#4C6156; font-size:15px; }
.gw-fund dl { display:flex; gap:28px; margin:0 !important; padding:0 !important; }
.gw-fund :is(dt,dd) { margin:0 !important; padding:0 !important; }
.gw-fund dl div { text-align:right; }
.gw-fund dt { white-space:nowrap; font-size:13px; color:#4C6156; font-weight:500; }
.gw-fund dd { margin:0; font:700 22px/1.2 var(--display); white-space:nowrap; }

/* tabs */
.stTabs [role="tab"] { min-height:48px; }
.stTabs [role="tab"] p { font-size:16px; font-weight:600; }

/* footer */
.st-key-gw_footer { background:var(--ink); box-shadow:0 0 0 100vmax var(--ink); clip-path:inset(0 -100vmax); padding:32px 0; margin-top:48px; }
.st-key-gw_footer p, .st-key-gw_footer a { color:#DCE6DF !important; }
.stMainBlockContainer:has(.st-key-gw_footer) { padding-bottom:0; }

/* touch-friendly controls */
[data-testid="stWidgetLabel"] p { font-size:16px; font-weight:600; }
[data-testid="stNumberInputContainer"] input { font-size:18px; min-height:46px; }
[data-testid="stTextInput"] input, [data-testid="stDateInput"] *, [data-testid="stSelectbox"] *, [data-testid="stMultiSelect"] * { font-size:16px; }
[data-testid="stNumberInputContainer"] button { min-width:44px; }
[data-testid="stPills"] button, [data-testid="stButtonGroup"] button { min-height:44px; padding:0 18px; }

/* retirement: year-by-year table */
.gw-years { max-height:420px; overflow:auto; }
.gw-years table { width:100%; border-collapse:collapse; font-variant-numeric:tabular-nums; font-size:14px; }
.gw-years th, .gw-years td { text-align:center !important; padding:8px 4px; border-bottom:1px solid #DDE2D6; }
.gw-years th { position:sticky; top:0; background:#EDEFE6; font-weight:600; }
.gw-flag { display:inline-block; min-width:56px; padding:2px 6px; border-radius:999px; font-size:12px; font-weight:600; }
.gw-flag.red { background:#C62828; color:#fff; }
.gw-flag.amber { background:#FFC24B; color:#0B1F17; }
.gw-flag.green { background:#2F7D32; color:#fff; }
/* narrow screens: every menu item visible, three to a row */
@media (max-width:760px) {
  .st-key-gw_header > * { flex:1 1 100% !important; width:100% !important; }
  .st-key-gw_nav { display:grid !important; grid-template-columns:repeat(3,1fr); gap:6px !important; width:100% !important; grid-auto-rows:44px; }
  .st-key-gw_nav > *, .st-key-gw_nav div:has(a) { width:100% !important; max-width:none !important; }
  .st-key-gw_nav a { justify-content:center; padding:0 4px; border-radius:10px; background:#12291F; width:100%; }
  .st-key-gw_nav [class*="st-key-gw_here"] a { background:var(--green); }
}

/* chart settings: four across, or two by two on phones */
.st-key-gw_chart_settings { display:grid !important; grid-template-columns:repeat(4,1fr); gap:12px 16px; }
.st-key-gw_chart_settings > * { width:100% !important; min-width:0; }

@media (max-width:640px) {
  .stMainBlockContainer { padding:0 16px 40px; }
  .gw-hero { min-height:430px; padding:32px 0; align-items:flex-start; }
  .gw-hero div { max-width:none; }
  .gw-hero img { left:-16px; right:auto; top:auto; bottom:0; width:calc(100% + 32px); max-width:none; height:58%;
    -webkit-mask-image:linear-gradient(180deg,transparent,#000 50%); mask-image:linear-gradient(180deg,transparent,#000 50%); }
  [class*="st-key-gw_card"] { padding:18px; }
  .gw-result { padding:22px; }
  .st-key-gw_chart_settings { grid-template-columns:1fr 1fr; }
  .gw-hero.plain { min-height:0; padding:28px 0 32px; }
  .gw-kpis { grid-template-columns:1fr 1fr; }
  .gw-kpis div:last-child:nth-child(odd) { grid-column:1/-1; }
  .gw-fund dl { width:100%; display:grid; grid-template-columns:repeat(3,1fr); gap:8px 12px; }
  .gw-fund dl div { text-align:left; }
  .gw-table, .gw-table tbody, .gw-table tr, .gw-table td { display:block; width:100%; }
  .gw-table { background:none; border:0; border-radius:0; }
  .gw-table thead { display:none; }
  .gw-table tr { background:#fff; border:1px solid #D3D9CB; border-radius:16px; padding:8px 18px; margin-bottom:12px; }
  .gw-table td { display:flex; justify-content:space-between; gap:16px; padding:8px 0; text-align:right; }
  .gw-table td::before { content:attr(data-label); color:#4C6156; font-weight:500; text-align:left; }
  .gw-table td:first-child { border:0; font:700 22px/1.2 var(--display); }
  .gw-table td:first-child::before { content:none; }
  .gw-table tr.total td { background:none; }
}
</style>
"""


@st.cache_data
def _image_uri(path, width):
    """Shrink an image once and embed it, so phones never download the original."""
    img = Image.open(path).convert("RGB")
    img.thumbnail((width, width))
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=78)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def page_start(title):
    st.set_page_config(page_title=f"{title} | GroWealth", page_icon="nirvana.ico", layout="wide")
    st.html(CSS)
    with st.container(key="gw_header", horizontal=True, vertical_alignment="center",
                      horizontal_alignment="distribute"):
        st.html(
            f'<div class="gw-brand"><img src="{_image_uri("gw_mark.png", 168)}" alt="">'
            "<div><b>GroWealth</b><span>Investments</span></div></div>",
            width="content",
        )
        with st.container(key="gw_nav", horizontal=True, wrap=False, gap="xxsmall", width="content"):
            for page, label in NAV:
                here = "gw_here" if label == title else "gw_link"
                with st.container(key=f"{here}_{label.replace(' ', '_')}", width="content"):
                    st.page_link(page, label=label, width="content")


def hero(title, text, image=None):
    img = f'<img src="{_image_uri(image, 1200)}" alt="">' if image else ""
    st.html(
        f'<div class="gw-hero{"" if image else " plain"}">{img}'
        f"<div><h1>{escape(title)}</h1><p>{escape(text)}</p></div></div>"
    )


def section(title):
    st.html(f'<h2 class="gw-title">{escape(title)}</h2>')


def card(name):
    return st.container(key=f"gw_card_{name}")


def _rows(rows):
    return "".join(f'<div class="row"><span class="lbl">{escape(k)}</span><b>{escape(v)}</b></div>' for k, v in rows)


def result_panel(label, value, rows, allocation=None):
    mix = ""
    if allocation:
        colours = {"Equity": "#C9F04D", "Debt": "#6FA8DC"}
        parts = [(n, p, colours.get(n, "#E8EBE0")) for n, p in allocation.items() if p]
        bar = "".join(f'<span style="width:{p}%;background:{c}"></span>' for _, p, c in parts)
        key = "".join(f'<span><i style="background:{c}"></i>{escape(n)} {p}%</span>' for n, p, c in parts)
        mix = (f'<div class="row" style="display:block"><span class="lbl">Suggested mix</span>'
               f'<div class="gw-bar">{bar}</div><div class="gw-key">{key}</div></div>')
    st.html(f'<div class="gw-result"><div class="lbl">{escape(label)}</div>'
            f'<div class="big">{escape(value)}</div>{_rows(rows)}{mix}</div>')


def score_panel(score, message, rows):
    colour = "#FF8A7A" if score < 75 else "#FFC24B" if score < 95 else "#C9F04D"
    st.html(
        f'<div class="gw-result"><div class="lbl">Score out of 100</div>'
        f'<div class="big" style="color:{colour}">{score:g}</div>'
        '<div class="gw-zone"><span style="width:75%;background:#FF8A7A"></span>'
        '<span style="width:20%;background:#FFC24B"></span><span style="width:5%;background:#C9F04D"></span>'
        f'<i style="left:{min(max(score, 1), 99)}%"></i></div>'
        f'<p style="font-size:18px;margin:14px 0 20px">{escape(message)}</p>{_rows(rows)}</div>'
    )


def show(value, suffix="", places=2):
    """A number for display, or a dash when the data has none."""
    if value is None or pd.isna(value):
        return "–"
    if isinstance(value, str):
        return value
    return f"{round(value, places):g}{suffix}" if abs(value) < 1e5 else f"{value:,.0f}{suffix}"


def kpis(items):
    st.html('<div class="gw-kpis">' + "".join(
        f"<div><span>{escape(k)}</span><b>{escape(str(v))}</b></div>" for k, v in items) + "</div>")


MIX = ["#2F7D32", "#2F6DB5", "#C7661A", "#E0B12E", "#7A4E9E", "#2A9D9A", "#8FA398", "#B8507A"]


def doughnut(items, label, value):
    """Asset mix as a doughnut, with a figure in the middle. items: [(name, percent, colour)].
    Negative shares (money the fund owes) can't be drawn, so they appear only in the key."""
    import plotly.graph_objects as go

    drawn = [i for i in items if i[1] > 0]
    fig = go.Figure(go.Pie(
        labels=[k for k, _, _ in drawn], values=[v for _, v, _ in drawn], hole=0.66, sort=False, direction="clockwise",
        marker=dict(colors=[c for _, _, c in drawn], line=dict(color="#fff", width=2)), textinfo="none",
        customdata=[f"{v:.2f}%" for _, v, _ in drawn], hovertemplate="%{label}: %{customdata}<extra></extra>"))
    fig.update_layout(
        height=270, margin=dict(l=0, r=0, t=6, b=6), paper_bgcolor="rgba(0,0,0,0)", showlegend=False,
        font=dict(family="Barlow, sans-serif", color="#10231B"), hoverlabel=dict(bgcolor="#0B1F17", font_color="#fff"),
        annotations=[dict(text=escape(label), showarrow=False, yshift=17, font=dict(size=15, color="#4C6156")),
                     dict(text=f"<b>{escape(value)}</b>", showarrow=False, yshift=-7, font=dict(size=22))])
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
    st.html('<div class="gw-mix">' + "".join(
        f'<div><i style="background:{c}"></i><span>{escape(k)}</span><b>{v:.2f}%</b></div>' for k, v, c in items) + "</div>")


def table(df, total=False):
    head = "".join(f"<th>{escape(str(c))}</th>" for c in df.columns)
    body = ""
    for n, row in enumerate(df.itertuples(index=False)):
        cells = "".join(f'<td data-label="{escape(str(c))}">{escape(str(v))}</td>' for c, v in zip(df.columns, row))
        body += f'<tr class="{"total" if total and n == len(df) - 1 else ""}">{cells}</tr>'
    st.html(f'<table class="gw-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


def year_table(df):
    """Retirement plan by age: amounts in ₹ lakh, with a coloured flag. Everything is centred."""
    head = "".join(f"<th>{escape(c)}</th>" for c in ["Age", *df.columns])
    body = "".join(
        f"<tr><td>{age}</td>" + "".join(f"<td>{v / 100000:,.2f}</td>" for v in row[:-1])
        + f'<td><span class="gw-flag {row[-1].lower()}">{row[-1]}</span></td></tr>'
        for age, *row in df.itertuples())
    st.html(f'<div class="gw-years" tabindex="0"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def heat_colour(v):
    steps = [(-1, "#F08A83"), (-0.25, "#F6B3AE"), (0, "#FADAD7"), (0.25, "#DDF0D3"), (1, "#B5DFA3")]
    return next((c for limit, c in steps if v < limit), "#8CCB74")


def heat_weeks(changes):
    """Daily % moves (oldest first) grouped as [{weekday: (day, move)}, ...]."""
    weeks = {}
    for day, v in changes.items():
        if day.weekday() < 5 and pd.notna(v):
            weeks.setdefault(day.isocalendar()[:2], {})[day.weekday()] = (day, v)
    return list(weeks.values())


def heat_map(changes):
    cells = "".join(f"<b>{d}</b>" for d in ("Mon", "Tue", "Wed", "Thu", "Fri"))
    for week in heat_weeks(changes):
        for wd in range(5):
            if wd in week:
                day, v = week[wd]
                cells += f'<div style="background:{heat_colour(v)}">{v:+.2f}%<small>{day.day} {day:%b}</small></div>'
            else:
                cells += '<div style="background:#E8EBE0"></div>'
    st.html(f'<div class="gw-heat">{cells}</div>')


def fund_cards(df, name, metrics, highlight=None, step=10):
    """List funds as linked cards. metrics: [(label, column, formatter)]."""
    key = f"shown_{name}"
    shown = st.session_state.get(key, step)
    for code, row in df.head(shown).iterrows():
        box = "gw_fund_on" if code == highlight else "gw_fund"
        with st.container(key=f"{box}_{name}_{code}"):
            st.page_link("pages/4_Fact_Sheet.py", label=row["SCHEMES"], query_params={"id": str(code)})
            stats = "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(f(row[c]))}</dd></div>" for k, c, f in metrics)
            st.html(f'<div class="gw-fund"><span>{escape(row["SCHEME_CATEGORY"])} · '
                    f'{escape(row["FUND_HOUSE"])}</span><dl>{stats}</dl></div>')
    if len(df) > shown and st.button(f"Show more ({len(df) - shown} left)", key=f"more_{name}"):
        st.session_state[key] = shown + step
        st.rerun()


SERIES = ["#2F7D32", "#2F6DB5", "#C7661A"]


def money_chart(df, x_title="", height=340):
    """Line chart of rupee series, scaled to lakh or crore."""
    import plotly.graph_objects as go

    top = float(df.abs().max().max())
    unit, div = ("₹ crore", 1e7) if top >= 1e7 else ("₹ lakh", 1e5) if top >= 1e5 else ("₹", 1)
    fig = go.Figure()
    for col, colour in zip(df.columns, SERIES):
        fig.add_scatter(x=list(df.index), y=df[col] / div, name=col, mode="lines", line=dict(color=colour, width=2.5),
                        customdata=[display_amount(v) for v in df[col]], hovertemplate="%{customdata}")
    chart(fig, unit, x_title, height, legend=len(df.columns) > 1)


def chart(fig, y_title="", x_title="", height=340, legend=False):
    """Draw any Plotly figure in the house style, without trapping page scroll on phones."""
    grid = dict(gridcolor="#E3E7DB", zerolinecolor="#8FA398", fixedrange=True)
    fig.update_layout(
        height=height, margin=dict(l=4, r=8, t=56 if legend else 28, b=4), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Barlow, sans-serif", size=14, color="#10231B"), showlegend=legend, dragmode=False,
        legend=dict(orientation="h", y=1, yanchor="bottom", x=0, title=dict(text=y_title + "  ", side="left")), hoverlabel=dict(bgcolor="#0B1F17", font_color="#fff"),
    )
    fig.update_xaxes(title=x_title, automargin=True, **grid)
    fig.update_yaxes(title="", automargin=True, **grid)
    if not legend:
        fig.add_annotation(text=y_title, x=0, y=1, xref="paper", yref="paper", yshift=20, showarrow=False, xanchor="left",
                           font=dict(size=13, color="#4C6156"))
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def page_end():
    with st.container(key="gw_footer"):
        st.markdown("**GroWealth Investments**  \nQuestions? Email [helpdesk@gro-wealth.in](mailto:helpdesk@gro-wealth.in)")
