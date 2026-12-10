"""Explicit units, unique monthly keys and auditable coverage."""
import re
import numpy as np
import pandas as pd


def parse_month(value):
    if isinstance(value, pd.Period):
        return value.asfreq('M')
    text = str(value).strip()
    if re.fullmatch(r'\d{6}', text):
        return pd.Period(f'{text[:4]}-{text[4:]}', freq='M')
    return pd.Period(pd.Timestamp(value), freq='M')


def monthly_index(values):
    index = pd.PeriodIndex([parse_month(x) for x in values], freq='M', name='month')
    if index.has_duplicates:
        raise ValueError(f'Duplicate monthly keys: {index[index.duplicated()].tolist()}')
    return index


def numeric_returns(values, units, sentinels):
    result = pd.to_numeric(values, errors='coerce').replace(list(sentinels), np.nan)
    if units not in ('percent', 'decimal'):
        raise ValueError(f'Unknown return units: {units}')
    result = result / (100 if units == 'percent' else 1)
    if np.isinf(result.to_numpy(dtype=float)).any():
        raise ValueError('Infinite return')
    return result.astype(float)


def coverage(frame, source):
    if isinstance(frame, pd.Series):
        frame = frame.to_frame()
    result = []
    for col in frame:
        s = frame[col]
        valid = s.dropna()
        internal = pd.period_range(s.index.min(), s.index.max(), freq='M') if len(s) else []
        result.append(dict(source=source, field=col, start=str(valid.index.min()), end=str(valid.index.max()),
                           rows=len(s), observations=len(valid), missing=int(s.isna().sum()),
                           absent_months=','.join(map(str, sorted(set(internal)-set(s.index)))),
                           duplicates=int(s.index.duplicated().sum()), units='decimal return'))
    return result


def require_complete(frame, index, name):
    aligned = frame.reindex(index)
    if aligned.isna().any().any():
        missing = aligned.isna().stack()
        raise ValueError(f'{name}: missing required observations {missing[missing].index.tolist()[:12]}')
    return aligned
