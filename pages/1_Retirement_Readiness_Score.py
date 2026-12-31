import uuid

import pandas as pd
import streamlit as st

import ui
from core.retirement import assess
from shared_functions import display_amount, generate_pdf_report

FREQUENCIES = {0: "One time", 1: "Every year", **{n: f"Every {n} years" for n in range(2, 11)}}

ui.page_start("Retirement")
ui.hero("Retirement score", "Find out how long your savings could last, and what would close the gap.", "vacation.jpeg")


def money_input(label, value, step=100000, **kw):
    amount = st.number_input(label, min_value=0, value=value, step=step, **kw)
    st.caption(display_amount(amount))
    return amount


def extra_items(kind, rate_label, hint):
    """Add-as-you-go list of extra incomes or expenses. The plan starts next year, so ages do too."""
    ids = st.session_state.setdefault(f"{kind}_ids", [])
    items = []
    for n, i in enumerate(ids, start=1):
        with ui.card(f"{kind}_{i}"):
            desc = st.text_input("Description", key=f"{kind}_desc_{i}", placeholder=hint)
            amount = money_input("Amount (₹)", 0, 10000, key=f"{kind}_amt_{i}")
            every = st.selectbox("How often?", list(FREQUENCIES), format_func=FREQUENCIES.get, key=f"{kind}_freq_{i}")
            a, b = st.columns(2)
            start = a.number_input("At age" if every == 0 else "From age", age + 1, plan_till, age + 1, key=f"{kind}_from_{i}_{age}_{plan_till}")
            end = plan_till if every == 0 else b.number_input(
                "Until age", start, plan_till, plan_till, key=f"{kind}_to_{i}_{start}_{plan_till}")
            rate = st.number_input(rate_label, 0.0, 50.0, 0.0, 0.5, key=f"{kind}_rate_{i}")
            if st.button(f"Remove {kind} {n}", key=f"{kind}_del_{i}"):
                ids.remove(i)
                st.rerun()
        if amount:
            items.append({"desc": desc, "amount": amount, "every": every, "start": start, "end": end, "rate": rate})
    if st.button(f"Add {kind}", key=f"{kind}_add", icon=":material/add:"):
        ids.append(uuid.uuid4().hex[:8])
        st.rerun()
    return items


left, right = st.columns(2, gap="large")
with left:
    ui.section("About you")
    with ui.card("you"):
        name = st.text_input("Name", "John Doe")
        age = st.number_input("Current age", 18, 98, 40)
        retire_in = st.number_input("Years to retirement", 0, min(30, 99 - age), min(10, 99 - age))
        earliest = age + max(retire_in, 1)
        plan_till = st.number_input("Plan until age", earliest, 100, max(90, earliest))
        leave = money_input("Amount to leave behind (₹)", 0)
    ui.section("Your money")
    with ui.card("money"):
        income = money_input("Yearly income after tax (₹)", 1200000,
                             help="From your job or business. Add rent and other income below.")
        raise_pct = st.number_input("Yearly increase in income (%)", 0.0, 20.0, 4.0, 0.1)
        expense = money_input("Yearly expenses (₹)", 800000, help="Add irregular expenses below.")
        inflation = st.number_input("Inflation (% a year)", 0.0, 50.0, 4.0, 0.1,
                                    help="Applied to your expenses every year of the plan.")
        savings = money_input("Current savings (₹)", 7500000,
                              help="Deposits, funds, shares, jewellery, and property other than the home you live in.")
        rate = round(st.number_input("Expected return on savings (% a year)", 0.0, 50.0, 8.0, 0.1), 2)
    ui.section("Other income")
    incomes = extra_items("income", "Yearly increase (%)", "Rent, pension, maturity…")
    ui.section("Other expenses")
    expenses = extra_items("expense", "Yearly inflation (%)", "Travel, education, wedding…")

r = assess(age, retire_in, plan_till, income, raise_pct, expense, inflation, savings, rate, leave, incomes, expenses)


def report():
    frame = lambda items, col: pd.DataFrame(
        [{"Start_Age": e["start"], "End_Age": e["end"], "Desc": latin(e["desc"]), "Amount": e["amount"],
          "Frequency": e["every"], col: e["rate"]} for e in items])
    yearly = r["table"][["Expenses", "Savings"]].reset_index()
    yearly.columns = ["Age", "Expenses", "Networth"]
    yearly["Networth"] /= 100000
    return generate_pdf_report({
        "Name": latin(name), "Age": age, "RetAge": retire_in, "PlanAge": plan_till, "AnnInc": income, "AnnExp": expense,
        "AnnHikPct": raise_pct, "ExpCapAge": plan_till, "Corpus": savings, "TermCorp": leave, "Cagr": rate,
        "Inflation": inflation, "RetScore": r["score"], "FundShort": r["shortfall"], "SIPNeed": r["monthly_sip"],
        "OptXIRR": r["needed_return"]}, frame(expenses, "Inflation_Pct"), frame(incomes, "Increment_Pct"), yearly)


def latin(text):
    """The report's fonts only cover Latin letters."""
    return text.encode("latin-1", "replace").decode("latin-1")


with right:
    ui.section("Your score")
    if r["runs_short_at"] is None:
        message = f"Your savings are on track to last until age {plan_till}."
    else:
        message = f"Your savings could run short at age {r['runs_short_at']}. Your plan runs to age {plan_till}."
    rows = []
    if r["shortfall"] is not None and r["shortfall"] > 0:
        rows.append(("Extra savings needed today", display_amount(r["shortfall"])))
        if r["monthly_sip"] > 0:
            rows.append(("Or extra SIP until you retire", display_amount(r["monthly_sip"])))
    if "At needed return" in r["table"]:
        rows.append((f"Return needed to reach {plan_till}", f"{r['needed_return']}%"))
    ui.score_panel(r["score"], message, rows)
    if r["needed_return"] is None:
        st.info("We couldn't work out the shortfall for these numbers. Please check the amounts you entered.")
    else:
        st.download_button("Download report (PDF)", report, f"Retirement_Score_{latin(name)}.pdf", "application/pdf",
                           type="primary", on_click="ignore")
    ui.section("Savings by age")
    lines = r["table"].drop(columns=["Income", "Flag"])
    if r["needed_return"] == rate and "At needed return" in lines:
        lines = lines.drop(columns="At needed return")  # same as the savings line, so draw it once
    lines = lines.rename(columns={"Savings": f"Savings at {rate:g}%", "At needed return": f"Savings at {r['needed_return']}%"})
    ui.money_chart(lines[[c for c in lines if c != "Expenses"] + ["Expenses"]], "Age", 360)
    with st.expander("Year by year"):
        ui.year_table(r["table"][["Income", "Expenses", "Savings", "Flag"]])
        st.caption("In ₹ lakh. Savings are at the end of the year. Red: below zero. "
                   "Amber: less than next year's expenses. Green: enough for next year.")
    st.caption("Consult your Financial Advisor for specific guidance.")

ui.page_end()
