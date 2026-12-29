"""One-page PDF dashboards (A4) for the SIP, STP and SWP calculators."""
import datetime as dt

import pandas as pd

import ui
from core.calculators import financial_year
from core.pdf_parts import (GAP, GREY, GREEN, HALF, INK, LEFT, SOFT, WIDTH, Sheet, doughnut, facts_grid, footer, header,
                            line_chart, rgb, table)
from shared_functions import display_amount as money

BLUE, ORANGE, PALE = "#2F6DB5", "#C7661A", "#B9C9BF"
SIDE = 62
MAIN = WIDTH - SIDE - GAP
MX = LEFT + SIDE + GAP
PAST = "Based on past NAVs; future returns will differ."


def day(d):
    return f"{d.day} {d:%b %Y}"


def start(title, name):
    p = Sheet()
    p.set_title(title)
    p.set_author("GroWealth Investments")
    prepared = f"Prepared for {name.strip()}  ·  " if name.strip() else ""
    header(p, title, prepared + f"{dt.date.today().day} {dt.date.today():%B %Y}")
    return p


def headline(p, y, label, value, tiles):
    """Dark band: one big result, then up to four supporting figures."""
    p.box(LEFT, y, WIDTH, 25, INK, None, 3)
    p.put(LEFT + 6, y + 4.5, label, 8.5, "", PALE, 66)
    p.put(LEFT + 6, y + 9.5, value, 25, "BI", "#C9F04D", 68, family="head")
    cell = (WIDTH - 78) / len(tiles)
    for i, (k, v) in enumerate(tiles):
        x = LEFT + 78 + i * cell
        p.set_draw_color(*rgb("#2B4A3D"))
        p.line(x - 3, y + 5, x - 3, y + 20)
        p.put(x, y + 7, k, 7.5, "", PALE, cell - 4)
        p.put(x, y + 11.5, v, 13, "B", "#FFFFFF", cell - 4, family="head")


def scaled(df):
    """Rupee columns in lakh or crore, with the unit's name."""
    top = float(df.abs().max().max())
    unit, div = ("₹ crore", 1e7) if top >= 1e7 else ("₹ lakh", 1e5) if top >= 1e5 else ("₹", 1)
    return df / div, unit


def split(*items):
    """Rupee amounts as percentages of their total, for the doughnut."""
    total = sum(v for _, v, _ in items)
    return [(k, 100 * v / total, c) for k, v, c in items if v > 0] if total > 0 else []


def money_lines(p, x, y, w, h, df, colours):
    lines, unit = scaled(df)
    line_chart(p, x, y, w, h, lines, colours, unit=unit, key=True)


def fund_card(p, x, y, w, label, name):
    p.box(x, y, w, 11)
    p.put(x + 2.5, y + 1.8, label, 7, "", GREY)
    size = 9
    p.set_font("text", "B", size)
    while p.get_string_width(name) > w - 5 and size > 6.5:
        size -= 0.25
        p.set_font("text", "B", size)
    p.put(x + 2.5, y + 5.4, name, size, "B", width=w - 5)


def table_in(p, y, bottom, widths, head, rows, total=True):
    """Full-width table with rows sized to the space left."""
    row_h = min(5.6, (bottom - y) / (len(rows) + 1))
    table(p, LEFT, y, widths, head, rows, row_h, len(rows) - 1 if total else None)


def recent_years(df, most, how):
    """Keep the latest years; roll older ones into a single first row."""
    labels = [f"FY{y}" for y in df.index]
    if len(df) <= most:
        return labels, df
    cut = len(df) - most + 1
    old = df.iloc[:cut]
    pick = {"sum": lambda c: old[c].sum(), "first": lambda c: old[c].iloc[0], "last": lambda c: old[c].iloc[-1]}
    first = pd.DataFrame([{c: pick[how[c]](c) for c in df.columns}])
    return [f"Up to FY{df.index[cut - 1]}", *labels[cut:]], pd.concat([first, df.iloc[cut:]])


