"""Fund list and NAV history."""
import datetime as dt

import pandas as pd
import requests
import streamlit as st

from shared_functions import get_mf_perf


@st.cache_data
def load_funds():
    df = get_mf_perf()
    df = df[~df.index.duplicated()].copy()  # one AMFI code appears twice in the mapping
    df.index = df.index.astype(int)
    df["AGE"] = (df["AGE"] / 365).round(2)
    # new funds carry zeros here, meaning "not measured yet"
    df.loc[df["VOLATILITY"] == 0, ["VOLATILITY", "SHARPE", "SORTINO", "ALPHA", "BETA"]] = float("nan")
    return df


@st.cache_data(ttl="6h", show_spinner="Getting NAV history…")
def _fetch_nav(code):
    response = requests.get(f"https://api.mfapi.in/mf/{code}", timeout=30)
    response.raise_for_status()
    rows = [(dt.datetime.strptime(r["date"], "%d-%m-%Y").date(), float(r["nav"])) for r in response.json()["data"]]
    nav = pd.DataFrame(rows, columns=["Date", "Nav"])
    nav = nav[nav["Nav"] > 0].drop_duplicates("Date").set_index("Date").sort_index()
    if nav.empty:
        raise ValueError("no NAV rows")
    return nav


def nav_or_none(code):
    """NAV history without any on-screen message, for the PDF."""
    try:
        return _fetch_nav(code)
    except (requests.RequestException, KeyError, ValueError):
        return None


def nav_history(code, start=None, end=None):
    """NAV history, or None after telling the visitor why there is none."""
    try:
        nav = _fetch_nav(code)
    except (requests.RequestException, KeyError, ValueError):
        st.info("NAV history isn't available right now. Please try again in a few minutes.")
        return None
    if start:
        nav = nav[nav.index >= start]
    if end:
        nav = nav[nav.index <= end]
    if len(nav) < 30:
        st.info("There isn't enough NAV history for these dates. Try an earlier start date or another fund.")
        return None
    return nav
