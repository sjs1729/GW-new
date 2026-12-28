"""The one-page PDF fact sheet (A4). Fixed layout, so it always fits a single page."""
import re
from math import cos, radians, sin
from pathlib import Path

import pandas as pd
from fpdf import FPDF

import ui

FONTS = Path(__file__).parent.parent / "fonts"
INK, GREY, LINE, SOFT, GREEN = "#0B1F17", "#4C6156", "#D3D9CB", "#EEF1E8", "#2F7D32"
LEFT, WIDTH, GAP = 10, 190, 5
HALF = (WIDTH - GAP) / 2


def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


class Sheet(FPDF):
    def __init__(self):
        super().__init__("P", "mm", "A4")
        self.set_auto_page_break(False)
        self.set_margin(0)
        self.c_margin = 0
        for family, style, file in [("text", "", "Barlow-Regular"), ("text", "B", "Barlow-SemiBold"),
                                    ("head", "B", "BarlowCondensed-Bold"), ("head", "BI", "BarlowCondensed-BoldItalic"),
                                    ("rupee", "", "Rupee")]:
            self.add_font(family, style, FONTS / f"{file}.ttf")
        self.set_fallback_fonts(["rupee"], exact_match=False)
        self.add_page()

    def put(self, x, y, text, size=8, style="", colour=INK, width=0, align="L", family="text"):
        """One line of text with its top at y, shortened with an ellipsis if it is too wide."""
        self.set_font(family, style, size)
        self.set_text_color(*rgb(colour))
        text = str(text)
        if width and self.get_string_width(text) > width:
            while text and self.get_string_width(text + "…") > width:
                text = text[:-1]
            text = text.rstrip() + "…"
        self.set_xy(x, y)
        self.cell(width or self.get_string_width(text) + 1, size * 0.42, text, align=align)

    def box(self, x, y, w, h, fill="#FFFFFF", border=LINE, radius=2):
        self.set_fill_color(*rgb(fill))
        self.set_draw_color(*rgb(border or fill))
        self.set_line_width(0.2)
        self.rect(x, y, w, h, style="DF", round_corners=bool(radius), corner_radius=radius)

    def title_bar(self, x, y, text):
        self.set_fill_color(*rgb(GREEN))
        self.polygon([(x + 0.9, y), (x + 2, y), (x + 1.1, y + 4), (x, y + 4)], style="F")
        self.put(x + 3.4, y + 0.1, text.upper(), 10.5, "B", family="head")

    def rule(self, x, y, w, colour=LINE):
        self.set_draw_color(*rgb(colour))
        self.set_line_width(0.15)
        self.line(x, y, x + w, y)


def header(p, name, subtitle):
    p.box(0, 0, 210, 29, INK, None, 0)
    p.image(str(FONTS.parent / "gw_mark.png"), 10, 6, 14, 14)
    p.put(10, 22, "GroWealth", 8, "BI", "#FFFFFF", 16, "C", "head")
    size = 22
    p.set_font("head", "BI", size)
    while p.get_string_width(name.upper()) > 168 and size > 13:
        size -= 1
        p.set_font("head", "BI", size)
    p.put(31, 8, name.upper(), size, "BI", "#FFFFFF", 169, family="head")
    p.put(31, 19, subtitle, 9.5, "", "#C9F04D", 169)


