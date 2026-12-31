"""Retirement readiness maths. No Streamlit here."""
import pandas as pd
from scipy import optimize


def _occurrences(start, end, every):
    if start > end:
        return []
    return [start] + (list(range(start + every, end + 1, every)) if every > 0 else [])


def yearly_expenses(age, plan_till, expense, inflation, extras):
    out = {age: 0.0}
    for year in range(age + 1, plan_till + 1):
        if year > age + 1:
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


def yearly_income(age, plan_till, income, raise_pct, retire_age, extra_income):
    """Salary, raised every year until retirement, plus any other income."""
    out = {age: 0.0}
    for year in range(age + 1, plan_till + 1):
        earned = 0
        if year < retire_age:
            earned = income * (1 + raise_pct / 100) ** (year - age - 1)
        out[year] = float(earned + extra_income.get(year, 0))
    return out


def savings_path(rate, savings, incomes, expenses):
    """Savings at the end of each year. The first entry is today."""
    path = {}
    for i, (year, spend) in enumerate(expenses.items()):
        if i:
            savings = savings * (1 + rate / 100) + incomes[year] - spend
        path[year] = savings
    return path


def first_short_year(path, incomes, expenses):
    """First year whose opening savings plus income can't pay that year's expenses, or None."""
    years = list(expenses)
    for last, year in zip(years, years[1:]):
        if path[last] + incomes[year] < expenses[year]:
            return year
    return None


def savings_flags(path, expenses):
    """Red if the year ends below zero, Amber if with less than next year's expenses, else Green."""
    years = list(expenses)
    flags = {}
    for year, following in zip(years, years[1:] + [None]):  # the last year has no next year
        need = expenses[following] if following else 0
        flags[year] = "Red" if path[year] < 0 else "Amber" if path[year] < need else "Green"
    return flags


def assess(age, years_to_retire, plan_till, income, raise_pct, expense, inflation,
           savings, rate, leave_behind, extra_income=(), extra_expenses=()):
    retire_age = age + years_to_retire
    expenses = yearly_expenses(age, plan_till, expense, inflation, extra_expenses)
    extra = yearly_extra_income(extra_income)

    incomes = yearly_income(age, plan_till, income, raise_pct, retire_age, extra)

    def path(r, start=savings):
        return savings_path(r, start, incomes, expenses)

    main = path(rate)
    table = pd.DataFrame({"Income": incomes, "Expenses": expenses,
                          "Savings": {y: round(v, 0) for y, v in main.items()},
                          "Flag": savings_flags(main, expenses)})
    table.index.name = "Age"
    runs_short_at = first_short_year(main, incomes, expenses)
    last_paid = plan_till if runs_short_at is None else runs_short_at - 1  # last year fully paid for

    result = {
        "table": table,
        "runs_short_at": runs_short_at,
        "score": round(100 * (last_paid - age) / (plan_till - age), 2),
        "needed_return": None, "shortfall": None, "monthly_sip": -1,
    }
    try:
        end = lambda r, s: path(r, s)[plan_till] - leave_behind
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
