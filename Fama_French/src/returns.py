"""Return types stay explicit and never cross absent months."""
from pathlib import Path
import pandas as pd


def price_returns(prices):
    if prices.index.has_duplicates:
        raise ValueError('Duplicate prices')
    full = pd.period_range(prices.index.min(), prices.index.max(), freq='M',name='month')
    return prices.reindex(full).pct_change(fill_method=None)


def excess_returns(returns, rf):
    return returns.sub(rf.reindex(returns.index),axis=0)


def audit_workbook_months(prices,volumes,daily):
    """Flag a month only when every ticker's close differs beyond rounding tolerance.

    This identifies a suspect cached period, not its cause. Preserve all raw values.
    Differences in vendor share-volume definitions are reported, not corrected.
    """
    rows = []
    for ticker in prices:
        d = daily[ticker]
        month = d.index.to_period('M')
        close = d.Close.groupby(month).last()
        volume = d.Volume.groupby(month).sum(min_count=1)
        for m in prices.index.intersection(close.index):
            error = close.loc[m]-prices.loc[m,ticker]
            rows.append(dict(month=str(m),stock=ticker,workbook_close=prices.loc[m,ticker],
                vendor_close=close.loc[m],close_difference=error,close_mismatch=bool(abs(error)>.02),
                workbook_volume=volumes.loc[m,ticker],vendor_volume=volume.loc[m],
                volume_relative_difference=volume.loc[m]/volumes.loc[m,ticker]-1))
    audit = pd.DataFrame(rows)
    suspect = audit.groupby('month').close_mismatch.all()
    return audit,pd.PeriodIndex(suspect[suspect].index,freq='M')


def load_total_returns(directory, tickers):
    """Read cached daily vendor closes, distinct from workbook trading-price observations."""
    prices, dollar_volume, daily = {}, {}, {}
    for ticker in tickers:
        path = Path(directory) / f'{ticker}.csv'
        if not path.exists():
            raise FileNotFoundError(f'Missing adjusted data for {ticker}. Run python main.py --download')
        d = pd.read_csv(path)
        required = {'Date','Close','Adj Close','Volume','Dividends','Stock Splits'}
        if not required.issubset(d):
            raise ValueError(f'{ticker}: missing market columns {required-set(d)}')
        # Preserve exchange-local dates; utc conversion is unnecessary for US daily observations.
        d.index = pd.to_datetime(d.pop('Date').str.slice(0,10))
        if d.index.has_duplicates or not d.index.is_monotonic_increasing:
            raise ValueError(f'{ticker}: duplicate or unsorted daily prices')
        if d[['Close','Adj Close']].isna().any().any() or (d[['Close','Adj Close']]<=0).any().any():
            raise ValueError(f'{ticker}: invalid closes')
        monthly = d.index.to_period('M')
        prices[ticker] = d['Adj Close'].groupby(monthly).last()
        # Yahoo Close is split normalized, not dividend adjusted; keep volume on vendor basis.
        dollar_volume[ticker] = (d['Close']*d['Volume']).groupby(monthly).sum(min_count=1)
        daily[ticker] = d
    adjusted = pd.DataFrame(prices)
    adjusted.index.name = 'month'
    return price_returns(adjusted), adjusted, pd.DataFrame(dollar_volume), daily
