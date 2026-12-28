"""SIP, STP and SWP maths. No Streamlit here."""
import datetime as dt

import numpy as np
import pandas as pd
from scipy import optimize

# Trading days between transactions
STP_DAYS = {"Monthly": 21, "Fortnightly": 10, "Weekly": 5, "Daily": 1}
# NOTE: 126 trading days is about six months; a true quarter is 63.
SWP_DAYS = {"Monthly": 21, "Fortnightly": 10, "Quarterly": 126, "Annually": 252}
# Suggested withdrawal as a share of the corpus (6% a year)
SWP_SHARE = {"Monthly": 0.005, "Fortnightly": 0.0025, "Quarterly": 0.015, "Annually": 0.06}


def xirr(flows, terminal_value, guess=3):
    """flows: DataFrame with Tran_Value and Num_Days."""
    amounts = flows["Tran_Value"].to_numpy(float)
    years = flows["Num_Days"].to_numpy(float) / 365

    def gap(r):
        return float((amounts * (1 + r / 100) ** years).sum()) + terminal_value

    try:
        return round(optimize.newton(gap, guess), 2)
    except (RuntimeError, TypeError, OverflowError):
        pass
    try:  # slower search that always converges when an answer exists
        return round(optimize.brentq(gap, -95, 500), 2)
    except ValueError:
        return None


def financial_year(day):
    return day.year if day.month < 4 else day.year + 1


def sip_projection(sip, years, step_up, annual_return):
    value = invested = 0
    rows = []
    for i in range(years * 12):
        if i and i % 12 == 0:
            sip *= 1 + step_up / 100
        value = (value + sip) * (1 + annual_return / 100 / 12)
        invested += sip
        rows.append((i + 1, invested, value))
    return pd.DataFrame(rows, columns=["Month", "Invested", "Fund value"]).set_index("Month")


def sip_backtest(nav, sip, step_up, today=None):
    """nav: DataFrame indexed by date with a Nav column."""
    today = today or dt.date.today()
    units = invested = 0.0
    n = 0
    rows, flows = [], []
    for i, (day, price) in enumerate(nav["Nav"].items()):
        if i % 21 == 0:
            if n and n % 12 == 0:
                sip *= 1 + step_up / 100
            n += 1
            units += sip / price
            invested += sip
            flows.append((sip, (today - day).days))
        rows.append((day, invested, units * price))
    history = pd.DataFrame(rows, columns=["Date", "Invested", "Fund value"]).set_index("Date")
    value = history["Fund value"].iloc[-1]
    return {
        "history": history,
        "invested": invested,
        "value": value,
        "xirr": xirr(pd.DataFrame(flows, columns=["Tran_Value", "Num_Days"]), -value),
    }


def swp(nav, corpus, withdrawal, every, annual_increase, today=None):
    """Withdraw a fixed amount every N trading days. annual_increase is a fraction."""
    today = today or dt.date.today()
    rows = []
    done = 0
    for n, (day, price) in enumerate(nav["Nav"].items(), start=1):
        units_sold = paid = gains = flow = days = 0
        if n == 1:
            first_day, first_price = day, price
            units, value = corpus / price, corpus
            flow, days = -corpus, (today - day).days
        if n % every == 0:
            if withdrawal > value:
                units_sold, paid = units, round(units * price, 0)
            else:
                units_sold, paid = withdrawal / price, withdrawal
            units -= units_sold
            flow, days = paid, (today - day).days
            gains = units_sold * (price - first_price)
            done += 1
            if done % 12 == 0:
                withdrawal *= 1 + annual_increase
        if value > 0:
            value = round(units * price, 0)
            rows.append((day, paid, value, flow, days, gains, financial_year(day)))
    df = pd.DataFrame(
        rows, columns=["Date", "Withdrawn", "Balance", "Tran_Value", "Num_Days", "Gains", "FY"]
    ).set_index("Date")
    by_year = df.groupby("FY").agg(
        Opening=("Balance", "first"), Withdrawn=("Withdrawn", "sum"),
        Closing=("Balance", "last"), Gains=("Gains", "sum"),
    )
    return {
        "history": df,
        "by_year": by_year,
        "withdrawn": df["Withdrawn"].sum(),
        "gains": df["Gains"].sum(),
        "balance": df["Balance"].iloc[-1],
        "xirr": xirr(df[df["Tran_Value"] != 0], df["Balance"].iloc[-1]),
    }


def stp(source, target, amount, transfer, every, today=None):
    """Move money from a source fund to a target fund every N trading days."""
    today = today or dt.date.today()
    prices = pd.concat([source["Nav"].rename("src"), target["Nav"].rename("dst")], axis=1, join="inner")
    dst_units = 0
    rows = []
    for n, (day, src, dst) in enumerate(prices.itertuples()):
        out = gains = flow = days = 0
        if n == 0:
            src_units, first_price = amount / src, src
            flow, days = -amount, (today - day).days
        elif n % every == 0:
            if transfer > src_value:
                sold, out = src_units, round(src_units * src, 0)
            else:
                sold, out = transfer / src, transfer
            src_units -= sold
            dst_units += out / dst
            flow, days = out, (today - day).days
            gains = sold * (src - first_price)
        src_value, dst_value = round(src_units * src, 0), round(dst_units * dst, 0)
        rows.append((day, src_value, dst_value, src_value + dst_value, flow, days, gains))
    df = pd.DataFrame(
        rows, columns=["Date", "Source", "Target", "Total", "Tran_Value", "Num_Days", "Gains"]
    ).set_index("Date")
    start, end = df["Total"].iloc[0], df["Total"].iloc[-1]
    years = df["Num_Days"].iloc[0] / 365
    moved_in = df[df["Tran_Value"] > 0]
    return {
        "history": df,
        "value": end,
        "realised": df["Gains"].sum(),
        "unrealised": end - start - df["Gains"].sum(),
        "xirr": round(100 * ((end / start) ** (1 / years) - 1), 2),
        "source_xirr": xirr(df[df["Tran_Value"] != 0], df["Source"].iloc[-1]),
        "target_xirr": xirr(moved_in, -df["Target"].iloc[-1]) if len(moved_in) else None,
        # 15.87 = sqrt(252), daily to annual volatility
        "volatility": round(df["Total"].pct_change().dropna().std() * 15.87 * 100, 2),
    }
