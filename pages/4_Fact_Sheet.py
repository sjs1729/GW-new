import re

import pandas as pd
import streamlit as st

import plotly.graph_objects as go

import ui
from core.factsheet_pdf import build_pdf
from core.funds import load_funds, nav_history, nav_or_none
from shared_functions import display_amount, get_lumpsum_inv_ret, get_sip_inv_ret

RANK_BY = {"1_YEAR_RETURN": "1-year return", "SHARPE": "Sharpe ratio", "FUND_RATING": "Rating", "AUM": "Fund size"}

ui.page_start("Fact Sheet")
funds = load_funds()


def pct(v):
    return ui.show(v, "%")


def crore(v):
    return "–" if pd.isna(v) else f"{display_amount(v)} Cr"


def stars(v):
    return f"{ui.show(v, places=1)} star" if v and pd.notna(v) else "Unrated"


# The fund lives in the address bar (?id=...), so links and refreshes keep working
try:
    linked = int(float(st.query_params.get("id", "")))
except ValueError:
    linked = None
if linked in funds.index and linked != st.session_state.get("linked"):
    st.session_state["fund"] = linked
st.session_state["linked"] = linked


def remember():
    st.query_params["id"] = str(st.session_state["fund"])
    st.session_state["linked"] = st.session_state["fund"]


if st.query_params.get("id") and linked not in funds.index:
    st.info("That fund isn't in our list. Choose another one below.")

code = st.session_state.get("fund", funds.index[0])
if code not in funds.index:
    code = funds.index[0]
st.session_state["fund"] = code
fund = funds.loc[code]
ui.hero(fund["SCHEMES"], f"{fund['SCHEME_TYPE']} · {fund['SCHEME_CATEGORY']} · {fund['FUND_HOUSE']}")

# Everything below feeds both the page and the PDF
debt = fund["SCHEME_TYPE"] == "Debt"
headline = [("1-year return", pct(fund["1_YEAR_RETURN"])), ("3-year return", pct(fund["3_YEAR_RETURN"])),
            ("5-year return", pct(fund["5_YEAR_RETURN"])), ("Rating", stars(fund["FUND_RATING"])),
            ("Fund size", crore(fund["AUM"])), ("Expense ratio", pct(fund["EXPENSE"]))]
if debt:
    parts = [("Sovereign", fund["SOV_RATED_DEBT"]), ("AAA rated", fund["AAA_RATED_DEBT"]),
             ("AA rated", fund["AA_RATED_DEBT"]), ("A rated", fund["A_RATED_DEBT"]),
             ("Cash and others", fund["CASH"] + fund["BIG"])]
    risk = [("Yield to maturity", pct(fund["YTM"])), ("Modified duration", ui.show(fund["MODIFIED_DURATION"])),
            ("Sovereign and AAA", pct(fund["SOV_RATED_DEBT"] + fund["AAA_RATED_DEBT"])),
            ("AA and A", pct(fund["AA_RATED_DEBT"] + fund["A_RATED_DEBT"]))]
else:
    parts = [("Large cap", fund["LARGE_CAP"]), ("Mid cap", fund["MID_CAP"]), ("Small cap", fund["SMALL_CAP"]),
             ("Gold", fund["GOLD_PCT"]), ("Foreign", fund["GLOBAL_EQUITY_PCT"]),
             ("Debt and cash", fund["DEBT_PCT"] + fund["CASH"])]
    risk = [("30-day return", pct(fund["30_DAY_RETURN"])), ("3-month return", pct(fund["3_MONTH_RETURN"])),
            ("6-month return", pct(fund["6_MONTH_RETURN"])), ("Volatility", pct(fund["VOLATILITY"])),
            ("Sharpe ratio", ui.show(fund["SHARPE"])), ("Sortino ratio", ui.show(fund["SORTINO"])),
            ("Alpha", ui.show(fund["ALPHA"])), ("Beta", ui.show(fund["BETA"])),
            ("R-squared", ui.show(fund["RSQUARED"])), ("Information ratio", ui.show(fund["INFO Ratio"])),
            ("Price to earnings", ui.show(fund["PRICE_TO_EARNINGS"])), ("Price to book", ui.show(fund["PRICE_TO_BOOK"]))]
mix = [(name, v, colour) for (name, v), colour in zip(parts, ui.MIX) if v > 0]
risk_title = "Quality and duration" if debt else "Risk and valuation"

launched = fund["LAUNCH DATE"]
known = pd.notna(launched) and launched.year > 1900
about = [("Fund manager", ui.show(fund["FUND MANAGER"])),
         ("Launched", f"{launched.day} {launched:%B %Y} ({fund['AGE']:g} year{'' if fund['AGE'] == 1 else 's'} ago)" if known else "–"),
         ("Exit load", ui.show(fund["EXIT_LOAD"]))]

group = funds[funds["SCHEME_CATEGORY"] == fund["SCHEME_CATEGORY"]]
who = fund["FUND MANAGER"]
managed = funds[funds["FUND MANAGER"] == who] if pd.notna(who) else funds.iloc[0:0]
manager_facts = [("Funds managed", len(managed)), ("Total managed", crore(managed["AUM"].sum())),
                 ("Average rating", stars(managed["FUND_RATING"].replace(0, float("nan")).mean()))]


def lower_first(label):
    return label if label == "Sharpe ratio" else label.lower()


