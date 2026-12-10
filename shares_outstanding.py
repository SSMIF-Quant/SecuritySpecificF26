import yfinance as yf
import pandas as pd

tickers = ["AAPL","MSFT","NVDA","AMZN","JPM","XOM","JNJ","PG","KO",
           "CAT","DUK","NEE","EMR","ITW","CVX"]

series = {}
for t in tickers:
    s = yf.Ticker(t).get_shares_full(start="2020-01-01", end="2026-09-30")
    if s is not None and len(s):
        s = s[~s.index.duplicated(keep="last")]          # drop dup timestamps
        series[t] = s.resample("ME").last().ffill()      # monthly, forward-filled

shares = pd.DataFrame(series)
shares.index = shares.index.strftime("%Y-%m")
shares.to_csv("shares_outstanding.csv")
print(shares.tail())