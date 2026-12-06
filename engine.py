import numpy as np
import pandas as pd

def analyse(df):
    x=df.copy()
    close=x["Close"].astype(float)
    if len(close)<35:
        return {"Score":0,"Signal":"Insufficient history","RSI":np.nan,"Trend":"Unknown","Explanation":"At least 35 daily observations are recommended."}
    sma20=close.rolling(20).mean()
    sma50=close.rolling(50).mean()
    delta=close.diff()
    gain=delta.clip(lower=0).rolling(14).mean()
    loss=(-delta.clip(upper=0)).rolling(14).mean()
    rs=gain/(loss.replace(0,np.nan))
    rsi=100-(100/(1+rs))
    ema12=close.ewm(span=12,adjust=False).mean()
    ema26=close.ewm(span=26,adjust=False).mean()
    macd=ema12-ema26
    signal=macd.ewm(span=9,adjust=False).mean()
    vol=x["Volume"].astype(float)
    vol_avg=vol.rolling(20).mean()
    latest=float(close.iloc[-1])
    score=0
    reasons=[]
    if latest>sma20.iloc[-1]: score+=1; reasons.append("price above 20-day average")
    else: score-=1; reasons.append("price below 20-day average")
    if latest>sma50.iloc[-1]: score+=1; reasons.append("price above 50-day average")
    else: score-=1; reasons.append("price below 50-day average")
    if macd.iloc[-1]>signal.iloc[-1]: score+=1; reasons.append("MACD above signal")
    else: score-=1; reasons.append("MACD below signal")
    rv=float(rsi.iloc[-1])
    if 50<=rv<=70: score+=1; reasons.append("RSI shows positive but not extreme momentum")
    elif rv<35: reasons.append("RSI is weak/oversold; confirmation needed")
    elif rv>75: score-=1; reasons.append("RSI is elevated; momentum may be stretched")
    if vol_avg.iloc[-1] and vol.iloc[-1]>vol_avg.iloc[-1]: reasons.append("latest volume above 20-day average")
    trend="Uptrend" if latest>sma20.iloc[-1] and sma20.iloc[-1]>sma50.iloc[-1] else "Downtrend" if latest<sma20.iloc[-1] and sma20.iloc[-1]<sma50.iloc[-1] else "Mixed"
    label="Positive setup" if score>=2 else "Negative setup" if score<=-2 else "Mixed / wait"
    return {"Score":score,"Signal":label,"RSI":round(rv,1),"Trend":trend,"Explanation":"Evidence: "+ "; ".join(reasons)+". This is a descriptive rule score, not a forecast."}

def backtest(df, initial_cash=100000, fee_rate=0.001):
    x=df.copy().dropna()
    if len(x)<80: return None
    c=x["Close"].astype(float)
    fast=c.rolling(20).mean()
    slow=c.rolling(50).mean()
    # Signal calculated at close; position applied to NEXT day's return to avoid look-ahead.
    signal=(fast>slow).astype(float).shift(1).fillna(0)
    daily=c.pct_change().fillna(0)
    turnover=signal.diff().abs().fillna(signal.abs())
    strat=daily*signal-turnover*fee_rate
    equity=initial_cash*(1+strat).cumprod()
    benchmark=initial_cash*(1+daily).cumprod()
    dd=equity/equity.cummax()-1
    vol=strat.std()
    sharpe=(strat.mean()/vol*np.sqrt(252)) if vol and np.isfinite(vol) else 0
    trades=int((turnover>0).sum())
    return {"equity":equity,"return_pct":(equity.iloc[-1]/initial_cash-1)*100,
            "benchmark_pct":(benchmark.iloc[-1]/initial_cash-1)*100,
            "max_drawdown_pct":dd.min()*100,"sharpe":sharpe,"trades":trades}

def portfolio_summary(positions, data):
    rows=[]
    for _,p in positions.iterrows():
        ticker=str(p["Ticker"]).upper()
        qty=float(p["Quantity"])
        entry=float(p["AverageEntry"])
        last=float(data[ticker]["Close"].iloc[-1]) if ticker in data else np.nan
        rows.append({"Ticker":ticker,"Quantity":qty,"Entry":entry,"Latest available":last,
                     "Simulated P/L":(last-entry)*qty if np.isfinite(last) else np.nan})
    return pd.DataFrame(rows)

def make_demo_data(n=200, seed=7):
    rng=np.random.default_rng(seed)
    returns=rng.normal(0.0003,0.015,n)
    close=100*np.exp(np.cumsum(returns))
    return pd.DataFrame({"Open":close*(1+rng.normal(0,0.002,n)),
                         "High":close*1.01,"Low":close*0.99,"Close":close,
                         "Volume":rng.integers(100000,500000,n)},
                        index=pd.bdate_range(end=pd.Timestamp.today(),periods=n))
