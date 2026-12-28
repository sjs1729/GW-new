import base64

import streamlit as st

import ui

ICONS = {
    "retire": '<path d="M10 60a40 40 0 0 1 80 0"/><path d="M50 60 74 36"/><circle cx="50" cy="60" r="4"/>',
    "goals": '<circle cx="50" cy="40" r="32"/><circle cx="50" cy="40" r="19"/><circle cx="50" cy="40" r="6"/><path d="m50 40 34-32"/>',
    "screener": '<path d="M12 6v64h78"/><circle cx="32" cy="52" r="5"/><circle cx="48" cy="34" r="8"/><circle cx="66" cy="44" r="4"/><circle cx="78" cy="20" r="7"/>',
    "facts": '<path d="M26 6h34l14 14v52H26z"/><path d="M38 34h24M38 46h24M38 58h14"/>',
    "calc": '<path d="M10 70h80"/><path d="M20 70V54M38 70V44M56 70V30M74 70V12"/>',
}
TOOLS = [
    ("retire", "#1F6B4A", "pages/1_Retirement_Readiness_Score.py", "Retirement",
     "Will your savings keep up your standard of living after you retire?"),
    ("goals", "#2A5DA8", "pages/2_Life_Goal_Planning.py", "Goals",
     "Plan for higher education, a wedding, a home or a holiday."),
    ("calc", "#B4551A", "pages/6_Systematic_Investment_Calculators.py", "Calculators",
     "Work out SIP, STP and SWP plans, and test them on real fund history."),
    ("screener", "#6A3D8F", "pages/3_MF_Screener.py", "Fund screener",
     "Compare mutual funds by return, risk, cost and rating."),
    ("facts", "#8A2F45", "pages/4_Fact_Sheet.py", "Fact sheet",
     "See one fund's returns, holdings, manager and peers."),
]



def icon_uri(shape):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 78" fill="none" stroke="#fff" stroke-width="3" '
           f'stroke-linecap="round" stroke-linejoin="round">{shape}</svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


ui.page_start("Home")
ui.hero("Achieving financial nirvana",
        "Set your financial goals, build an investment plan and grow long-term wealth.", "dreamhome.jpeg")

ui.section("What would you like to plan?")
for start in (0, 3):
    for col, (icon, colour, page, title, text) in zip(st.columns(3), TOOLS[start:start + 3]):
        with col, st.container(key=f"gw_tool_{icon}"):
            st.html(f'<div class="gw-tool-top" style="background:{colour}"><img src="{icon_uri(ICONS[icon])}" alt=""></div>')
            st.page_link(page, label=title)
            st.html(f'<div class="gw-tool-text">{text}</div>')

ui.section("About us")
st.markdown(
    "GroWealth Investments is a SEBI registered Mutual Fund Distributor. With our years of expertise in financial "
    "products and understanding of data science driven quantitative models, we help our customers define financial "
    "goals and develop investment plans to create long-term wealth.\n\n"
    "We can also help if your insurance may not cover unforeseen life events or a medical emergency, or if you are "
    "spending too much on taxes. Email [helpdesk@gro-wealth.in](mailto:helpdesk@gro-wealth.in)."
)
ui.page_end()
