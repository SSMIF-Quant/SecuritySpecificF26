"""Lagged dollar-volume portfolios with deterministic membership and no imputation."""
import numpy as np
import pandas as pd


def construct_volume(dollar_volume, returns, group_size=5, exclude=None):
    universe = sorted(set(dollar_volume.columns) & set(returns.columns))
    eligible = [t for t in universe if t != exclude]
    if len(eligible)<2*group_size:
        raise ValueError('Insufficient stocks for disjoint volume portfolios')
    ix = pd.period_range(min(dollar_volume.index.min(),returns.index.min()),
                         max(dollar_volume.index.max(),returns.index.max()),freq='M',name='month')
    lagged = dollar_volume.reindex(ix)[eligible].shift(1)
    r = returns.reindex(ix)
    weights = pd.DataFrame(0.,index=ix,columns=universe)
    spread = pd.Series(np.nan,index=ix,name='VOL')
    for month in ix:
        row = lagged.loc[month]
        if row.isna().any() or (row<=0).any():
            continue
        # Alphabetical column order breaks ties consistently; no contemporaneous ranking input.
        order = row.sort_values(kind='stable').index
        low, high = order[:group_size],order[-group_size:]
        members = list(low)+list(high)
        if r.loc[month,members].isna().any():
            continue
        weights.loc[month,low] = -1/group_size
        weights.loc[month,high] = 1/group_size
        spread.loc[month] = r.loc[month,high].mean()-r.loc[month,low].mean()
    return spread, weights


def volume_family(dollar_volume, returns, group_size=5):
    original, weights = construct_volume(dollar_volume,returns,group_size)
    loo = {t:construct_volume(dollar_volume,returns,group_size,exclude=t)[0] for t in returns}
    return original,pd.DataFrame(loo),weights
