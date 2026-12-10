"""Opt-in fresh verification snapshots. Never modify existing research inputs."""
from datetime import datetime,timezone
from pathlib import Path
import concurrent.futures
import io
import json
import os
import zipfile
import requests
from .data_loader import sha256


def fetch_verification_sources(root,config):
    folder=root/config['verification']['directory']
    folder.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    snapshot=folder/stamp
    snapshot.mkdir()
    sources={}
    specifications=[]
    for key,url in config['verification']['official_sources'].items():
        ext='.xlsx' if key in ['bab','qmj'] else '.txt' if key=='liq' else '.csv'
        specifications.append((f'official_{key}',url,key+ext,None))
    for ticker in config['tickers']:
        base=f'https://api.nasdaq.com/api/quote/{ticker}'
        specifications.append((f'nasdaq_prices_{ticker}',base+'/historical',f'{ticker}_history.json',
            {'assetclass':'stocks','fromdate':config['retrieval']['start'],
             'todate':config['retrieval']['end_exclusive'], 'limit':9999}))
        specifications.append((f'nasdaq_dividends_{ticker}',base+'/dividends',f'{ticker}_dividends.json',{'assetclass':'stocks'}))
    # Public probe records the authentication requirement, not an implied subscription.
    specifications.append(('massive_access','https://api.massive.com/v2/aggs/ticker/CVX/range/1/day/2020-01-01/2020-01-31',
                           'massive_access.json',{'adjusted':'true'}))

    def fetch(spec):
        key,url,filename,params=spec
        record=dict(url=url,parameters=params,retrieved_utc=datetime.now(timezone.utc).isoformat())
        try:
            response=requests.get(url,params=params,timeout=35,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json,text/plain,*/*'})
            record.update(http_status=response.status_code,resolved_url=response.url)
            raw=response.content
            raw_path=snapshot/(filename+'.response' if key.startswith('official_') and key.endswith(('ff5','mom')) else filename)
            raw_path.write_bytes(raw)
            record['response_path']=str(raw_path.relative_to(root))
            record['response_sha256']=sha256(raw_path)
            response.raise_for_status()
            if key.startswith('nasdaq_'):
                payload=response.json()
                record['application_status']=(payload.get('status') or {}).get('rCode')
                record['availability_message']=payload.get('message')
            if key in ['official_ff5','official_mom']:
                with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                    member=next(n for n in archive.namelist() if n.lower().endswith('.csv'))
                    raw=archive.read(member)
            if key in ['official_bab','official_qmj'] and not raw.startswith(b'PK'):
                raise ValueError('Expected XLSX, received another content type')
            if key=='official_liq' and b'LIQ_V' not in raw:
                raise ValueError('Expected author LIQ_V data, received another content type')
            path=snapshot/filename
            path.write_bytes(raw)
            record.update(path=str(path.relative_to(root)),sha256=sha256(path),retrieval_status='retrieved')
        except (requests.RequestException,ValueError,zipfile.BadZipFile,StopIteration) as error:
            record.update(retrieval_status='unavailable',error=str(error))
        return key,record

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for key,record in pool.map(fetch,specifications):
            sources[key]=record
            print(f'{key}: {record["retrieval_status"]}',flush=True)
    access=dict(crsp_wrds=dict(available=False,reason='No authenticated CRSP/WRDS connection or dataset entitlement configured; no data retrieved.'),
       massive=dict(available=False,reason='No MASSIVE_API_KEY or POLYGON_API_KEY configured; public probe requires authentication.'),
       credential_presence={key:bool(os.getenv(key)) for key in ['WRDS_USERNAME','CRSP_WRDS_USERNAME','MASSIVE_API_KEY','POLYGON_API_KEY']})
    manifest=dict(snapshot=stamp,retrieved_utc=datetime.now(timezone.utc).isoformat(),sources=sources,access=access)
    (snapshot/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    pointer=dict(manifest=str((snapshot/'manifest.json').relative_to(root)),sha256=sha256(snapshot/'manifest.json'))
    (folder/'active_snapshot.json').write_text(json.dumps(pointer,indent=2),encoding='utf-8')
    return manifest


if __name__=='__main__':
    import yaml
    root=Path(__file__).resolve().parents[1]
    fetch_verification_sources(root,yaml.safe_load((root/'config.yaml').read_text(encoding='utf-8')))
