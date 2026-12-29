import datetime as dt
import re
from functools import partial

import pandas as pd
import streamlit as st

import ui
from core import calculators as calc
from core.funds import load_funds, nav_history
from core.plan_pdf import sip_pdf, stp_pdf, swp_pdf
from shared_functions import display_amount

STP_SOURCE_CATEGORIES = ["Equity Savings", "Balanced Advantage", "Arbitrage", "Conservative"]

ui.page_start("Calculators")
ui.hero("Calculators", "Plan regular investments, transfers and withdrawals, and test them on real fund history.")

funds = load_funds()
today = dt.date.today()


def money_input(label, value, step, key, minimum=0, help=None):
    amount = st.number_input(label, min_value=minimum, value=value, step=step, key=key, help=help)
    st.caption(display_amount(amount))
    return amount


def dates(key, start):
    a, b = st.columns(2)
    begin = a.date_input("Start date", start, min_value=dt.date(1990, 1, 1), max_value=today, key=f"{key}_start")
    end = b.date_input("End date", today, min_value=begin, max_value=today, key=f"{key}_end")
    return begin, end


def pick_fund(label, choices, key):
    return st.selectbox(label, choices.index, format_func=lambda c: funds.at[c, "SCHEMES"], key=key)


def launched_before(day):
    return funds[funds["LAUNCH DATE"] < pd.Timestamp(day) - pd.Timedelta(days=1)]


def save_plan(kind, build, *args):
    """Name box and PDF button. The figures are fixed now, because the PDF is only built when clicked."""
    with ui.card(f"save_{kind}"):
        a, b = st.columns(2, vertical_alignment="bottom")
        name = a.text_input("Name on the PDF (optional)", key=f"{kind}_name", max_chars=60, placeholder="Client name")
        file = "_".join(filter(None, [kind.upper(), "Plan", re.sub(r"\W+", "_", name).strip("_")]))
        b.download_button("Download plan (PDF)", partial(build, name, *args), f"{file}.pdf", "application/pdf",
                          icon=":material/download:", type="primary", width="stretch", on_click="ignore", key=f"{kind}_pdf")


sip_tab, stp_tab, swp_tab = st.tabs(["SIP", "STP", "SWP"], on_change="rerun", key="calculator")

with sip_tab:
    left, right = st.columns(2, gap="large")
    with left:
        ui.section("Your SIP")
        with ui.card("sip"):
            sip = money_input("Monthly SIP (₹)", 1000, 1000, "sip_amt")
            years = st.number_input("Investment period (years)", 1, 50, 10)
            step_up = st.number_input("Yearly increase in SIP (%)", 0.0, 50.0, 0.0, 0.5)
            expected = st.number_input("Expected return (% a year)", 0.0, 20.0, 8.0, 0.5)
    plan = calc.sip_projection(sip, years, step_up, expected)
    invested, value = plan.iloc[-1]
    with right:
        ui.section("What it could become")
        ui.result_panel(f"Value after {years} year{'s' if years > 1 else ''}", display_amount(value), [
            ("You invest", display_amount(invested)), ("Growth", display_amount(value - invested))])
        ui.money_chart(plan, "Months", 300)

    test = None
    if st.toggle("Test this SIP on a real fund", key="sip_test"):
        left, right = st.columns(2, gap="large")
        with left:
            ui.section("Choose a fund")
            with ui.card("sip_test"):
                begin, end = dates("sip", dt.date(2018, 1, 1))
                code = pick_fund("Fund", launched_before(begin), "sip_fund")
        with right:
            ui.section("What would have happened")
            nav = nav_history(code, begin, end) if code and sip_tab.open and sip else None
            if nav is not None:
                r = calc.sip_backtest(nav, sip, step_up, end)
                ui.result_panel("Value at the end", display_amount(r["value"]), [
                    ("Invested", display_amount(r["invested"])),
                    ("Gain", display_amount(r["value"] - r["invested"])),
                    ("Yearly return (XIRR)", ui.show(r["xirr"], "%"))])
                ui.money_chart(r["history"], height=300)
                test = {**r, "fund": funds.at[code, "SCHEMES"], "begin": begin, "end": end}
    if sip:
        save_plan("sip", sip_pdf, sip, years, step_up, expected, plan, test)

