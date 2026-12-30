"""Building blocks shared by every PDF: page, header, tiles, charts and tables."""
from math import cos, radians, sin
from pathlib import Path

import pandas as pd
from fpdf import FPDF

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


def doughnut(p, x, y, w, h, mix, label, value):
    """mix: [(name, amount, colour)]. The key shows each share as a percentage."""
    p.box(x, y, w, h)
    if not mix:
        p.put(x, y + h / 2 - 2, "No data to show.", 8, "", GREY, w, "C")
        return
    size, total, angle = min(44, h - 9 - 4.1 * len(mix)), sum(v for _, v, _ in mix if v > 0), 0
    cx, cy = x + w / 2, y + 3 + size / 2
    p.set_draw_color(255, 255, 255)
    p.set_line_width(0.4)
    for _, v, colour in mix:
        if v <= 0:  # money the fund owes: listed in the key only
            continue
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
    p.put(cx - hole / 2, cy - 4.2, label, 7.5, "", GREY, hole, "C")
    p.put(cx - hole / 2 + 0.5, cy - 0.6, value, 11, "B", width=hole - 1, align="C", family="head")
    ly = y + size + 5.5
    for name, v, colour in mix:
        p.set_fill_color(*rgb(colour))
        p.rect(x + 4, ly + 0.6, 2.2, 2.2, style="F")
        p.put(x + 8, ly, name, 7.5)
        p.put(x + w - 24, ly, f"{v:.2f}%", 7.5, "B", width=20, align="R")
        ly += 4.1


def swatch_key(p, x, y, items):
    """Colour key for a line chart. items: [(name, colour)]."""
    for name, colour in items:
        p.set_fill_color(*rgb(colour))
        p.rect(x, y + 0.9, 4, 1, style="F")
        p.put(x + 5.2, y, name, 7)
        x += 9.5 + p.get_string_width(name)


def tick_step(span):
    """A round step (1, 2 or 5 times a power of ten) giving about five gridlines."""
    size = 10 ** len(str(int(span)))
    while size > 1e-6:
        for m in (1, 0.5, 0.2):
            if span / (size * m) >= 4:
                return size * m
        size /= 10
    return 1


def line_chart(p, x, y, w, h, df, colours, suffix="", unit="", key=False):
    """Lines for each column of df, indexed by date or by number."""
    p.box(x, y, w, h)
    low, high = min(df.min().min(), 0), max(df.max().max(), 0)
    step = tick_step((high - low) or 1)
    ticks = [step * k for k in range(int(low // step), int(-(-high // step)) + 1)]
    top = 3 + (4.5 if key or unit else 0)
    x0, x1, y0, y1 = x + 10, x + w - 4, y + h - 6, y + top
    fy = lambda v: y0 - (v - ticks[0]) / (ticks[-1] - ticks[0]) * (y0 - y1)
    dated = hasattr(df.index[0], "toordinal")
    at = (lambda d: d.toordinal()) if dated else (lambda d: d)
    start = at(df.index[0])
    span = max(at(df.index[-1]) - start, 1)
    fx = lambda d: x0 + (at(d) - start) / span * (x1 - x0)
    for t in ticks:
        p.rule(x0, fy(t), x1 - x0, "#8FA398" if t == 0 else "#E3E7DB")
        p.put(x + 0.5, fy(t) - 1.3, f"{round(t, 6):,g}{suffix}", 6, "", GREY, 8.5, "R")
    if dated:
        marks = [(d, d.year) for d in pd.date_range(df.index[0], df.index[-1], freq="YS").date]
        if len(marks) < 2:
            marks = [(d, f"{d:%b %Y}") for d in pd.date_range(df.index[0], df.index[-1], freq="QS").date]
    else:
        marks = [(m, f"Year {m // 12}") for m in range(12, int(df.index[-1]) + 1, 12)]
    for d, text in marks[::-(-len(marks) // max(int((x1 - x0) / 14), 1)) or 1]:
        p.put(min(fx(d) - 6, x + w - 12.5), y0 + 1.2, text, 6, "", GREY, 12, "C")
    if unit:
        p.put(x + 2.5, y + 2, unit, 6.5, "", GREY)
    if key:
        swatch_key(p, x + 16, y + 2, list(zip(df.columns, colours)))
    thin = df.iloc[::max(len(df) // 700, 1)]
    if thin.index[-1] != df.index[-1]:
        thin = pd.concat([thin, df.iloc[[-1]]])
    for col, colour in zip(df.columns, colours):
        p.set_draw_color(*rgb(colour))
        p.set_line_width(0.35)
        p.polyline([(fx(d), fy(v)) for d, v in thin[col].items()])


def footer(p, note):
    p.box(0, 284, 210, 13, INK, None, 0)
    p.put(10, 286.8, "GroWealth Investments (ARN-181087)  ·  helpdesk@gro-wealth.in", 8, "B", "#FFFFFF")
    p.put(10, 290.8, note + " Consult your Financial Advisor for specific guidance.", 7, "", "#B9C9BF", 190)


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
