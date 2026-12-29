"""The one-page PDF fact sheet (A4). Fixed layout, so it always fits a single page."""
import re

import pandas as pd

import ui
from core.pdf_parts import (GAP, GREY, GREEN, HALF, INK, LEFT, SOFT, WIDTH, Sheet, doughnut, facts_grid, footer,
                            header, line_chart, rgb, table)


def heat(p, x, y, w, h, nav):
    weeks = ui.heat_weeks((nav["Nav"].pct_change() * 100).tail(20))
    cell, row = w / 5, (h - 4) / max(len(weeks), 1)
    for i, d in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
        p.put(x + i * cell, y, d, 6.5, "", GREY, cell, "C")
    for r, week in enumerate(weeks):
        for d in range(5):
            bx, by = x + d * cell + 0.4, y + 4 + r * row
            p.box(bx, by, cell - 0.8, row - 0.8, ui.heat_colour(week[d][1]) if d in week else SOFT, None, 1)
            if d in week:
                day, v = week[d]
                mid = by + (row - 0.8) / 2
                p.put(bx, mid - 2.8, f"{v:+.2f}%", 6.5, "B", width=cell - 0.8, align="C")
                p.put(bx, mid + 0.1, f"{day.day} {day:%b}", 5.5, "", INK, cell - 0.8, "C")


def rolling(p, x, y, w, h, nav):
    series = (nav["Nav"].pct_change(252) * 100).dropna()
    if len(series) < 2:
        p.box(x, y, w, h)
        p.put(x, y + h / 2 - 2, "This fund is less than a year old.", 8, "", GREY, w, "C")
        return
    line_chart(p, x, y, w, h, series.to_frame(), [GREEN], "%")


def short(name):
    """Every fund here is a growth plan, so drop the ending they share."""
    return re.sub(r"(\s+Fund)?(\s*Reg)?\s*\(G\)$", "", name)


def fund_rows(df):
    return [[short(r["SCHEMES"]), ui.show(r["1_YEAR_RETURN"], "%"), ui.show(r["3_YEAR_RETURN"], "%"), ui.show(r["SHARPE"]),
             f"{r['FUND_RATING']:g}" if r["FUND_RATING"] and pd.notna(r["FUND_RATING"]) else "–",
             "–" if pd.isna(r["AUM"]) else ui.display_amount(r["AUM"]).removeprefix("₹ ")] for _, r in df.iterrows()]


def build_pdf(name, subtitle, headline, mix, aum, risk_title, risk, about, nav, tables, category, ranks, peers,
              peers_by, manager, manager_facts, managed, as_of):
    p = Sheet()
    p.set_title(f"{name} fact sheet")
    p.set_author("GroWealth Investments")
    header(p, name, subtitle)
    facts_grid(p, LEFT, 33, WIDTH, headline, 6, 12)

    # asset mix | risk and about
    side, main = 62, WIDTH - 62 - GAP
    mx = LEFT + side + GAP
    p.title_bar(LEFT, 49, "Asset mix")
    doughnut(p, LEFT, 55, side, 67, mix, "AUM", aum)
    p.title_bar(mx, 49, risk_title)
    used = facts_grid(p, mx, 55, main, risk, 4, 12)
    ay = 55 + used + 4
    p.title_bar(mx, ay, "About the fund")
    p.box(mx, ay + 6, main, 122 - ay - 6)
    stacked = 122 - ay - 6 > 40  # debt funds have fewer risk figures, so there is room to stack
    wide = [main - 5] * 3 if stacked else [38, 38, main - 76 - 6]
    ax = mx + 2.5
    for (label, text), w in zip(about, wide):
        p.put(ax, ay + 8, label, 7, "", GREY)
        p.set_font("text", "B", 8)
        p.set_text_color(*rgb(INK))
        lines = p.multi_cell(w, 3.4, str(text), dry_run=True, output="LINES")
        for i, line in enumerate(lines[:3]):
            p.put(ax, ay + 11.6 + i * 3.3, line + ("…" if i == 2 and len(lines) > 3 else ""), 7.6, "B", width=w + 1)
        if stacked:
            ay += 13
        else:
            ax += w + 1.5

    # returns
    if nav is None:
        p.box(LEFT, 127, WIDTH, 78)
        p.put(LEFT, 164, "NAV history wasn't available when this fact sheet was made. Download it again later to include returns.",
              8, "", GREY, WIDTH, "C")
    else:
        p.title_bar(LEFT, 126, "Last 20 days")
        heat(p, LEFT, 132, side, 36, nav)
        p.title_bar(mx, 126, "Rolling 1-year return")
        rolling(p, mx, 132, main, 36, nav)
        for i, (title, df) in enumerate(tables):
            x = LEFT + i * (HALF + GAP)
            p.title_bar(x, 172, title)
            widths = [19.5, 19, 18, 18, 18] if len(df.columns) == 5 else [21, 17, 15, 15.5, 12, 12]
            table(p, x, 178, widths, [c.replace("Total return", "Total").replace("Yearly return", "Yearly") for c in df.columns],
                  df.astype(str).values.tolist())

    # peers | manager
    y, widths, columns = 210, [39.5, 10.5, 10.5, 10, 9.5, 12.5], ["Fund", "1 yr", "3 yr", "Sharpe", "Rating", "₹ Cr"]
    p.title_bar(LEFT, y, f"{category} peers")
    for i, line in enumerate(ranks):
        p.put(LEFT + (i % 2) * HALF / 2, y + 6 + (i // 2) * 3.5, line.replace(f" {category} funds", ""), 6.8, "", GREY, HALF / 2 - 1)
    top = peers.head(10)
    table(p, LEFT, y + 14, widths, columns, fund_rows(top), 4.5, 0)
    if len(peers) > len(top):
        p.put(LEFT, y + 64.5, f"This fund, then the best {len(top) - 1} of {len(peers) - 1} others by {peers_by}.", 6.3, "", GREY, HALF)
    x = LEFT + HALF + GAP
    p.title_bar(x, y, "Manager")
    p.put(x, y + 6, manager, 8, "B", width=HALF)
    p.put(x, y + 9.8, "   ·   ".join(f"{k}: {v}" for k, v in manager_facts), 6.8, "", GREY, HALF)
    others = managed.head(10)
    if len(others):
        table(p, x, y + 14, widths, columns, fund_rows(others), 4.5)
        if len(managed) > len(others):
            p.put(x, y + 64.5, f"Largest {len(others)} of {len(managed)} other funds.", 6.3, "", GREY, HALF)
    else:
        p.put(x, y + 16, "No other funds managed.", 7.5, "", GREY)

    note = f"Fund data as of {as_of}."
    if nav is not None:
        note += f" NAV history up to {nav.index[-1].day} {nav.index[-1]:%B %Y}."
    footer(p, note)
    return bytes(p.output())
