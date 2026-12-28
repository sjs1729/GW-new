import pandas as pd
import streamlit as st

import plotly.graph_objects as go

import ui
from core.funds import load_funds, nav_history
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

st.selectbox("Find a fund", funds.index, format_func=lambda c: funds.at[c, "SCHEMES"], key="fund", on_change=remember)

overview, returns, manager, peers = st.tabs(["Overview", "Returns", "Manager", "Peers"], on_change="rerun", key="fact_tab")

with overview:
    ui.kpis([("1-year return", pct(fund["1_YEAR_RETURN"])), ("3-year return", pct(fund["3_YEAR_RETURN"])),
             ("5-year return", pct(fund["5_YEAR_RETURN"])), ("Rating", stars(fund["FUND_RATING"])),
             ("Fund size", crore(fund["AUM"])), ("Expense ratio", pct(fund["EXPENSE"]))])
    debt = fund["SCHEME_TYPE"] == "Debt"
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
    left, right = st.columns(2, gap="large")
    with left:
        ui.section("Portfolio")
        with ui.card("portfolio"):
            held = [(k, v) for k, v in parts if v > 0]
            if held:
                ui.shares(held)
            else:
                st.write("No holdings data for this fund.")
        ui.section("About the fund")
        with ui.card("about"):
            launched = fund["LAUNCH DATE"]
            known = pd.notna(launched) and launched.year > 1900
            st.markdown(f"**Fund manager**  \n{ui.show(fund['FUND MANAGER'])}")
            st.markdown(f"**Launched**  \n" + (f"{launched.day} {launched:%B %Y} ({fund['AGE']:g} year{'' if fund['AGE'] == 1 else 's'} ago)" if known else "–"))
            st.markdown(f"**Exit load**  \n{ui.show(fund['EXIT_LOAD'])}")
    with right:
        ui.section("Quality and duration" if debt else "Risk and valuation")
        ui.kpis(risk)

with peers:
    group = funds[funds["SCHEME_CATEGORY"] == fund["SCHEME_CATEGORY"]]
    by = st.segmented_control("Rank by", list(RANK_BY), format_func=RANK_BY.get, default="1_YEAR_RETURN", required=True)
    values = group[by].replace(0, float("nan")) if by == "FUND_RATING" else group[by]
    rank = group[by].rank(ascending=False, method="dense").get(code)
    if pd.notna(rank):
        st.markdown(f"**Ranked {int(rank)} of {len(group)}** {fund['SCHEME_CATEGORY']} funds by {RANK_BY[by].lower()}.")
    else:
        st.markdown(f"This fund has no {RANK_BY[by].lower()} yet, so it isn't ranked.")
    order = values.sort_values(ascending=False, na_position="last").index
    PEER_STATS = [("1 yr", "1_YEAR_RETURN", pct), ("3 yr", "3_YEAR_RETURN", pct),
                  ("Sharpe", "SHARPE", ui.show), ("Rating", "FUND_RATING", stars), ("Size", "AUM", crore)]
    ui.fund_cards(group.loc[[code, *order.drop(code)]], f"peers_{fund['SCHEME_CATEGORY']}".replace(" ", "_"), PEER_STATS, highlight=code)

with manager:
    who = fund["FUND MANAGER"]
    managed = funds[funds["FUND MANAGER"] == who] if pd.notna(who) else funds.iloc[0:0]
    ui.section(ui.show(who) if pd.notna(who) else "Manager not listed")
    if len(managed) > 1:
        rated = managed["FUND_RATING"].replace(0, float("nan")).mean()
        ui.kpis([("Funds managed", len(managed)), ("Total managed", crore(managed["AUM"].sum())), ("Average rating", stars(rated))])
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
        ui.section("If you had invested ₹10,000 once")
        once = get_lumpsum_inv_ret(nav.copy(), 10000)
        once.columns = ["Period", "Invested on", "Worth now", "Total return", "Yearly return"]
        for c in ("Total return", "Yearly return"):
            once[c] = once[c].map(pct)
        once["Invested on"] = once["Invested on"].map(lambda d: f"{d.day} {d:%b %Y}")
        ui.table(once)
        if len(nav) > 60:
            ui.section("If you had invested ₹1,000 a month")
            sip = get_sip_inv_ret(nav.copy(), 1000)
            sip.columns = ["Period", "Started on", "Invested", "Worth now", "Total return", "Yearly return"]
            for c in ("Total return", "Yearly return"):
                sip[c] = sip[c].map(pct)
            sip["Started on"] = sip["Started on"].map(lambda d: f"{d.day} {d:%b %Y}")
            ui.table(sip)
        st.caption(f"NAV history up to {nav.index[-1].day} {nav.index[-1]:%B %Y}.")

st.caption(f"Fund data as of {fund['NAV DATE']}.")
ui.page_end()
