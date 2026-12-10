"""Content-driven readers. No source row offsets are encoded."""
from pathlib import Path
from datetime import datetime
import csv
import hashlib
import json
import re
import shutil
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from .data_validation import monthly_index, numeric_returns, parse_month


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_cached_file(path,record):
    if not record or not record.get('sha256') or sha256(path)!=record['sha256']:
        raise ValueError(f'Cache hash mismatch or missing provenance: {Path(path).name}')


def snapshot_inputs(root, inputs):
    records = []
    for key in ['workbook', 'bab', 'qmj', 'mom', 'liq']:
        path = root / inputs[key]
        target = root / 'data/raw/legacy' / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(path, target)
        if sha256(path) != sha256(target):
            raise ValueError(f'Original input changed relative to immutable snapshot: {path.name}')
        records.append(dict(source=key, path=inputs[key], snapshot=str(target.relative_to(root)),
                            bytes=path.stat().st_size, sha256=sha256(path)))
    return records


def is_month(value):
    if isinstance(value, datetime):
        return True
    text = str(value).strip()
    return bool(re.fullmatch(r'(19|20)\d{2}(0[1-9]|1[0-2])', text) or
                re.fullmatch(r'\d{2}/\d{2}/(19|20)\d{2}', text))


def find_header(rows, required):
    for i, row in enumerate(rows):
        labels = [str(x).strip() if x is not None else '' for x in row]
        if set(required).issubset(labels):
            return i, labels
    raise ValueError(f'Cannot find header with {required}')


def extract_table(sheet, required, date_name='Month'):
    rows = list(sheet.values)
    h, labels = find_header(rows, required)
    date_col = labels.index(date_name)
    positions = [(j, label) for j, label in enumerate(labels) if label]
    if len({label for _, label in positions}) != len(positions):
        raise ValueError(f'Ambiguous duplicate column names in {sheet.title}')
    data = [row for row in rows[h+1:] if len(row)>date_col and is_month(row[date_col])]
    frame = pd.DataFrame({label: [row[j] if j<len(row) else None for row in data] for j, label in positions})
    frame.index = monthly_index(frame.pop(date_name))
    return frame.sort_index()


def numeric_frame(frame):
    return frame.apply(pd.to_numeric, errors='coerce').astype(float)


def load_legacy(path, tickers):
    w = load_workbook(path, data_only=True, read_only=True)
    factors = numeric_frame(extract_table(w['Factor Data'], ['Month','Mkt_RF','SMB','HML','RMW','CMA','RF']))
    factors = factors.rename(columns={'VOL_Custom':'VOL'})
    regressions = numeric_frame(extract_table(w['Regression Data'], ['Month','CVX','Mkt_RF','LIQ']))
    returns = numeric_frame(extract_table(w['Stock Returns'], ['Month']+tickers))[tickers]
    rows = list(w['Stock Data'].values)
    h, labels = find_header(rows, ['Month']+tickers)
    section_row = next(row for row in rows[:h] if 'Share Price' in row and 'Volume' in row)
    blocks = {}
    dates = [row for row in rows[h+1:] if row and is_month(row[labels.index('Month')])]
    for title in ['Share Price','Volume','Dollar Volume','Volume Rank','Volume Factor']:
        start = section_row.index(title)
        if title == 'Share Price':
            start = next(i for i in range(start,len(labels)) if labels[i] in tickers)
        cols = [i for i in range(start, min(start+len(tickers),len(labels))) if labels[i] in tickers]
        if title == 'Volume Factor':
            cols = [i for i in range(start,len(labels)) if labels[i]=='VOL']
        block = numeric_frame(pd.DataFrame({labels[i]: [r[i] if i<len(r) else None for r in dates] for i in cols},
                                         index=monthly_index([r[labels.index('Month')] for r in dates])))
        blocks[title] = block
    saved = extract_table_results(w['Regression ResultsCorr Matrix'])
    w.close()
    return dict(factors=factors, regression=regressions, returns=returns,
                prices=blocks['Share Price'][tickers], volumes=blocks['Volume'][tickers],
                dollar_volume=blocks['Dollar Volume'][tickers], ranks=blocks['Volume Rank'][tickers],
                cached_vol=blocks['Volume Factor']['VOL'], saved=saved)