def sip_pdf(name, sip, years, step_up, expected, plan, test=None):
    """test: None, or the backtest result plus fund, begin and end."""
    invested, value = plan.iloc[-1]
    p = start("SIP plan", name)
    plural = "s" if years > 1 else ""
    headline(p, 34, f"Projected value after {years} year{plural}", money(value), [
        ("You invest", money(invested)), ("Growth", money(value - invested)),
        ("Value / invested", f"{value / invested:.2f}x" if invested else "–")])
    p.title_bar(LEFT, 64, "Your plan")
    facts_grid(p, LEFT, 70, WIDTH, [("Monthly SIP", money(sip)), ("Period", f"{years} year{plural}"),
                                    ("Yearly increase in SIP", f"{step_up:g}%"), ("Expected return", f"{expected:g}% a year")], 4, 12)
    p.title_bar(LEFT, 87, "What makes up the value")
    doughnut(p, LEFT, 93, SIDE, 56, split(("You invest", invested, BLUE), ("Growth", value - invested, GREEN)), "Value", money(value))
    p.title_bar(MX, 87, "How it could grow")
    money_lines(p, MX, 93, MAIN, 56, plan, [BLUE, GREEN])

    # year by year, in two halves side by side
    p.title_bar(LEFT, 154, "Year by year")
    ends = plan.iloc[11::12]
    rows = [[f"Year {i}", money(sip * (1 + step_up / 100) ** (i - 1)), money(r["Invested"]), money(r["Fund value"])]
            for i, (_, r) in enumerate(ends.iterrows(), start=1)]
    room = 12 if test else 25
    if len(rows) > 2 * room:
        gap = -(-len(rows) // (2 * room))
        rows = [r for i, r in enumerate(rows, start=1) if i % gap == 0 or i == len(rows)]
        p.put(LEFT + 30, 154.8, f"Every {gap} years" if gap > 1 else "", 7, "", GREY)
    head, widths = ["End of", "Monthly SIP", "Invested", "Value"], [16, 23, 26, 27.5]
    half = -(-len(rows) // 2)
    bottom = 213 if test else 279
    row_h = min(5.6, (bottom - 160) / (half + 1))
    for i, part in enumerate((rows[:half], rows[half:])):
        if part:
            table(p, LEFT + i * (HALF + GAP), 160, widths, head, part, row_h)

    note = f"The projection assumes a steady {expected:g}% a year; actual returns will vary."
    if test:
        p.title_bar(LEFT, 217, "The same SIP on a real fund")
        fund_card(p, LEFT, 223, SIDE, f"{day(test['begin'])} to {day(test['end'])}", test["fund"])
        facts_grid(p, LEFT, 236, SIDE, [("Value at the end", money(test["value"])), ("Invested", money(test["invested"])),
                                        ("Gain", money(test["value"] - test["invested"])),
                                        ("Yearly return (XIRR)", ui.show(test["xirr"], "%"))], 2, 21.5)
        money_lines(p, MX, 223, MAIN, 56, test["history"], [BLUE, GREEN])
        note += " " + PAST
    footer(p, note)
    return bytes(p.output())


def bars(p, x, y, w, h, items):
    """Horizontal bars for yearly returns. items: [(name, percent, colour)]."""
    p.box(x, y, w, h)
    known = [v for _, v, _ in items if v is not None]
    low, high = min([0, *known]), max([0.01, *known])
    row, x0, room = (h - 4) / len(items), x + 3, w - 22
    zero = x0 + room * -low / (high - low)
    for i, (label, v, colour) in enumerate(items):
        ry = y + 2 + i * row
        p.put(x0, ry + 1.2, label, 7.5, "", GREY, w - 6)
        p.set_fill_color(*rgb(SOFT))
        p.rect(x0, ry + 5.4, room, 3.4, style="F")
        if v is not None:
            p.set_fill_color(*rgb(colour))
            size = room * abs(v) / (high - low)
            p.rect(zero if v >= 0 else zero - size, ry + 5.4, max(size, 0.4), 3.4, style="F")
        p.put(x + w - 18, ry + 5, ui.show(v, "%"), 9.5, "B", width=15, align="R", family="head")


def stp_pdf(name, amount, transfer, how_often, begin, end, source, target, result):
    r, history = result, result["history"]
    p = start("STP plan", name)
    headline(p, 34, f"Value on {day(end)}", money(r["value"]), [
        ("Invested", money(amount)), ("Gain", money(r["value"] - amount)), ("Yearly return (XIRR)", ui.show(r["xirr"], "%"))])
    p.title_bar(LEFT, 64, "Your plan")
    moves = history["Tran_Value"][history["Tran_Value"] > 0]
    facts_grid(p, LEFT, 70, WIDTH, [("Amount invested", money(amount)), ("Each transfer", money(transfer)),
                                    ("Frequency", how_often), ("Transfers made", len(moves)),
                                    ("Period", f"{begin:%b %Y} – {end:%b %Y}")], 5, 12)
    fund_card(p, LEFT, 85, HALF, "Move from", source)
    fund_card(p, LEFT + HALF + GAP, 85, HALF, "Move to", target)

    last, gain = history.iloc[-1], r["value"] - amount
    p.title_bar(LEFT, 101, "What makes up the value" if gain >= 0 else "Where the money is now")
    mix = (split(("Invested", amount, BLUE), ("Gain", gain, GREEN)) if gain >= 0 else
           split(("Source fund", last["Source"], BLUE), ("Target fund", last["Target"], ORANGE)))
    doughnut(p, LEFT, 107, SIDE, 58, mix, "Value", money(r["value"]))
    p.title_bar(MX, 101, "How the money moved and grew")
    money_lines(p, MX, 107, MAIN, 58, history[["Total", "Source", "Target"]], [GREEN, BLUE, ORANGE])

    p.title_bar(LEFT, 170, "Yearly return")
    bars(p, LEFT, 176, SIDE, 36, [("This STP", r["xirr"], GREEN), ("Source fund", r["source_xirr"], BLUE),
                                  ("Target fund", r["target_xirr"], ORANGE)])
    p.title_bar(MX, 170, "Gains and risk")
    facts_grid(p, MX, 176, MAIN, [("Realised gains", money(r["realised"])), ("Unrealised gains", money(r["unrealised"])),
                                  ("Total transferred", money(moves.sum())), ("Yearly volatility", ui.show(r["volatility"], "%"))], 2, 18)

    p.title_bar(LEFT, 217, "Year by year")
    fy = [financial_year(d) for d in history.index]
    yearly = pd.DataFrame({
        "Moved": history["Tran_Value"].clip(lower=0).groupby(fy).sum(), "Gains": history["Gains"].groupby(fy).sum(),
        "Source": history["Source"].groupby(fy).last(), "Target": history["Target"].groupby(fy).last(),
        "Total": history["Total"].groupby(fy).last()})
    labels, shown = recent_years(yearly, 12, {"Moved": "sum", "Gains": "sum", "Source": "last", "Target": "last", "Total": "last"})
    rows = [[k, *map(money, v)] for k, v in zip(labels, shown.itertuples(index=False))]
    rows.append(["Total", money(moves.sum()), money(r["realised"]), money(last["Source"]), money(last["Target"]), money(r["value"])])
    table_in(p, 223, 280, [28, 32, 32, 32, 32, 34],
             ["Year", "Transferred", "Realised gains", "Source fund", "Target fund", "Total value"], rows)
    footer(p, PAST + " FY2024 means April 2023 to March 2024.")
    return bytes(p.output())


def swp_pdf(name, corpus, withdrawal, how_often, increase, begin, end, fund, result):
    r, history = result, result["history"]
    p = start("SWP plan", name)
    ran_out = r["balance"] <= 0
    headline(p, 34, f"Balance on {day(end)}", money(r["balance"]), [
        ("Total withdrawn", money(r["withdrawn"])), ("Withdrawn + balance", money(r["withdrawn"] + r["balance"])),
        ("Yearly return (XIRR)", ui.show(r["xirr"], "%"))])
    p.title_bar(LEFT, 64, "Your plan")
    paid = history["Withdrawn"][history["Withdrawn"] > 0]
    facts_grid(p, LEFT, 70, WIDTH, [("Starting amount", money(corpus)), ("First withdrawal", money(withdrawal)),
                                    ("Frequency", how_often), ("Yearly increase", f"{increase:g}%"),
                                    ("Withdrawals made", len(paid))], 5, 12)
    fund_card(p, LEFT, 85, WIDTH, f"Fund, tested from {day(begin)} to {day(end)}", fund)

    message = (f"The money ran out on {day(history.index[-1])}." if ran_out else
               "The money lasted for the whole period" + (", and the balance is above the starting amount." if r["balance"] >= corpus
                                                          else ", but the balance is below the starting amount."))
    p.box(LEFT, 99, WIDTH, 9, "#FBE0DD" if ran_out else "#E3F2C4" if r["balance"] >= corpus else "#FFF0D0", None, 2)
    p.put(LEFT + 4, 101.6, message, 9, "B", width=WIDTH - 8)

    p.title_bar(LEFT, 113, "Withdrawn and remaining")
    doughnut(p, LEFT, 119, SIDE, 58, split(("Withdrawn", r["withdrawn"], BLUE), ("Balance", r["balance"], GREEN)),
             "Together", money(r["withdrawn"] + r["balance"]))
    p.title_bar(MX, 113, "Balance and withdrawals over time")
    lines = pd.DataFrame({"Balance": history["Balance"], "Withdrawn so far": history["Withdrawn"].cumsum()})
    money_lines(p, MX, 119, MAIN, 58, lines, [GREEN, BLUE])

    p.title_bar(LEFT, 182, "Year by year")
    labels, shown = recent_years(r["by_year"], 20, {"Opening": "first", "Withdrawn": "sum", "Closing": "last", "Gains": "sum"})
    rows = [[k, *map(money, v)] for k, v in zip(labels, shown[["Opening", "Withdrawn", "Gains", "Closing"]].itertuples(index=False))]
    rows.append(["Total", "", money(r["withdrawn"]), money(r["gains"]), money(r["balance"])])
    table_in(p, 188, 280, [30, 40, 40, 40, 40], ["Year", "Opening balance", "Withdrawn", "Capital gains", "Closing balance"], rows)
    footer(p, PAST + " FY2024 means April 2023 to March 2024.")
    return bytes(p.output())
