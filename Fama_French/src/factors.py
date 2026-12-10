"""Source selection and overlapping-vintage comparisons."""
import json
import pandas as pd
from .data_loader import load_aqr, load_momentum, load_liquidity, load_french, verify_cached_file
from .data_validation import coverage


def integrate_factors(root,config,legacy):
    cols = config['models']['M1']+['RF']
    ff5 = legacy['factors'][cols]
    provenance = {'FF5':'legacy workbook decimal values (original source snapshot not embedded)'}
    updated_ff5 = root / config['inputs']['updated_ff5']
    if updated_ff5.exists():
        manifest = json.loads((updated_ff5.parent/'provenance.json').read_text())
        verify_cached_file(updated_ff5,manifest.get('ff5'))
        ff5 = load_french(updated_ff5,cols)
        provenance['FF5'] = 'official French CSV, percent divided by 100; downloaded snapshot'
    series = [ff5]
    for key,factor in [('bab','BAB'),('qmj','QMJ')]:
        series.append(load_aqr(root/config['inputs'][key],factor))
        provenance[factor] = 'AQR USA column, decimal storage verified using percentage cell format'
    series.append(load_momentum(root/config['inputs']['mom']))
    provenance['MOM'] = 'French monthly block only, percent divided by 100; -99.99/-999 missing'
    liq_path = root / config['inputs']['updated_liq']
    if not liq_path.exists():
        liq_path = root / config['inputs']['liq']
    else:
        manifest = json.loads((liq_path.parent/'provenance.json').read_text())
        verify_cached_file(liq_path,manifest.get('liquidity'))
    series.append(load_liquidity(liq_path))
    provenance['LIQ'] = 'Pástor–Stambaugh fourth column LIQ_V; decimal, -99 missing; '+str(liq_path.relative_to(root))
    all_factors = pd.concat(series,axis=1).sort_index()
    comparisons = []
    for col in all_factors:
        pair = pd.concat([all_factors[col].rename('source'),legacy['factors'][col].rename('legacy')],axis=1).dropna()
        delta = pair.source-pair.legacy
        comparisons.append(dict(factor=col,overlap_n=len(pair),max_absolute_difference=abs(delta).max(),
            mean_absolute_difference=abs(delta).mean(),source=provenance.get(col,provenance['FF5'])))
    coverage_rows = coverage(ff5,'FF5')
    for s in series[1:]:
        coverage_rows.extend(coverage(s,s.name))
    return all_factors,pd.DataFrame(comparisons),pd.DataFrame(coverage_rows),provenance
