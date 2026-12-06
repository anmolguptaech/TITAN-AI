import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import date, timedelta
from engine import analyse, backtest, make_demo_data, portfolio_summary

st.set_page_config(page_title="TITAN AI | Research Lab", page_icon="📊", layout="wide")
st.title("📊 TITAN AI")
st.caption("Educational market research & paper-trading simulator • No live orders • No profit guarantees")

with st.sidebar:
    st.header("Research settings")
    market = st.selectbox("Market universe", ["US examples", "India examples", "Custom tickers"])
    defaults = {"US examples": "AAPL,MSFT,NVDA,SPY", "India examples": "RELIANCE.NS,TCS.NS,INFY.NS,^NSEI"}
    raw = st.text_input("Ticker symbols", defaults.get(market, "AAPL,RELIANCE.NS"))
    period = st.selectbox("History", ["6mo", "1y", "2y", "5y"], index=1)
    interval = st.selectbox("Interval", ["1d"], index=0)
    starting_cash = st.number_input("Paper starting cash ($/₹ units)", min_value=1000.0, value=100000.0, step=5000.0)
    fee_pct = st.number_input("Estimated fee per trade (%)", min_value=0.0, max_value=2.0, value=0.10, step=0.01)
    run = st.button("Load & analyse", type="primary", use_container_width=True)

tickers = [x.strip().upper() for x in raw.split(",") if x.strip()]
if not tickers:
    st.info("Enter at least one ticker symbol.")
    st.stop()

@st.cache_data(ttl=900, show_spinner=False)
def get_history(symbol, period, interval):
    df = yf.download(symbol, period=period, interval=interval, auto_adjust=True, progress=False, threads=False)
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.columns = [str(c).title() for c in df.columns]
    needed = ["Open", "High", "Low", "Close", "Volume"]
    if not all(c in df.columns for c in needed):
        return pd.DataFrame()
    return df[needed].dropna()

if run or "data" not in st.session_state:
    with st.spinner("Fetching public historical data..."):
        data = {}
        for ticker in tickers:
            hist = get_history(ticker, period, interval)
            if hist.empty:
                st.warning(f"No data returned for {ticker}. Check the symbol or try CSV upload.")
            else:
                data[ticker] = hist
        st.session_state["data"] = data
else:
    data = st.session_state["data"]

upload = st.file_uploader("Or upload a CSV (Date, Open, High, Low, Close, Volume)", type=["csv"])
if upload is not None:
    try:
        csv = pd.read_csv(upload, parse_dates=["Date"]).set_index("Date")
        csv.columns = [str(c).title() for c in csv.columns]
        if all(c in csv.columns for c in ["Open","High","Low","Close","Volume"]):
            data["CSV_UPLOAD"] = csv[["Open","High","Low","Close","Volume"]].dropna().sort_index()
            st.success("CSV loaded.")
        else:
            st.error("CSV needs Date, Open, High, Low, Close, Volume columns.")
    except Exception as e:
        st.error(f"Could not read CSV: {e}")

if not data:
    st.warning("No market data available. Check internet connectivity, ticker symbols, or upload a CSV.")
    st.stop()

tabs = st.tabs(["Market overview", "Signal research", "Backtest", "Paper portfolio", "Data & limitations"])
with tabs[0]:
    st.subheader("Latest market snapshots")
    cols = st.columns(min(4, len(data)))
    for i, (ticker, df) in enumerate(data.items()):
        with cols[i % len(cols)]:
            last = df["Close"].iloc[-1]
            prev = df["Close"].iloc[-2] if len(df) > 1 else last
            st.metric(ticker, f"{last:,.2f}", f"{last-prev:,.2f}")
    selected = st.selectbox("Chart ticker", list(data.keys()))
    df = data[selected]
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df.index, open=df.Open, high=df.High, low=df.Low, close=df.Close, name=selected))
    fig.update_layout(height=520, xaxis_rangeslider_visible=False, title=f"{selected} adjusted price")
    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"Latest observation: {df.index[-1]} • Data source: Yahoo Finance via yfinance. Delayed/historical data; not an execution feed.")

with tabs[1]:
    st.subheader("Explainable multi-factor research")
    rows=[]
    for ticker, df in data.items():
        result=analyse(df)
        rows.append({"Ticker":ticker, **result})
    report=pd.DataFrame(rows)
    st.dataframe(report, use_container_width=True, hide_index=True)
    st.caption("Score is a rule-based educational indicator, not a probability or a recommendation.")
    chosen=st.selectbox("Inspect signal components", list(data.keys()), key="inspect")
    res=analyse(data[chosen])
    st.write(res["Explanation"])

with tabs[2]:
    st.subheader("Historical strategy simulation")
    ticker=st.selectbox("Backtest ticker", list(data.keys()), key="bt")
    cash=st.number_input("Initial simulated capital", min_value=1000.0, value=float(starting_cash), step=1000.0)
    result=backtest(data[ticker], cash, fee_pct/100)
    if result:
        m1,m2,m3,m4=st.columns(4)
        m1.metric("Strategy return", f'{result["return_pct"]:.2f}%')
        m2.metric("Buy & hold", f'{result["benchmark_pct"]:.2f}%')
        m3.metric("Max drawdown", f'{result["max_drawdown_pct"]:.2f}%')
        m4.metric("Trades", str(result["trades"]))
        st.line_chart(result["equity"])
        st.write(f'Sharpe-like ratio (daily, annualized): {result["sharpe"]:.2f}')
        st.warning("Illustrative backtest only. It does not predict future results. The simple strategy may not model taxes, market impact, liquidity, corporate actions, or all execution constraints.")

with tabs[3]:
    st.subheader("Paper portfolio")
    st.write("This starter version intentionally does not connect to a broker or place orders.")
    st.info("Use the CSV template below to track hypothetical positions manually. Quantities and prices are simulations only.")
    template=pd.DataFrame([{"Ticker":tickers[0],"Quantity":0,"AverageEntry":0.0}])
    st.download_button("Download paper portfolio CSV template", template.to_csv(index=False), "paper_portfolio_template.csv", "text/csv")
    pf=st.file_uploader("Upload paper positions CSV", type=["csv"], key="pf")
    if pf:
        try:
            positions=pd.read_csv(pf)
            st.dataframe(portfolio_summary(positions, data), use_container_width=True)
        except Exception as e:
            st.error(f"Portfolio file error: {e}")

with tabs[4]:
    st.subheader("Data, privacy & limitations")
    st.markdown("""
- **Free-data caveat:** Yahoo Finance/yfinance availability, coverage, terms and rate limits can change. This is not an exchange-certified real-time feed.
- **Ticker formats:** many Indian NSE symbols use `.NS` (for example `RELIANCE.NS`); US symbols usually use the ticker alone.
- **CSV fallback:** upload daily OHLCV data when a symbol is missing.
- **No web-wide scraping:** the app does not claim to read every website or all global market data.
- **No live trading:** no broker keys, order routing, leverage, short-selling, or automated execution.
- **Educational use:** scores and backtests are simplified research tools, not financial advice.
""")
    st.code("Date,Open,High,Low,Close,Volume\\n2025-01-02,100,103,99,102,1200000", language="csv")
