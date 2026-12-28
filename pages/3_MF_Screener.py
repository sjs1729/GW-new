import plotly.express as px
import streamlit as st

import ui
from core.funds import load_funds

LABELS = {
    "30_DAY_RETURN": "30-day return %", "3_MONTH_RETURN": "3-month return %", "6_MONTH_RETURN": "6-month return %",
    **{f"{n}_YEAR_RETURN": f"{n}-year return %" for n in (1, 2, 3, 5, 7, 10, 15, 20, 25)},
    "SINCE_INCEPTION_RETURN": "Return since launch %", "AUM": "Fund size (₹ crore)", "EXPENSE": "Expense ratio %",
    "FUND_RATING": "Rating", "AGE": "Fund age (years)", "VOLATILITY": "Volatility %", "SHARPE": "Sharpe ratio",
    "SORTINO": "Sortino ratio", "INFO Ratio": "Information ratio", "ALPHA": "Alpha", "BETA": "Beta",
    "RSQUARED": "R-squared", "PRICE_TO_EARNINGS": "Price to earnings", "PRICE_TO_BOOK": "Price to book",
    "YTM": "Yield to maturity %", "AVG_MATURITY": "Average maturity (years)", "MODIFIED_DURATION": "Modified duration",
    "LARGE_CAP": "Large cap %", "MID_CAP": "Mid cap %", "SMALL_CAP": "Small cap %", "EQUITY_PCT": "Equity %",
    "DEBT_PCT": "Debt %", "GOLD_PCT": "Gold %", "GLOBAL_EQUITY_PCT": "Global equity %", "OTHER_PCT": "Other assets %",
    "SOV_RATED_DEBT": "Sovereign debt %", "AAA_RATED_DEBT": "AAA debt %", "AA_RATED_DEBT": "AA debt %",
    "A_RATED_DEBT": "A debt %", "BIG": "Other debt %", "CASH": "Cash %",
}
CONDITIONS = {
    "At least": "ge", "More than": "gt", "At most": "le", "Less than": "lt", "Equal to": "eq", "Not equal to": "ne",
}
RETURNS = ["1_YEAR_RETURN", "3_MONTH_RETURN", "6_MONTH_RETURN", "2_YEAR_RETURN", "3_YEAR_RETURN", "5_YEAR_RETURN",
           "7_YEAR_RETURN", "10_YEAR_RETURN", "15_YEAR_RETURN", "20_YEAR_RETURN", "25_YEAR_RETURN",
           "SINCE_INCEPTION_RETURN"]
label = lambda c: LABELS.get(c, c)

ui.page_start("Screener")
ui.hero("Fund screener", "Narrow down mutual funds by house, category, rating and performance.")

everything = load_funds()

ui.section("Filter funds")
with ui.card("filters"):
    kind = st.segmented_control("Fund type", ["Equity and other", "Debt"], default="Equity and other", required=True)
    funds = everything[(everything["SCHEME_TYPE"] == "Debt") == (kind == "Debt")]

    def narrow(where, title, column):
        """A multi-select whose choices shrink as earlier filters are applied. Empty means all."""
        chosen = where.multiselect(title, sorted(funds[column].dropna().unique()), placeholder="All", key=f"f_{column}_{kind}")
        return funds[funds[column].isin(chosen)] if chosen else funds

    a, b, c = st.columns(3)
    funds = narrow(a, "Fund house", "FUND_HOUSE")
    funds = narrow(b, "Category", "SCHEME_CATEGORY")
    funds = narrow(c, "Fund manager", "FUND MANAGER")

    stars = st.pills("Rating", [5, 4, 3, 2, 1, 0], selection_mode="multi",
                     format_func=lambda n: f"{n} star" if n else "Unrated", help="Leave empty to include every rating.")
    if stars:
        funds = funds[funds["FUND_RATING"].fillna(0).isin(stars)]

    usable = [c for c in LABELS if funds[c].notna().any()]
    for n in (1, 2):
        # one row per condition, so the three parts stay together on a phone
        active = st.session_state.get(f"c{n}")
        field, *rest = st.columns([4, 3, 3]) if active else [st.container()]
        column = field.selectbox(f"Condition {n}", usable, index=None, format_func=label, placeholder="None", key=f"c{n}")
        if column and rest and len(funds):
            test, limit = rest
            how = test.selectbox("Is", list(CONDITIONS), key=f"op{n}")
            value = limit.number_input("Value", value=round(float(funds[column].median()), 2), key=f"v{n}_{column}")
            funds = funds[getattr(funds[column], CONDITIONS[how])(value)]