def facts_grid(p, x, y, w, items, columns, row_h):
    """Label above value, in equal cells."""
    rows = -(-len(items) // columns)
    p.box(x, y, w, rows * row_h)
    cell = w / columns
    for i, (label, value) in enumerate(items):
        cx, cy = x + (i % columns) * cell, y + (i // columns) * row_h
        if i % columns:
            p.set_draw_color(*rgb(LINE))
            p.line(cx, cy, cx, cy + row_h)
        elif i:
            p.rule(x, cy, w)
        top = cy + (row_h - 8) / 2
        p.put(cx + 2.5, top, label, 7, "", GREY, cell - 4)
        p.put(cx + 2.5, top + 3.5, value, 11.5, "B", width=cell - 4, family="head")
    return rows * row_h


def doughnut(p, x, y, w, h, mix, aum):
    p.box(x, y, w, h)
    if not mix:
        p.put(x, y + h / 2 - 2, "No holdings data for this fund.", 8, "", GREY, w, "C")
        return
    size, total, angle = min(44, h - 9 - 4.1 * len(mix)), sum(v for _, v, _ in mix), 0
    cx, cy = x + w / 2, y + 3 + size / 2
    p.set_draw_color(255, 255, 255)
    p.set_line_width(0.4)
    for _, v, colour in mix:
        sweep = 360 * v / total
        p.set_fill_color(*rgb(colour))
        steps = max(int(sweep / 2), 2)
        edge = [radians(angle + sweep * k / steps) for k in range(steps + 1)]  # clockwise from the top
        rim = [(cx + size / 2 * sin(a), cy - size / 2 * cos(a)) for a in edge]
        p.polygon(rim if sweep > 359.9 else [(cx, cy), *rim], style="DF")
        angle += sweep
    hole = size * 0.66
    p.set_fill_color(255, 255, 255)
    p.ellipse(cx - hole / 2, cy - hole / 2, hole, hole, style="F")
    p.put(cx - hole / 2, cy - 4.2, "AUM", 7.5, "", GREY, hole, "C")
    p.put(cx - hole / 2 + 0.5, cy - 0.6, aum, 11, "B", width=hole - 1, align="C", family="head")
    ly = y + size + 5.5
    for name, v, colour in mix:
        p.set_fill_color(*rgb(colour))
        p.rect(x + 4, ly + 0.6, 2.2, 2.2, style="F")
        p.put(x + 8, ly, name, 7.5)
        p.put(x + w - 24, ly, f"{v:.2f}%", 7.5, "B", width=20, align="R")
        ly += 4.1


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
    p.box(x, y, w, h)
    if len(series) < 2:
        p.put(x, y + h / 2 - 2, "This fund is less than a year old.", 8, "", GREY, w, "C")
        return
    low, high = min(series.min(), 0), max(series.max(), 0)
    step = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000, 5000) if (high - low) / s <= 5)
    ticks = [step * k for k in range(int(low // step), int(high // step) + 2)]
    x0, x1, y0, y1 = x + 9, x + w - 3, y + h - 6, y + 3
    fy = lambda v: y0 - (v - ticks[0]) / (ticks[-1] - ticks[0]) * (y0 - y1)
    start, span = series.index[0].toordinal(), max(series.index[-1].toordinal() - series.index[0].toordinal(), 1)
    fx = lambda d: x0 + (d.toordinal() - start) / span * (x1 - x0)
    for t in ticks:
        p.rule(x0, fy(t), x1 - x0, "#8FA398" if t == 0 else "#E3E7DB")
        p.put(x + 0.5, fy(t) - 1.3, f"{t:g}%", 6, "", GREY, 7.5, "R")
    years = [d for d in pd.date_range(series.index[0], series.index[-1], freq="YS").date]
    for d in years[::-(-len(years) // 8) or 1]:
        p.put(fx(d) - 5, y0 + 1.2, d.year, 6, "", GREY, 10, "C")
    thin = series.iloc[::max(len(series) // 700, 1)]
    p.set_draw_color(*rgb(GREEN))
    p.set_line_width(0.3)
    p.polyline([(fx(d), fy(v)) for d, v in thin.items()])


def table(p, x, y, widths, head, rows, row_h=4.6, highlight=None):
    w = sum(widths)
    p.box(x, y, w, row_h, SOFT, None, 1)
    for r, row in enumerate([head, *rows]):
        ry, cx = y + r * row_h, x
        if r and r - 1 == highlight:
            p.box(x, ry, w, row_h, "#E3F2C4", None, 0)
        if r > 1:
            p.rule(x, ry, w, "#E3E7DB")
        for i, (cell, cw) in enumerate(zip(row, widths)):
            bold = "B" if (r == 0 or i == 0 or r - 1 == highlight) else ""
            p.put(cx + 1, ry + (row_h - 2.9) / 2, cell, 6.8, bold, GREY if r == 0 else INK, cw - 2, "L" if i == 0 else "R")
            cx += cw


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
    doughnut(p, LEFT, 55, side, 67, mix, aum)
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

    p.box(0, 284, 210, 13, INK, None, 0)
    p.put(10, 286.8, "GroWealth Investments (ARN-181087)  ·  helpdesk@gro-wealth.in", 8, "B", "#FFFFFF")
    note = f"Fund data as of {as_of}."
    if nav is not None:
        note += f" NAV history up to {nav.index[-1].day} {nav.index[-1]:%B %Y}."
    p.put(10, 290.8, note + " Consult your Financial Advisor for specific guidance.", 7, "", "#B9C9BF", 190)
    return bytes(p.output())
