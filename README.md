# GroWealth portal

Mutual fund planning tools built with Streamlit: retirement score, goal planning, fund screener, fact sheets and SIP/STP/SWP calculators.

## Run locally

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    streamlit run GroWealth.py

## Layout

- `GroWealth.py`: home page
- `pages/`: the other five pages
- `ui.py`: shared design (menu, cards, charts, tables)
- `core/`: calculations and fund data
- `shared_functions.py`: fund list, formatting and the PDF report
- `MINT_Scheme_Data.csv`: fund data; replace this file to update it