def extract_table_results(sheet):
    rows = list(sheet.values)
    h, labels = find_header(rows, ['Model','N','R²','Adjusted R²'])
    # A second coefficient table repeats model labels below the summary.
    # Select by schema, not label alone (which also swallowed TUR coefficients).
    ncol=labels.index('N')
    data = [r for r in rows[h+1:] if r and isinstance(r[0],str) and r[0].startswith('FF5')
            and isinstance(r[ncol],(int,float)) and not isinstance(r[ncol],bool)]
    return pd.DataFrame({label:[r[j] if j<len(r) else None for r in data]
                         for j,label in enumerate(labels) if label})


def load_aqr(path, factor):
    w = load_workbook(path, read_only=True, data_only=False)
    sheet = w[f'{factor} Factors']
    rows = list(sheet)
    h, labels = find_header([[c.value for c in row] for row in rows], ['DATE','USA'])
    dc, vc = labels.index('DATE'), labels.index('USA')
    cells = [row for row in rows[h+1:] if len(row)>max(dc,vc) and is_month(row[dc].value)]
    if not all('%' in row[vc].number_format for row in cells if row[vc].value is not None):
        raise ValueError(f'{factor}: decimal units not confirmed by percentage number format')
    dates = monthly_index([row[dc].value for row in cells])
    s = numeric_returns(pd.Series([row[vc].value for row in cells],index=dates), 'decimal', [-99.99,-999])
    s.name = factor
    w.close()
    return s.sort_index()


def load_french(path, columns):
    rows = list(csv.reader(Path(path).read_text(encoding='utf-8-sig').splitlines()))
    rows = [r for r in rows if r and re.fullmatch(r'\d{6}', r[0].strip())]
    if not rows or any(len(r)!=len(columns)+1 for r in rows):
        raise ValueError(f'Unexpected French monthly data schema: {path}')
    frame = pd.DataFrame([r[1:] for r in rows],columns=columns,index=monthly_index([r[0] for r in rows]))
    return frame.apply(lambda s:numeric_returns(s,'percent',[-99.99,-999])).sort_index()


def load_momentum(path):
    return load_french(path,['MOM'])['MOM']


def load_liquidity(path):
    text = Path(path).read_text()
    if not re.search(r'Column 4:.*Traded liquidity factor',text,re.I):
        raise ValueError('Liquidity header does not identify column four as traded factor')
    rows = [line.split() for line in text.splitlines() if re.match(r'^\s*\d{6}\s',line)]
    if any(len(r)!=4 for r in rows):
        raise ValueError('Unexpected liquidity column count')
    # The input's decimal LIQ_V agrees exactly with the legacy decimal series.
    return numeric_returns(pd.Series([r[3] for r in rows],index=monthly_index([r[0] for r in rows]),name='LIQ'),
                           'decimal',[-99,-99.99,-999]).sort_index()


def inspect_sources(root, inputs):
    report = {}
    for key in ['workbook','bab','qmj','mom','liq']:
        path = root / inputs[key]
        if path.suffix.lower() != '.xlsx':
            lines = path.read_text().splitlines()
            report[key] = dict(file=path.name,format='CSV with preamble and annual block' if key=='mom' else 'whitespace TXT with % comments',
                               preamble=[x for x in lines if not re.match(r'^\s*\d',x)][:18],lines=len(lines))
            continue
        w = load_workbook(path,read_only=True,data_only=True)
        formulas = load_workbook(path,read_only=True,data_only=False)
        sheets = {}
        for s in w:
            rows = list(s.values)
            nonempty = [(i+1,[(j+1,str(v)) for j,v in enumerate(row) if v is not None]) for i,row in enumerate(rows) if any(v is not None for v in row)]
            date_values = [row[0] for row in rows if row and is_month(row[0])]
            ix = monthly_index(date_values) if date_values and len(set(map(str,date_values)))==len(date_values) else None
            errors = [(c.coordinate,str(c.value)) for row in s for c in row if c.data_type=='e']
            fs = [(c.coordinate,getattr(c.value,'text',str(c.value))) for row in formulas[s.title] for c in row if c.data_type=='f']
            headers = [(n,vals) for n,vals in nonempty if any(v in ['DATE','Month','Model','Data Type'] for _,v in vals)]
            sheets[s.title] = dict(dimensions=[s.max_row,s.max_column],nonempty_rows=len(nonempty),headers=headers,
                                   first_rows=nonempty[:4],date_start=str(ix.min()) if ix is not None else None,
                                   date_end=str(ix.max()) if ix is not None else None,dated_rows=len(date_values),
                                   errors=errors,formula_count=len(fs),formula_examples=fs[:4])
        report[key] = dict(file=path.name,format='Office Open XML workbook',sheets=sheets)
        w.close(); formulas.close()
    return report
