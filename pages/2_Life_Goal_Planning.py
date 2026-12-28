import pandas as pd
import streamlit as st

import ui
from core.goals import parse_allocation, plan_goal, suggest_allocation
from shared_functions import display_amount

# option -> (banner title, photo)
GOALS = {
    "Marriage": ("Marriage", "marriage.jpeg"),
    "Higher Education": ("Higher education", "highereducation.jpeg"),
    "Vacation": ("Vacation", "vacation.jpeg"),
    "Buying a Dream Car": ("Dream car", "dreamcar.jpeg"),
    "Buying Dream Home": ("Dream home", "dreamhome.jpeg"),
    "Miscellaneous Goal": ("Your goal", "goal.jpeg"),
}


@st.cache_data
def load_risk_matrix():
    return pd.read_csv("Risk_Profile_Matrix.csv")


ui.page_start("Goals")

goal = st.session_state.get("goal") or "Higher Education"
title, photo = GOALS[goal]
ui.hero(title, "See how much to invest, monthly or at once, to reach your goal on time.", photo)

st.pills("Choose a goal", list(GOALS), default="Higher Education", key="goal",
         format_func=lambda g: GOALS[g][0] if g != "Miscellaneous Goal" else "Something else",
         required=True)

inputs, results = st.columns([1, 1], gap="large")

with inputs:
    ui.section("Your goal")
    with ui.card("inputs"):
        cost = st.number_input("Cost in today's price (₹)", min_value=10000, value=100000, step=10000)
        st.caption(display_amount(cost))
        years = st.slider("Years to goal", 1, 30, 3)
        corpus = st.number_input("Already saved (₹)", min_value=0, max_value=cost, value=0, step=10000)
        st.caption(display_amount(corpus))
        rate = round(st.number_input("Expected return (% a year)", 0.0, 100.0, 7.0, 0.1), 2)
        inflation = st.number_input("Inflation (% a year)", 0.0, 100.0, 4.0, 0.1)

plan = plan_goal(cost, years, corpus, rate, inflation)
allocation = parse_allocation(suggest_allocation(load_risk_matrix(), years, rate))

with results:
    ui.section("Your plan")
    ui.result_panel(
        "Invest every month",
        display_amount(max(plan["sip"], 0)),
        [
            ("Or invest once, today", display_amount(max(plan["lump_sum"], 0))),
            (f"Cost in {years} year{'s' if years > 1 else ''}", display_amount(plan["target"])),
        ],
        allocation,
    )
    if plan["sip"] <= 0:
        st.success("Your savings already cover this goal at the return you entered.")
    st.caption(
        "Consult your Financial Advisor for specific guidance. For MF investment, you can also "
        "email [helpdesk@gro-wealth.in](mailto:helpdesk@gro-wealth.in)."
    )

ui.page_end()