with stp_tab:
    left, right = st.columns(2, gap="large")
    with left:
        ui.section("Your transfer plan")
        with ui.card("stp"):
            amount = money_input("Amount to invest (₹)", 1000000, 100000, "stp_total", 1000)
            how_often = st.selectbox("Transfer frequency", list(calc.STP_DAYS), key="stp_freq")
            every = calc.STP_DAYS[how_often]
            suggested = max(int(amount / 12 / int(21 / every) / 1000) * 1000, 1000)
            transfer = money_input("Amount per transfer (₹)", suggested, 1000, f"stp_out_{amount}_{every}", 1000,
                                   "Suggested so that the full amount moves in about a year.")
            begin, end = dates("stp", dt.date(2017, 1, 1))
            old_enough = launched_before(begin)
            sources = old_enough[(old_enough["SCHEME_TYPE"] == "Debt")
                                 | old_enough["SCHEME_CATEGORY"].isin(STP_SOURCE_CATEGORIES)]
            source = pick_fund("Move from", sources, "stp_from")
            target = None
            if source:
                same_house = old_enough[old_enough["FUND_HOUSE"] == funds.at[source, "FUND_HOUSE"]].drop(source)
                target = pick_fund("Move to (same fund house)", same_house, f"stp_to_{source}")
    with right:
        ui.section("What would have happened")
        if stp_tab.open and source and target:
            src = nav_history(source, begin, end)
            dst = nav_history(target, begin, end) if src is not None else None
            if dst is not None:
                r = calc.stp(src, dst, amount, transfer, every, end)
                ui.result_panel("Value at the end", display_amount(r["value"]), [
                    ("Invested", display_amount(amount)),
                    ("Yearly return (XIRR)", ui.show(r["xirr"], "%")),
                    ("Yearly volatility", ui.show(r["volatility"], "%")),
                    ("Realised gains", display_amount(r["realised"])),
                    ("Unrealised gains", display_amount(r["unrealised"]))])
                ui.money_chart(r["history"][["Total", "Source", "Target"]], height=360)
                st.caption(f"Source fund {ui.show(r['source_xirr'], '%')} a year, "
                           f"target fund {ui.show(r['target_xirr'], '%')} a year.")
                save_plan("stp", stp_pdf, amount, transfer, how_often, begin, end, funds.at[source, "SCHEMES"],
                          funds.at[target, "SCHEMES"], r)
        elif not (source and target):
            st.info("No matching funds for this start date. Try a later one.")

with swp_tab:
    left, right = st.columns(2, gap="large")
    with left:
        ui.section("Your withdrawal plan")
        with ui.card("swp"):
            corpus = money_input("Starting amount (₹)", 10000000, 100000, "swp_total", 1000)
            how_often = st.selectbox("Withdrawal frequency", list(calc.SWP_DAYS), key="swp_freq")
            suggested = max(100 * int(calc.SWP_SHARE[how_often] * corpus / 100), 1000)
            withdrawal = money_input("Amount per withdrawal (₹)", suggested, 1000, f"swp_out_{corpus}_{how_often}", 1000,
                                     "About 0.5% a month (6% a year) is recommended.")
            increase = st.number_input("Yearly increase in withdrawal (%)", 0.0, 50.0, 0.0, 0.5)
            begin, end = dates("swp", dt.date(2017, 1, 1))
            code = pick_fund("Fund", launched_before(begin), "swp_fund")
    with right:
        ui.section("What would have happened")
        r = None
        if swp_tab.open and code:
            nav = nav_history(code, begin, end)
            if nav is not None:
                r = calc.swp(nav, corpus, withdrawal, calc.SWP_DAYS[how_often], increase / 100, end)
                ui.result_panel("Balance at the end", display_amount(r["balance"]), [
                    ("Total withdrawn", display_amount(r["withdrawn"])),
                    ("Capital gains", display_amount(r["gains"])),
                    ("Yearly return (XIRR)", ui.show(r["xirr"], "%"))])
                ui.money_chart(r["history"][["Balance"]], height=300)
                save_plan("swp", swp_pdf, corpus, withdrawal, how_often, increase, begin, end, funds.at[code, "SCHEMES"], r)
    if r:
        ui.section("Year by year")
        rows = [(f"FY{y}", *(display_amount(v) for v in row)) for y, row in
                zip(r["by_year"].index, r["by_year"].itertuples(index=False))]
        rows.append(("Total", "", display_amount(r["withdrawn"]), display_amount(r["balance"]), display_amount(r["gains"])))
        ui.table(pd.DataFrame(rows, columns=["Year", "Opening balance", "Withdrawn", "Closing balance", "Capital gains"]), total=True)
        st.caption("FY2024 means April 2023 to March 2024.")

ui.page_end()
