# Dubai Real Estate Net Rental Yield Analyzer

A Streamlit dashboard comparing Dubai communities by price per sq.ft and estimated net rental yield.

## Run

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m streamlit run app.py

## Data
`data/dld_transactions.csv`: transaction records dated 29-30 November 2026. The app uses ready flat and villa sales only.

## Limitations
- Yields rest on an assumed gross rental yield and a flat service charge, not actual rents, so pricier areas per sq.ft always show higher yields.
- The sample is small. This is not investment advice.