picked = [st.session_state[f"c{n}"] for n in (1, 2) if st.session_state.get(f"c{n}")]

if funds.empty:
    st.info("No funds match these filters. Remove one to see more.")
    ui.page_end()
    st.stop()

ui.section(f"{len(funds):,} fund{'s' if len(funds) != 1 else ''} found")

with ui.card("chart"):
    picture = st.container()
    with st.container(key="gw_chart_settings"):
        x = st.selectbox("Across", ["VOLATILITY", "PRICE_TO_BOOK", "PRICE_TO_EARNINGS"], format_func=label)
        y = st.selectbox("Up", RETURNS, format_func=label)
        shade = st.selectbox("Colour", ["SHARPE", "SORTINO", "INFO Ratio", "EXPENSE"], format_func=label)
        size = st.selectbox("Bubble size", ["AUM", "AGE"], format_func=label)
    dots = funds[(funds[x] > 0) & (funds[x] < 90)].dropna(subset=[y, size])
    with picture:
        if dots.empty:
            st.info("These funds don't have the data for this chart. Try a shorter return period.")
        else:
            fig = px.scatter(dots, x=x, y=y, color=shade, size=size, size_max=25, hover_name="SCHEMES", labels=LABELS,
                             color_continuous_scale="viridis")
            fig.add_vline(x=(dots[x].min() + dots[x].max()) / 2, line_dash="dash", line_color="#8FA398")
            fig.add_hline(y=(dots[y].min() + dots[y].max()) / 2, line_dash="dash", line_color="#8FA398")
            fig.update_layout(coloraxis_colorbar=dict(orientation="h", y=-0.42, thickness=12, title_side="bottom", xpad=0))
            ui.chart(fig, label(y), label(x), 520)
            st.caption(f"{len(dots):,} of {len(funds):,} funds have the data shown here. Tap or hover over a bubble to see "
                       "the fund. The dashed lines mark the middle of each range.")

listing, table = st.tabs(["List", "Full table"], on_change="rerun", key="view")

with listing:
    a, b = st.columns(2)
    order = a.selectbox("Sort by", [c for c in LABELS if c in usable], index=usable.index("1_YEAR_RETURN") if "1_YEAR_RETURN" in usable else 0,
                        format_func=label)
    direction = b.segmented_control("Order", ["Highest first", "Lowest first"], default="Highest first", required=True)
    ranked = funds.sort_values(order, ascending=direction == "Lowest first", na_position="last")
    shown = list(dict.fromkeys([order, *picked, "1_YEAR_RETURN", "3_YEAR_RETURN", "FUND_RATING"]))[:4]
    ui.fund_cards(ranked, "screener", [
        (label(c).removesuffix(" %"), c,
         (lambda v: f"{v:g} star" if v and v == v else "–") if c == "FUND_RATING" else
         (lambda v, s="%" if label(c).endswith("%") else "": ui.show(v, s))) for c in shown])

with table:
    base = ["SCHEMES", "SCHEME_CATEGORY", "FUND_HOUSE", *picked, "1_YEAR_RETURN", "3_YEAR_RETURN", "VOLATILITY", "SHARPE", "EXPENSE", "AUM"]
    base = list(dict.fromkeys(base))
    extra = st.multiselect("Add columns", [c for c in LABELS if c not in base], format_func=label, placeholder="Choose columns")
    view = funds[base + extra].sort_values(picked or "1_YEAR_RETURN", ascending=bool(picked))
    names = {"SCHEMES": "Fund", "SCHEME_CATEGORY": "Category", "FUND_HOUSE": "Fund house", **LABELS}
    st.dataframe(view, hide_index=True, height=520, column_config={
        c: st.column_config.Column(names[c], pinned=False, width="medium" if c == "SCHEMES" else None) for c in view})

st.caption(f"Market data as of {everything['NAV DATE'].mode()[0]}.")
ui.page_end()
