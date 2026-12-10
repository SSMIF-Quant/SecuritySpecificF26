"""Read-only legacy inventory and numerical replication, separate from source validation."""
from pathlib import Path
import json,hashlib,re
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from .data_loader import load_legacy
from .regression import fit_model


def audit(root, config, destination=None):
    root=Path(root);out=Path(destination) if destination else root/'outputs/feature_parity'
    out.mkdir(parents=True,exist_ok=True)
    path=root/config['inputs']['workbook'];digest=hashlib.sha256(path.read_bytes()).hexdigest()
    w=load_workbook(path,data_only=False);cached=load_workbook(path,data_only=True)
    cells=[];sheets=[]
    for s in w:
        count=0
        for row in s:
            for c in row:
                if c.value is None:continue
                value=getattr(c.value,'text',c.value);count+=1
                cells.append(dict(sheet=s.title,cell=c.coordinate,kind='formula' if c.data_type=='f' or hasattr(c.value,'text') else 'literal',
                    value=str(value),cached=str(cached[s.title][c.coordinate].value),number_format=c.number_format,
                    comment=c.comment.text if c.comment else '',hyperlink=c.hyperlink.target if c.hyperlink else ''))
        sheets.append(dict(sheet=s.title,dimensions=s.calculate_dimension(),populated_cells=count,charts=len(s._charts),
            images=len(s._images),tables=list(s.tables),merged_ranges=list(map(str,s.merged_cells.ranges)),
            chart_xml=[str(x.to_tree().tag) for x in s._charts]))
    pd.DataFrame(cells).to_csv(out/'workbook_cell_inventory.csv',index=False)
    (out/'workbook_structure.json').write_text(json.dumps(dict(sha256=digest,sheets=sheets,
        defined_names=list(w.defined_names),external_links=len(w._external_links)),indent=2),encoding='utf-8')
    legacy=load_legacy(path,config['tickers']);frame=legacy['regression'].loc[config['sample']['start']:config['sample']['end']]
    base=config['models']['M1'];summaries=[];coefs=[];fits={};parity=[]
    def feature(name,location,status,target,reason):parity.append(dict(feature=name,workbook_location=location,status=status,python_location=target,qualification=reason))
    for _,s in legacy['saved'].iterrows():
        label=s['Model'];extra=[x.strip() for x in label.split('+')[1:]];columns=base+extra
        result,coeff,fit=fit_model(frame.CVX,frame[columns],base);fits[label]=(result,coeff,fit)
        for metric,key,tolerance in [('n','N',0),('r2','R²',5e-8),('adj_r2','Adjusted R²',5e-8),('alpha','Monthly Alpha',5e-8),('alpha_p','Alpha p-value',5e-5),('delta_r2','ΔR² vs FF5',5e-7),('nested_f_p','Incremental F-test p-value',5e-7)]:
            stored=s.get(key)
            if not isinstance(stored,(float,int)) or isinstance(stored,bool):continue
            diff=result[metric]-stored
            summaries.append(dict(model=label,metric=metric,recomputed=result[metric],stored=stored,error=diff,tolerance=tolerance,passed=bool(abs(diff)<=tolerance)))
        for row in coeff:coefs.append(dict(model=label,**row))
        feature(label,'Regression ResultsCorr Matrix / '+label,'missing' if 'TUR'in extra else 'migrated',
            'outputs/feature_parity/model_replication.csv' if 'TUR'in extra else 'config.yaml models; src/regression.py',
            'Numerical replication restored here; TUR remains quarantined pending provenance.' if 'TUR'in extra else 'Legacy CVX data refitted independently; current total returns are separately labeled.')
    pd.DataFrame(summaries).to_csv(out/'model_replication.csv',index=False)
    pd.DataFrame(coefs).to_csv(out/'legacy_coefficients.csv',index=False)
    # Every populated coefficient row, including literal TUR outputs.
    cs=cached['Regression ResultsCorr Matrix'];comparisons=[]
    for row in cs:
        label=row[0].value;term=row[1].value if len(row)>1 else None
        if label not in fits or not isinstance(term,str):continue
        term={'Mkt_Rf':'Mkt_RF','Alpha':'alpha'}.get(term,term)
        match=[c for c in fits[label][1] if c['covariance']=='OLS' and c['factor']==term]
        if not match:continue
        for j,metric in [(2,'beta'),(3,'se'),(4,'t'),(5,'p')]:
            stored=row[j].value
            if not isinstance(stored,(int,float)):continue
            # Workbook TUR coefficient display is rounded to 3 or 4 decimals.
            tol=.00051 if label=='FF5 + TUR' else 2e-8
            comparisons.append(dict(cell=row[j].coordinate,model=label,factor=term,metric=metric,stored=stored,recomputed=match[0][metric],
                tolerance=tol,passed=abs(stored-match[0][metric])<=tol))
    pd.DataFrame(comparisons).to_csv(out/'stored_coefficient_checks.csv',index=False)
    # Recompute CORREL using exactly the referenced ranges; also flag label mismatches.
    checks=[]
    for row in w['Regression ResultsCorr Matrix']:
        for c in row:
            if not isinstance(c.value,str) or not c.value.startswith('=CORREL('):continue
            refs=re.findall(r"'([^']+)'!([A-Z$]+\d+:[A-Z$]+\d+)",c.value)
            if len(refs)!=2:continue
            vectors=[];headers=[]
            for sheet,address in refs:
                vectors.append([x.value for rr in cached[sheet][address.replace('$','')] for x in rr])
                col=re.match(r'[A-Z]+',address.replace('$','')).group()
                headers.append(cached[sheet][col+('2' if sheet=='Regression Data' else '1')].value)
            pairs=[(x,y)for x,y in zip(*vectors)if isinstance(x,(float,int))and isinstance(y,(float,int))]
            computed=float(np.corrcoef(np.array(pairs).T)[0,1]);stored=cs[c.coordinate].value
            row_label=cs.cell(c.row,1).value;col_label=cs.cell(73,c.column).value if c.row<80 else None
            checks.append(dict(cell=c.coordinate,formula=c.value,n=len(pairs),referenced_series=' / '.join(headers),
                displayed_pair=f'{row_label} / {col_label}',label_mismatch=c.row<80 and set(headers)!=set([row_label,col_label]),
                stored=stored,recomputed=computed,passed=abs(computed-stored)<2e-8))
    pd.DataFrame(checks).to_csv(out/'correlation_formula_checks.csv',index=False)
    frame[base+['MOM','BAB','QMJ','LIQ','VOL','TUR']].corr().to_csv(out/'legacy_common_sample_correlation.csv')
    frame.to_csv(out/'legacy_regression_observations.csv')
    # Retain the earlier candidate check for history only. The confirmed portfolio
    # definition supersedes it; a factor return need not equal volume growth.
    growth=pd.concat([legacy['regression'].TUR,
        legacy['volumes'].CVX.pct_change(fill_method=None).rename('CVX_volume_growth')],axis=1).dropna()
    growth['difference']=growth.TUR-growth.CVX_volume_growth
    growth.to_csv(out/'tur_volume_growth_comparison.csv')
    growth_check=dict(n=len(growth),matches_within_four_decimal_rounding=int(growth.difference.abs().le(.00005).sum()),
        max_absolute_difference=float(growth.difference.abs().max()),
        interpretation='SUPERSEDED: user confirms portfolio return spread, not CVX turnover growth. This diagnostic does not assess the confirmed factor.')
    features=[
      ('FF5, RF, MOM, BAB, QMJ, LIQ','Factor Data','improved','src/data_loader.py; src/independent_validation.py','Official source comparisons, units and vintage differences retained.'),
      ('TUR observations','Regression Data!O','missing','legacy_regression_observations.csv; src/turnover_factor.py; data/reference/tur_user_provenance.json','User confirms 15-stock lagged turnover ranking, top-five minus bottom-five equal-weighted current returns. Constructor implemented; saved shares history and exact historical portfolio replication still missing. Negative factor returns are expected.'),
      ('Monthly stock prices and share volumes','Stock Data','improved','src/returns.py; independent comparison tables','Original preserved; independent checks and provider discrepancies retained.'),
      ('Dollar volume = month-end close × monthly volume','Stock Data AF:AT','migrated','src/data_loader.py; dollar_volume_workbook_audited.csv','Approximate trading activity, not exact sum of daily traded dollars.'),
      ('Ascending volume ranks and lagged top/bottom five spread','Stock Data AU:BJ','improved','src/volume_factor.py; legacy_volume_replication.csv','Original plus target-excluded VOL; five stocks per leg, deterministic ties.'),
      ('VOL lookup and first-month NA','Factor Data!VOL_Custom','migrated','src/data_loader.py; src/factors.py','Monthly keys and missing observations preserved.'),
      ('15 price-return columns','Stock Returns','intentionally replaced','src/returns.py; legacy_price outputs','Legacy retained for replication; primary cash-dividend reinvestment total-return proxy still provisional.'),
      ('CVX/AAPL/MSFT excess-return columns','Regression Data','improved','src/returns.py excess_returns','Expanded to 15 names; same-month RF; no zero filling.'),
      ('Model N, R², adjusted R², alpha, alpha p, ΔR², nested F, significance','Regression ResultsCorr Matrix A:J','improved','src/regression.py; model_replication.csv','All ten original model rows numerically audited; TUR not promoted to current analysis.'),
      ('Coefficient beta, SE, t, p, significance','Regression ResultsCorr Matrix rows14:69','improved','stored_coefficient_checks.csv; coefficients.csv','Every populated legacy coefficient checked; current HAC, intervals and FDR added.'),
      ('Partially populated MOM/BAB/QMJ/LIQ/VOL/TUR matrix','Regression ResultsCorr Matrix correlation block','intentionally replaced','correlation_formula_checks.csv; legacy_common_sample_correlation.csv','Original matrix asymmetric, mixed sample lengths and wrong references; blanks are absent outputs, not zeros. TUR only appears in quarantined legacy correlation.'),
      ('QMJ–RMW, QMJ–CMA, MOM–BAB, BAB–market, LIQ–VOL overlap correlations','Regression ResultsCorr Matrix E82:E86','improved','factor_correlation.csv; correlation_formula_checks.csv','All five original exact-range formulas checked; commentary labels are offset and misleading.'),
      ('Dashboard model comparison and chart','Dashboard','intentionally replaced','research_report.md; outputs/charts/model_comparison.*','Original dashboard covers nine model rows; TUR row omitted from its array range. Native chart XML preserved in inventory archive.'),
      ('Exposures FF5 and FF5+VOL / FF5+QMJ labels','Exposures','intentionally replaced','coefficients.csv; factor_exposures_hac.csv','Sheet is unfinished: FF5 formula references absent DATA sheet/undefined Stock Returns name; remaining labels lack calculations.'),
      ('Exposures FF5+VOL+QMJ','Exposures!A6','missing','none','Label only in original, not a computed model. Not silently added as a new tested hypothesis.'),
      ('Workbook instructions, sources, findings and limitations','READ ME','improved','README.md; outputs/reports','TUR absent from original documentation; no-TUR-significance narrative does not substantiate its separate literal results.'),
      ('Excel/Sheets formula runtime and broken DUMMYFUNCTION wrappers','Dashboard / Regression ResultsCorr Matrix','intentionally replaced','statsmodels; full cell inventory','Cached values are evidence to test, not a trusted executable formula engine.'),
    ]
    for args in features:feature(*args)
    pd.DataFrame(parity).to_csv(out/'feature_parity.csv',index=False)
    tur=fits['FF5 + TUR'][0];failures=[x for x in summaries if not x['passed']]
    exploratory=config.get('quarantined_legacy_features',{}).get('TUR',{}).get('run_cached_exploratory',False)
    if exploratory:
        from .turnover_factor import analyze_cached_tur
        analyze_cached_tur(root,config,out)
    metadata=dict(workbook_sha256=digest,tur_status='Requires investigation',tur_cross_stock_enabled=False,
        tur_cached_exploratory_enabled=exploratory,
        tur_units='Turnover sorting signal is dimensionless; TUR is a portfolio return spread. Stored decimal scale retained for replication; construction unverified.',
        tur_user_provenance=json.loads((root/'data/reference/tur_user_provenance.json').read_text(encoding='utf-8')),
        tur_primary_n=tur['n'],tur_constant_denominator_growth_check=growth_check,
        tur_available_n=int(legacy['regression'].TUR.notna().sum()),tur_first=str(legacy['regression'].TUR.dropna().index.min()),
        tur_last=str(legacy['regression'].TUR.dropna().index.max()),summary_failures=failures,
        M9='FF5 + MOM + BAB + QMJ + LIQ + original VOL',M10='FF5 + MOM + BAB + QMJ + LIQ + target-specific leave-one-out VOL',
        test_families='Original75, revised75, joint135 and M10 coefficient150 unchanged. No TUR hypotheses added.',tur_result=tur)
    (out/'audit_status.json').write_text(json.dumps(metadata,indent=2,default=str),encoding='utf-8')
    lines=['# Workbook feature-parity audit','',
      'Original workbook preserved byte-for-byte. Numerical replication does not establish independent source validity. Full populated-cell/formula/cache inventory and workbook structure are supplied beside this report.',
      '',pd.DataFrame(parity).to_markdown(index=False),'','## TUR: numerical replication and provenance','',
      f"Using the original 71 monthly CVX excess-return observations, Feb 2020–Dec 2025: R²={tur['r2']:.9f}, adjusted R²={tur['adj_r2']:.9f}, alpha={tur['alpha']:.9f}, alpha OLS p={tur['alpha_p']:.9f}, incremental OLS F p={tur['nested_f_p']:.9f}, HAC Wald p={tur['hac_wald_p']:.9f}. HAC uses the existing three-lag Bartlett method. These are unadjusted historical replication tests, excluded from primary research families.",
      f"Stored-summary discrepancies: {len(failures)}. See model_replication.csv and stored_coefficient_checks.csv for every numerical comparison and explicit tolerances. Rounded stored TUR values are not assumed exact.",
      '',f"TUR has {metadata['tur_available_n']} nonmissing dated values ({metadata['tur_first']}–{metadata['tur_last']}); O cells are numeric literals with General format. No source, return-unit declaration, construction formula, hyperlink, comment, or external link identifies them. TUR is absent from Factor Data and READ ME. Its model row and coefficients are literals, unlike most spreadsheet regression outputs. The generic regression formula's allX range E:N excludes O, despite the TUR predictor code requesting column 11. The literal result must therefore be independently recomputed; it cannot be justified by that generic formula.",
      'Latest user clarification supersedes the tentative CVX-growth interpretation. TUR uses all 15 stocks: previous-month turnover (STOCKHISTORY volume / yfinance shares outstanding) ranks stocks; this month equal-weighted returns of the five highest minus five lowest form the factor. Each stock used one most-recent shares-outstanding value as a fixed denominator across history. The turnover signal is dimensionless; the factor is a return spread and may be negative. This is user-supplied methodology, not independent source verification. Original fixed shares values, retrieval date, split basis, underlying return type and tie handling remain unresolved. No missing shares observations or portfolio memberships have been inferred. A later-dated snapshot introduces hindsight into historical cross-sectional ranks; lagging volume does not cure this. Exact legacy reconstruction requires the original fixed snapshot. A point-in-time historical-shares version is a different robustness construction, not a silent correction.',
      'src/turnover_factor.py implements the confirmed lagged sorting rule, explicit group size, matching share-basis contract, missing-input handling, deterministic tie breaking and target exclusion. Its tests use synthetic inputs; they do not validate original historical rankings. Previous tur_volume_growth_comparison.csv is retained as a SUPERSEDED diagnostic of an interpretation the user corrected. Its non-match is not evidence against the confirmed portfolio factor.',
      '', '## Correlations and unfinished outputs','',
      f"Audited {len(checks)} CORREL formulas using their exact source ranges. {sum(x['label_mismatch'] for x in checks)} matrix formulas refer to series different from their displayed pair. Several use different end dates. The common-71-month legacy matrix is independently recomputed, including quarantined TUR; it is not independent source validation. The cell inventory retains rounded literal correlation entries and all blanks. Original missing matrix cells are not reconstructed as historical results.",
      'Exposures contains one broken FF5 formula referencing absent DATA and undefined Stock Returns, plus uncomputed extension labels including FF5+VOL+QMJ. These are reported as gaps/placeholders. The dashboard array covers only its first nine models and excludes TUR. Original workbook narrative also omits TUR. No historical data are inferred from these omissions.',
      '', '## Model identity and multiplicity','',metadata['M9']+' (M9). '+metadata['M10']+' (M10).',metadata['test_families'],
      'Separately labeled cached-TUR exploratory fits are available in cached_tur_cross_stock_exploratory.csv and cached_tur_exploratory_report.md. These use the original spread without pretending its historical rankings were reconstructed. TUR15 is a new exploratory family; combined90_sensitivity.csv is a distinct sensitivity family adding TUR15 to original75. Selection after viewing CVX significance is disclosed. Original75/revised75 q-values and primary model tables are unchanged; no TUR hypotheses were silently appended. Leave-one-out TUR remains unavailable.',
      '', '## Presentation consequence','',
      'Existing published-factor and VOL counts remain numerically supported for their explicitly stated families, but the presentation must not imply complete workbook migration or complete factor coverage. TUR replication is an unresolved audit item; it is excluded for lack of provenance, not lack of statistical fit. Existing stock-return validation limitations remain. Updated presentation caveats follow this audit; previous artifacts are archived separately.',
      '', '## Remaining gaps','',
      '- TUR uses fixed most-recent per-stock shares denominators. Original snapshot values/date are missing; future-information risk prevents interpreting the historical construction as a point-in-time factor. A separate historical-shares robustness version needs independent as-of data. Original TUR may include each target in its own factor; LOO TUR cannot be recovered from the cached spread alone.',
      '- TUR stored-output mismatches, if any, shown in model_replication.csv; original coefficients are rounded.',
      '- Uncomputed Exposures FF5+VOL+QMJ label remains outside model configuration; all original missing correlation cells remain explicitly absent.',
      '- Legacy correlations with wrong references/mixed samples are intentionally replaced by consistent matrices, not certified as correct.',
      '- Thirteen stock series still require independent action/price investigation. No final economic or predictive conclusions.']
    (out/'feature_parity_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    w.close();cached.close()
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    return metadata


if __name__=='__main__':
    import yaml
    root=Path(__file__).resolve().parents[1]
    print(json.dumps(audit(root,yaml.safe_load((root/'config.yaml').read_text())),indent=2,default=str))
