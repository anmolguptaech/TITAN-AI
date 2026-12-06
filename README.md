# TITAN AI — educational research & paper-trading web app

## Requirements
- Python 3.10 or newer
- Internet connection for Yahoo Finance historical data (optional if using CSV)

## Install
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Open the local URL printed by Streamlit (usually http://localhost:8501).

## Data setup
- US: use symbols such as AAPL, MSFT, NVDA, SPY.
- India: use Yahoo Finance symbols such as RELIANCE.NS, TCS.NS, INFY.NS, ^NSEI.
- Custom: enter comma-separated symbols.
- CSV fallback must contain: Date, Open, High, Low, Close, Volume.
  Date should be parseable; prices and volume should be numeric.

## Important
This is an educational market research and simulation tool, not investment advice.
Data may be delayed, incomplete, adjusted, rate-limited or unavailable. Check provider terms.
No broker integration, live orders, leverage or automated execution is included.
Backtests are simplified and do not guarantee future outcomes.