def rank_line(by):
    rank = group[by].rank(ascending=False, method="dense").get(code)
    if pd.isna(rank):
        return f"No {lower_first(RANK_BY[by])} yet, so not ranked."
    return f"Ranked {int(rank)} of {len(group)} {fund['SCHEME_CATEGORY']} funds by {lower_first(RANK_BY[by])}."


def ranked_peers(by):
    values = group[by].replace(0, float("nan")) if by == "FUND_RATING" else group[by]
    order = values.sort_values(ascending=False, na_position="last").index
    return group.loc[[code, *order.drop(code)]]


def growth_tables(nav):
    """What a one-time and a monthly investment would be worth now."""
    once = get_lumpsum_inv_ret(nav.copy(), 10000)
    once.columns = ["Period", "Invested on", "Worth now", "Total return", "Yearly return"]
    tables = [("If you had invested ₹10,000 once", once)]
    if len(nav) > 60:
        sip = get_sip_inv_ret(nav.copy(), 1000)
        sip.columns = ["Period", "Started on", "Invested", "Worth now", "Total return", "Yearly return"]
        tables.append(("If you had invested ₹1,000 a month", sip))
    for _, df in tables:
        for c in ("Total return", "Yearly return"):
            df[c] = df[c].map(pct)
        df.iloc[:, 1] = df.iloc[:, 1].map(lambda d: f"{d.day} {d:%b %Y}")
    return tables


def pdf():
    by = st.session_state.get("rank_by") or "1_YEAR_RETURN"
    nav = nav_or_none(code)
    has_nav = nav is not None and len(nav) >= 30
    return build_pdf(
        name=fund["SCHEMES"], subtitle=f"{fund['SCHEME_TYPE']} · {fund['SCHEME_CATEGORY']} · {fund['FUND_HOUSE']}",
        headline=headline, mix=mix, aum=crore(fund["AUM"]), risk_title=risk_title, risk=risk, about=about,
        nav=nav if has_nav else None, tables=growth_tables(nav) if has_nav else [],
        category=fund["SCHEME_CATEGORY"], ranks=[rank_line(k) for k in RANK_BY], peers=ranked_peers(by), peers_by=lower_first(RANK_BY[by]),
        manager=ui.show(who) if pd.notna(who) else "Not listed", manager_facts=manager_facts,
        managed=managed.drop(code, errors="ignore").sort_values("AUM", ascending=False), as_of=fund["NAV DATE"])


pick, save = st.columns([3, 1], vertical_alignment="bottom")
pick.selectbox("Find a fund", funds.index, format_func=lambda c: funds.at[c, "SCHEMES"], key="fund", on_change=remember)
save.download_button("Download PDF", pdf, re.sub(r"\W+", "_", fund["SCHEMES"]).strip("_") + "_Fact_Sheet.pdf",
                     "application/pdf", icon=":material/download:", type="primary", width="stretch", on_click="ignore")

overview, returns, manager, peers = st.tabs(["Overview", "Returns", "Manager", "Peers"], on_change="rerun", key="fact_tab")

with overview:
    ui.kpis(headline)
    left, right = st.columns(2, gap="large")
    with left:
        ui.section("Asset mix")
        with ui.card("portfolio"):
            if mix:
                ui.doughnut(mix, "AUM", crore(fund["AUM"]))
            else:
                st.write("No holdings data for this fund.")
    with right:
        ui.section(risk_title)
        ui.kpis(risk)
        ui.section("About the fund")
        with ui.card("about"):
            for label, text in about:
                st.markdown(f"**{label}**  \n{text}")

with peers:
    by = st.segmented_control("Rank by", list(RANK_BY), format_func=RANK_BY.get, default="1_YEAR_RETURN", required=True, key="rank_by")
    st.markdown(f"**{rank_line(by)}**")
    PEER_STATS = [("1 yr", "1_YEAR_RETURN", pct), ("3 yr", "3_YEAR_RETURN", pct),
                  ("Sharpe", "SHARPE", ui.show), ("Rating", "FUND_RATING", stars), ("Size", "AUM", crore)]
    ui.fund_cards(ranked_peers(by), f"peers_{fund['SCHEME_CATEGORY']}".replace(" ", "_"), PEER_STATS, highlight=code)

with manager:
    ui.section(ui.show(who) if pd.notna(who) else "Manager not listed")
    if len(managed) > 1:
        ui.kpis(manager_facts)
        ui.fund_cards(managed.drop(code).sort_values("AUM", ascending=False), f"mgr_{code}", PEER_STATS)
    elif pd.notna(who):
        st.write(f"{who} manages no other funds.")

with returns:
    nav = nav_history(code) if returns.open else None
    if nav is not None:
        left, right = st.columns([2, 3], gap="large")
        with left:
            ui.section("Last 20 days")
            with ui.card("heat"):
                ui.heat_map((nav["Nav"].pct_change() * 100).tail(20))
        with right:
            ui.section("Rolling 1-year return")
            rolling = (nav["Nav"].pct_change(252) * 100).dropna()
            if len(rolling):
                fig = go.Figure(go.Scatter(x=list(rolling.index), y=rolling, mode="lines", hovertemplate="%{y:.2f}%",
                                           name="", line=dict(color=ui.SERIES[0], width=2)))
                ui.chart(fig, "% over the previous year", height=320)
            else:
                st.info("This fund is less than a year old.")
        for title, df in growth_tables(nav):
            ui.section(title)
            ui.table(df)
        st.caption(f"NAV history up to {nav.index[-1].day} {nav.index[-1]:%B %Y}.")

st.caption(f"Fund data as of {fund['NAV DATE']}.")
ui.page_end()
