"""Goal-planning maths. No Streamlit here, so it can be tested or reused elsewhere."""
from scipy import optimize


def sip_shortfall(sip, rate, months, target, corpus):
    total = corpus * (1 + rate / 100) ** (months / 12)
    for m in range(months):
        total += sip * (1 + rate / 1200) ** (months - m)
    return total - target


def plan_goal(cost_today, years, corpus, rate, inflation):
    """Return the future cost, one-time investment and monthly SIP for a goal."""
    target = cost_today * (1 + inflation / 100) ** years
    lump_sum = target / (1 + rate / 100) ** years - corpus
    sip = optimize.newton(
        sip_shortfall, 0, tol=0.0000001, args=(rate, 12 * years, target, corpus)
    )
    return {"target": target, "lump_sum": lump_sum, "sip": round(sip, 2)}


def suggest_allocation(risk_matrix, years, rate):
    """Look up the suggested allocation, e.g. 'Debt - 80%, Equity - 20%'."""
    years = min(max(years, 1), 7)
    rate = max(rate, 5)
    match = risk_matrix[
        (risk_matrix["Years_Left"] == years)
        & (risk_matrix["Expected_Return"] == round(rate))
    ]
    return "Equity - 100%" if match.empty else match.iloc[0]["Asset_Allocation"]


def parse_allocation(text):
    """'Debt - 80%, Equity - 20%' -> {'Debt': 80, 'Equity': 20}"""
    parts = (p.split("-") for p in text.split(","))
    return {name.strip(): int(pct.strip().rstrip("%")) for name, pct in parts}
