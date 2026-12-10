"""Explicit opt-in downloads. Cached files are never refreshed silently."""
from datetime import datetime, timezone
from pathlib import Path
import importlib.metadata
import json
import io
import zipfile
import requests
from .data_loader import sha256


def download_data(root, config):
    import yfinance as yf
    directory = root / config['inputs']['total_returns']
    directory.mkdir(parents=True,exist_ok=True)
    cache = root / 'data/raw/yfinance_cache'
    cache.mkdir(parents=True,exist_ok=True)
    yf.set_tz_cache_location(str(cache.resolve()))
    ledger_path = directory / 'provenance.json'
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
    for ticker in config['tickers']:
        path = directory / f'{ticker}.csv'
        if path.exists():
            print(f'Using immutable market cache: {ticker}',flush=True)
            continue
        d = yf.Ticker(ticker).history(start=config['retrieval']['start'],
              end=config['retrieval']['end_exclusive'],interval='1d',auto_adjust=False,
              actions=True,repair=False,raise_errors=True)
        if d.empty or 'Adj Close' not in d:
            raise ValueError(f'No adjusted daily data for {ticker}')
        d.to_csv(path)
        ledger[ticker] = dict(provider='Yahoo Finance via yfinance',version=importlib.metadata.version('yfinance'),
            url=f'https://finance.yahoo.com/quote/{ticker}/history/',
            retrieved_utc=datetime.now(timezone.utc).isoformat(),start=str(d.index.min()),end=str(d.index.max()),
            requested_start=config['retrieval']['start'],requested_end_exclusive=config['retrieval']['end_exclusive'],
            rows=len(d),sha256=sha256(path),units='USD/share, shares, dividends USD/share, split ratio',
            adjusted_close='split and dividend adjusted total-return proxy; not CRSP licensed total returns',
            close_volume='unaltered vendor columns; close is split normalized, not a contemporaneous raw tape price')
        ledger_path.write_text(json.dumps(ledger,indent=2))
        print(f'Downloaded {ticker}: {len(d)} daily observations',flush=True)
    update_path = root / 'data/raw/updates'
    update_path.mkdir(parents=True,exist_ok=True)
    records_path = update_path / 'provenance.json'
    records = json.loads(records_path.read_text()) if records_path.exists() else {}
    for key,name in [('ff5','ff5.csv'),('liquidity','liquidity.txt')]:
        path = update_path / name
        if path.exists():
            continue
        url = config['retrieval'][f'{key}_url']
        try:
            response = requests.get(url,timeout=35)
            response.raise_for_status()
            data = response.content
            if key=='ff5':
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    member = next(n for n in archive.namelist() if n.lower().endswith('.csv'))
                    data = archive.read(member)
            if (key=='liquidity' and b'LIQ_V' not in data) or (key=='ff5' and b'Mkt-RF' not in data):
                raise ValueError('Downloaded content is not the expected dataset')
            path.write_bytes(data)
            previous = records.get(key)
            records[key] = dict(url=url,status='downloaded',retrieved_utc=datetime.now(timezone.utc).isoformat(),sha256=sha256(path))
            if previous:
                records[key]['previous_attempts'] = [previous]
        except (requests.RequestException, ValueError,zipfile.BadZipFile) as error:
            records[key] = dict(url=url,status='unavailable',error=str(error),retrieved_utc=datetime.now(timezone.utc).isoformat())
        records_path.write_text(json.dumps(records,indent=2))
        print(f'Update check {key}: {records[key]["status"]}',flush=True)


if __name__ == '__main__':
    import yaml
    root = Path(__file__).resolve().parents[1]
    download_data(root,yaml.safe_load((root/'config.yaml').read_text()))
