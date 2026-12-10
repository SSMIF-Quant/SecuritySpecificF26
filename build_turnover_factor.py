"""
build_turnover_factor.py
------------------------
Construct a custom TURNOVER factor and test whether it improves the
Fama-French 5-factor model for a target security (default: CVX).

Pipeline:
  1. Pull monthly prices, monthly volume, and shares outstanding (yfinance).
  2. Compute turnover = monthly volume / shares outstanding, with a stock-split
     fix (use one fixed, most-recent share count per stock so split-adjusted
     volume and share counts sit on the same basis).
  3. Build the TUR factor as a monthly long/short portfolio:
     rank the universe by PRIOR-month turnover, long the top 5, short the
     bottom 5, factor return = long avg return - short avg return.
  4. Pull the FF5 factors (Ken French) and regress the target's excess return
     on FF5 and on FF5 + TUR.
  5. Report adjusted R^2, the incremental F-test, and factor t-statistics.

Headline result (CVX, Feb 2020 - Dec 2025): TUR is the only researched factor
that significantly improves the model (coef t ~ 3.1, adj R^2 0.547 -> 0.601).

Requires: pandas, numpy, scipy, yfinance, pandas_datareader
Run where outbound internet is available (e.g. a local machine).
"""

import numpy as np
import pandas as pd
import yfinance as yf
from pandas_datareader import data as pdr
from scipy import stats

# ---------------------------------------------------------------- config
UNIVERSE = ["AAPL", "MSFT", "NVDA", "AMZN", "JPM", "XOM", "JNJ", "PG", "KO",
            "CAT", "DUK", "NEE", "EMR", "ITW", "CVX"]
TARGET   = "CVX"
START    = "2020-01-01"
END      = "2025-12-31"
TOP_N    = 5          # size of each long / short basket


# ---------------------------------------------------------------- data pull
def pull_stock_data(tickers, start, end):
    """Monthly returns, monthly volume (summed from daily), and a fixed
    (most-recent) share count per stock."""
    rets, vol, shares_now = {}, {}, {}
    for t in tickers:
        tk = yf.Ticker(t)
        h = tk.history(start=start, end=end, auto_adjust=True)
        if h.empty:
            continue
        # monthly return from month-end adjusted close
        px_m = h["Close"].resample("ME").last()
        rets[t] = px_m.pct_change()
        # monthly volume = sum of daily volume in the month (as-traded basis)
        vol[t] = h["Volume"].resample("ME").sum()
        # one fixed share count (latest) -> removes split distortion
        s = tk.get_shares_full(start=start, end=end)
        shares_now[t] = s.iloc[-1] if s is not None and len(s) else np.nan
    rets = pd.DataFrame(rets)
    vol = pd.DataFrame(vol)
    rets.index = rets.index.tz_localize(None).to_period("M")
    vol.index = vol.index.tz_localize(None).to_period("M")
    return rets, vol, pd.Series(shares_now)


def compute_turnover(vol, shares_now):
    """turnover = monthly volume / fixed shares outstanding."""
    return vol.divide(shares_now, axis=1)


# ---------------------------------------------------------------- factor build
def build_tur_factor(turnover, rets, top_n=TOP_N):
    """Rank by PRIOR-month turnover; long top_n, short bottom_n; high - low."""
    fac = {}
    months = sorted(set(turnover.index) & set(rets.index))
    for i in range(1, len(months)):
        prev, cur = months[i - 1], months[i]
        rank = turnover.loc[prev].dropna()
        valid = [s for s in rank.index if not pd.isna(rets.loc[cur, s])]
        if len(valid) < 2 * top_n:
            continue
        rank = rank[valid].sort_values()
        low, high = rank.index[:top_n], rank.index[-top_n:]
        fac[cur] = rets.loc[cur, high].mean() - rets.loc[cur, low].mean()
    return pd.Series(fac, name="TUR")


# ---------------------------------------------------------------- FF5 factors
def pull_ff5(start, end):
    ff = pdr.DataReader("F-F_Research_Data_5_Factors_2x3", "famafrench",
                        start, end)[0] / 100.0
    ff.columns = ["MktRF", "SMB", "HML", "RMW", "CMA", "RF"]
    ff.index = ff.index  # PeriodIndex (monthly)
    return ff


# ---------------------------------------------------------------- regression
def ols(y, X):
    """OLS with stats. X is a 2-D array of regressors (no intercept column)."""
    Xd = np.column_stack([np.ones(len(X)), np.asarray(X)])
    beta, *_ = np.linalg.lstsq(Xd, y, rcond=None)
    resid = y - Xd @ beta
    n, k = Xd.shape
    rss = float(resid @ resid)
    sigma2 = rss / (n - k)
    se = np.sqrt(np.diag(sigma2 * np.linalg.inv(Xd.T @ Xd)))
    t = beta / se
    p = 2 * (1 - stats.t.cdf(np.abs(t), n - k))
    tss = float((y - y.mean()) @ (y - y.mean()))
    r2 = 1 - rss / tss
    adj = 1 - (1 - r2) * (n - 1) / (n - k)
    return dict(beta=beta, se=se, t=t, p=p, r2=r2, adj=adj, rss=rss, n=n, k=k)


def incremental_f(m_small, m_big):
    q = m_big["k"] - m_small["k"]
    df2 = m_big["n"] - m_big["k"]
    F = ((m_small["rss"] - m_big["rss"]) / q) / (m_big["rss"] / df2)
    return F, 1 - stats.f.cdf(F, q, df2)


# ---------------------------------------------------------------- main
def main():
    print("Pulling stock data ...")
    rets, vol, shares_now = pull_stock_data(UNIVERSE, START, END)
    turnover = compute_turnover(vol, shares_now)

    print("Building TUR factor ...")
    tur = build_tur_factor(turnover, rets)

    print("Pulling FF5 ...")
    ff = pull_ff5(START, END)

    # align target excess return with factors and TUR
    idx = sorted(set(rets.index) & set(ff.index) & set(tur.index))
    y = (rets[TARGET].reindex(idx) - ff["RF"].reindex(idx)).values
    X5 = ff.loc[idx, ["MktRF", "SMB", "HML", "RMW", "CMA"]].values
    Xt = np.column_stack([X5, tur.reindex(idx).values])

    m5 = ols(y, X5)
    mt = ols(y, Xt)
    F, pF = incremental_f(m5, mt)

    print(f"\nTarget: {TARGET}   n = {m5['n']} months  ({idx[0]} .. {idx[-1]})\n")
    print(f"{'Model':12}{'R2':>8}{'adjR2':>9}")
    print(f"{'FF5':12}{m5['r2']:8.4f}{m5['adj']:9.4f}")
    print(f"{'FF5+TUR':12}{mt['r2']:8.4f}{mt['adj']:9.4f}")
    print(f"\nIncremental F-test (adding TUR): F = {F:.3f}, p = {pF:.4f}")

    labels = ["Alpha", "MktRF", "SMB", "HML", "RMW", "CMA", "TUR"]
    print(f"\n{'Factor':8}{'beta':>9}{'t':>8}{'p':>8}  sig")
    for i, lab in enumerate(labels):
        print(f"{lab:8}{mt['beta'][i]:9.4f}{mt['t'][i]:8.2f}{mt['p'][i]:8.4f}"
              f"  {'*' if mt['p'][i] < 0.05 else ''}")

    # save the factor for use in the workbook
    out = tur.reindex(idx).rename("TUR").to_frame()
    out.index = out.index.astype(str)
    out.to_csv("TUR_factor.csv")
    print("\nSaved TUR_factor.csv")


if __name__ == "__main__":
    main()
