"""Retirement readiness maths. No Streamlit here."""
import pandas as pd
from scipy import optimize

INFLATION_STOPS_AT = 75  # expenses stop rising after this age


def _occurrences(start, end, every):
    if start > end:
        return []
    return [start] + (list(range(start + every, end + 1, every)) if every > 0 else [])


def yearly_expenses(age, plan_till, expense, inflation, extras):
    out = {age: 0.0}
    for year in range(age + 1, plan_till + 1):
        if age + 1 < year <= INFLATION_STOPS_AT:
            expense *= 1 + inflation / 100
        out[year] = float(expense if year == age + 1 else round(expense, 0))
    for e in extras:
        for year in _occurrences(e["start"], e["end"], e["every"]):
            out[year] += round((1 + e["rate"] / 100) ** (year - age) * e["amount"], 0)
    return out


def yearly_extra_income(extras):
    out = {}
    for e in extras:
        for year in _occurrences(e["start"], e["end"], e["every"]):
            out[year] = out.get(year, 0) + round((1 + e["rate"] / 100) ** (year - e["start"]) * e["amount"], 0)
    return out


def savings_path(rate, age, income, raise_pct, retire_age, savings, expenses, extra_income):
    # NOTE: as in the original, the raise is applied once (from year 2), not compounded.
    path = {}
    for year, spend in expenses.items():
        if year > age:
            earned = 0
            if year < retire_age:
                earned = income * (1 + raise_pct / 100) if year > age + 1 else income
            savings = savings * (1 + rate / 100) + earned + extra_income.get(year, 0) - spend
        path[year] = savings
    return path


def assess(age, years_to_retire, plan_till, income, raise_pct, expense, inflation,
           savings, rate, leave_behind, extra_income=(), extra_expenses=()):
    retire_age = age + years_to_retire
    expenses = yearly_expenses(age, plan_till, expense, inflation, extra_expenses)
    incomes = yearly_extra_income(extra_income)

    def path(r, start=savings, hike=raise_pct):
        return savings_path(r, age, income, hike, retire_age, start, expenses, incomes)

    table = pd.DataFrame({"Expenses": expenses, "Savings": {y: round(v, 0) for y, v in path(rate).items()}})
    table.index.name = "Age"
    short = table.index[table["Savings"] < table["Expenses"]]
    lasts_until = int(short[0]) if len(short) else plan_till

    result = {
        "table": table,
        "lasts_until": lasts_until,
        "score": round(100 * (lasts_until - age) / (plan_till - age), 2),
        "needed_return": None, "shortfall": None, "monthly_sip": -1,
    }
    try:
        # NOTE: as in the original, these two ignore the yearly raise.
        end = lambda r, s: path(r, s, 0)[plan_till] - leave_behind
        needed = round(optimize.newton(lambda r: end(r, savings), 25, tol=0.0000001), 2)
        shortfall = round(optimize.newton(lambda s: end(rate, s), savings, tol=0.0001), 0) - savings
    except (RuntimeError, OverflowError, ZeroDivisionError):
        return result
    result.update(needed_return=needed, shortfall=shortfall)
    if shortfall > 0 and years_to_retire > 0:
        r, months = rate / 1200, 12 * years_to_retire
        growth = (1 + r) ** months
        result["monthly_sip"] = shortfall * r * growth / (growth - 1) if r else shortfall / months
    if -10 < needed < 50:
        table["At needed return"] = {y: round(v, 0) for y, v in path(needed).items()}
    return result
