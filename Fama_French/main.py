"""Single-command, offline-reproducible Fama–French research pipeline."""
from pathlib import Path
import argparse
import importlib.metadata
import json
import platform
import time
import numpy as np
import pandas as pd
import yaml
from statsmodels.stats.multitest import multipletests

from src.data_loader import snapshot_inputs, inspect_sources, load_legacy, sha256
from src.data_validation import coverage, require_complete
from src.factors import integrate_factors
from src.returns import load_total_returns, price_returns, excess_returns, audit_workbook_months
from src.volume_factor import construct_volume, volume_family
from src.regression import replicate_legacy, run_suite, fit_model, conditional_test, hac_bandwidth
from src.diagnostics import residual_diagnostics, factor_diagnostics, rolling_stability, forecast_suite
from src.reporting import extension_summary, export_workbook, write_source_report, write_research_report
from src.visualization import create_charts
from src.independent_validation import run_independent_validation


def write_json(path,data):
    path.write_text(json.dumps(data,indent=2,default=str,ensure_ascii=True),encoding='utf-8')


def execute(root,config):
    begin = time.perf_counter()
    out = root / config['output']['directory']
    processed = root / config['output']['processed']
    for p in [out/'tables',out/'reports',out/'charts',processed]: p.mkdir(parents=True,exist_ok=True)
    tables = {}
    validation = {}
    quality_gate=None
    def table(name,frame,index=False):
        if quality_gate is not None and name not in ['factor_correlation','model_rankings'] and ('stock' in frame or 'factor' in frame):
            frame=frame.copy()
            frame['analysis_status']=quality_gate['status']
            frame['final_conclusions_permitted']=quality_gate['final_conclusions_permitted']
        frame.to_csv(out/'tables'/f'{name}.csv',index=index,float_format='%.12g')
        tables[name] = frame.reset_index() if index else frame
        return frame
    def clean(name,frame):
        frame.to_csv(processed/f'{name}.csv',index=True,index_label='month',float_format='%.12g')

    print('Phase 1: inspecting and importing immutable source files',flush=True)
    manifest = snapshot_inputs(root,config['inputs'])
    write_json(out/'reports/source_manifest.json',manifest)
    inventory = inspect_sources(root,config['inputs'])
    write_json(out/'reports/source_inventory.json',inventory)
    legacy = load_legacy(root/config['inputs']['workbook'],config['tickers'])
    factors,source_comparison,cover,provenance = integrate_factors(root,config,legacy)
    table('factor_source_comparison',source_comparison)
    table('source_coverage',cover)
    clean('factors_published_decimal',factors)
    for name,key in [('workbook_prices_observed','prices'),('workbook_volumes_observed','volumes'),
                      ('workbook_returns_cached_price','returns'),('workbook_factors_cached','factors'),
                      ('workbook_cvxs_regression_cached','regression')]:
        clean(name,legacy[key])
    validation['source_inventory'] = 'pass: all five inputs inspected, all sheets inventoried, headers discovered by content'
    validation['factor_units'] = 'pass: French /100, AQR percentage formats imply decimal storage, LIQ fourth column agrees with legacy'
    validation['source_duplicates'] = 'pass: duplicate monthly keys rejected'

    print('Phase 2: reproducing nine historical CVX regressions',flush=True)
    replication = table('cvx_legacy_replication',replicate_legacy(legacy,config))
    if not replication.passed.all():
        write_json(out/'reports/validation.json',{'legacy_replication':'FAILED'})
        raise ValueError('Historical CVX replication failed; see cvx_legacy_replication.csv')
    validation['legacy_replication'] = dict(status='pass',models=len(replication),
       max_r2_error=float(replication.error_r2.abs().max()),max_adj_r2_error=float(replication.error_adj_r2.abs().max()),
       tolerance=2e-8,n=int(replication.n.iloc[0]))
    reconstructed,legacy_weights = construct_volume(legacy['prices']*legacy['volumes'],legacy['returns'],config['volume']['group_size'])
    check = pd.concat([reconstructed.rename('reconstructed'),legacy['cached_vol'].rename('cached')],axis=1).dropna()
    check['error'] = check.reconstructed-check.cached
    table('legacy_volume_replication',check,index=True)
    if check.error.abs().max()>2e-10: raise ValueError('Legacy VOL replication failed')
    validation['volume_replication'] = dict(status='pass',n=len(check),max_absolute_error=float(check.error.abs().max()),tolerance=2e-10)
    price_check = price_returns(legacy['prices']).sub(legacy['returns']).abs().max().max()
    if price_check>2e-10: raise ValueError('Cached stock returns do not match workbook prices')
    validation['cached_price_return_formulas'] = dict(status='pass',max_absolute_error=float(price_check))

    print('Phase 3: validating adjusted returns and lagged volume portfolios',flush=True)
    total,adjusted,daily_dv,daily = load_total_returns(root/config['inputs']['total_returns'],config['tickers'])
    market_manifest = json.loads((root/config['inputs']['total_returns']/'provenance.json').read_text())
    for ticker,entry in market_manifest.items():
        if sha256(root/config['inputs']['total_returns']/f'{ticker}.csv')!=entry['sha256']:
            raise ValueError(f'Market cache changed: {ticker}')
    print('Phase 3 validation gate: independent prices, actions and fresh official factors',flush=True)
    factors,cash_returns,quality_gate,quality_evidence=run_independent_validation(root,config,legacy,factors,daily)
    # Preserve the former adjusted-close methodology and explicitly select the new cash-reinvestment method.
    clean('stock_returns_adjusted_close_previous_method',total)
    total=cash_returns
    clean('factors_published_decimal',factors)
    print(f'Data quality: {quality_gate["status"]}; final conclusions permitted: {quality_gate["final_conclusions_permitted"]}',flush=True)
    requested = pd.period_range(config['sample']['start'],config['sample']['end'],freq='M',name='month')
    require_complete(total,requested,'Primary total returns')
    published_cols = [c for c in config['models']['M9'] if c!='VOL']+['RF']
    require_complete(factors[published_cols],requested,'Primary factors')
    excess = excess_returns(total,factors.RF)
    month_audit,suspect = audit_workbook_months(legacy['prices'],legacy['volumes'],daily)
    table('workbook_market_monthly_audit',month_audit)
    ranking_dv = (legacy['prices']*legacy['volumes']).copy()
    ranking_dv.loc[ranking_dv.index.intersection(suspect)] = np.nan
    ranking_dv.to_csv(root/config['verification']['validated_directory']/'dollar_volume_workbook_audited.csv',index_label='month',float_format='%.12g')
    vol,loo,weights = volume_family(ranking_dv,total,config['volume']['group_size'])
    require_complete(pd.concat([vol,loo.add_prefix('LOO_')],axis=1),requested,'Primary volume factors')
    clean('stock_returns_total_proxy',total)
    clean('stock_excess_returns_total_proxy',excess)
    clean('stock_adjusted_closes',adjusted)
    clean('volume_original_price_replication',reconstructed)
    clean('volume_original_total_return',vol)
    clean('volume_leave_one_out_total_return',loo)
    clean('volume_portfolio_weights_original',weights)
    clean('dollar_volume_monthly_workbook',legacy['prices']*legacy['volumes'])
    clean('dollar_volume_validated_ranking_signal',ranking_dv)
    clean('dollar_volume_daily_sum_vendor',daily_dv)
    joined = factors.copy(); joined['VOL'] = vol
    clean('factors_with_original_vol',joined)
    clean('primary_common_panel',pd.concat([excess.add_prefix('excess_'),joined,loo.add_prefix('VOL_LOO_')],axis=1).reindex(requested))
    comparisons = []
    for ticker in config['tickers']:
        d = daily[ticker]
        index = d.index.to_period('M')
        close = d.Close.groupby(index).last()
        shares = d.Volume.groupby(index).sum(min_count=1)
        pair = pd.concat([close.rename('vendor'),legacy['prices'][ticker].rename('workbook')],axis=1).dropna()
        differences = total[ticker].reindex(requested)-legacy['returns'][ticker].reindex(requested)
        compar = dict(stock=ticker,overlap_months=len(pair),
              mean_close_absolute_error_usd=float(abs(pair.vendor-pair.workbook).mean()),
              max_close_absolute_error_usd=float(abs(pair.vendor-pair.workbook).max()),
              primary_max_close_absolute_error_usd=float(abs((pair.vendor-pair.workbook).reindex(requested)).max()),
              max_volume_relative_error=float(abs(shares/legacy['volumes'][ticker]-1).dropna().max()),
              mean_total_minus_workbook_price_return=float(differences.mean()),
              max_total_minus_workbook_price_return=float(differences.max()),
              suspect_cached_months=','.join(map(str,suspect)),
              dividends_observations=int(d.Dividends.gt(0).sum()),split_observations=int(d['Stock Splits'].gt(0).sum()))
        comparisons.append(compar)
    table('return_methodology_comparison',pd.DataFrame(comparisons))
    action_rows = []
    for ticker,d in daily.items():
        sub = d.loc[d.Dividends.ne(0)|d['Stock Splits'].ne(0),['Dividends','Stock Splits']].copy()
        sub['stock'] = ticker
        action_rows.append(sub.reset_index(names='date'))
    table('corporate_actions',pd.concat(action_rows,ignore_index=True))
    common = pd.concat([excess,joined[config['models']['M9']],loo.add_prefix('loo_')],axis=1).loc[config['sample']['start']:config['sample']['available_end']].dropna().index
    common_end = str(common.max())
    availability = dict(primary_start=config['sample']['start'],primary_end=config['sample']['end'],primary_n=len(requested),
        common_start=str(common.min()),common_end=common_end,common_n=len(common),
        excluded_workbook_signal_months=list(map(str,suspect)),
        extension_status='No longer complete common sample is supported by the available liquidity observations.' if common.max()<=requested.max()
           else f'Updated observations support a separately reported extended common sample through {common_end}.')
    write_json(out/'reports/sample_availability.json',availability)
    validation['primary_alignment'] = dict(status='pass',n=len(requested),stocks=len(config['tickers']),missing_factor_values=0,missing_stock_values=0)
    validation['market_cache_hashes'] = 'pass: 15 cached vendor series match retrieval hashes'
    validation['updated_factor_hashes'] = 'pass: official FF5 and liquidity snapshots verified against recorded download hashes'
    validation['workbook_month_audit'] = dict(suspect_months=list(map(str,suspect)),
             rule='Exclude ranking signal when all 15 closes differ from vendor month-end Close by more than USD 0.02; raw cached observations retained')
    validation['excess_returns'] = 'pass: total-return proxy minus same-month French RF, no implicit zero RF'
    validation['independent_data_quality_gate']=quality_gate
    validation['selected_stock_return_method']='Daily cash dividends reinvested at ex-date close, compounded monthly on split-normalized basis'
    write_source_report(out/'reports/source_inspection.md',inventory,cover,source_comparison,provenance,availability)

    print('Phase 4: fitting all stocks and model specifications',flush=True)
    results,coefficients,residuals = [],[],[]
    primary_fits = None
    primary_result = None
    primary_coeff = None
    for label,ret,fact,original,loov in [('legacy_price',excess_returns(legacy['returns'],legacy['factors'].RF),
                                        legacy['factors'],reconstructed,volume_family(legacy['prices']*legacy['volumes'],legacy['returns'],5)[1]),
                                       ('total_return',excess,factors,vol,loo)]:
        r,c,e,fits = run_suite(ret,fact,original,loov,config,config['sample']['start'],config['sample']['end'],
                              'common_primary',label,common=True)
        for frame in [r,c,e]:
            frame['analysis_status']=quality_gate['status']
            frame['final_conclusions_permitted']=quality_gate['final_conclusions_permitted']
        results.append(r); coefficients.append(c); residuals.append(e)
        if label=='total_return': primary_result,primary_coeff,primary_fits = r,c,fits
    if common.max()>requested.max():
        r,c,e,_ = run_suite(excess,factors,vol,loo,config,config['sample']['start'],common_end,'common_extended','total_return',common=True)
        results.append(r);coefficients.append(c);residuals.append(e)
    if config['sample']['maximum_available']:
        r,c,e,_ = run_suite(excess,factors,vol,loo,config,config['sample']['start'],config['sample']['available_end'],
                            'maximum_available','total_return',common=False)
        results.append(r);coefficients.append(c);residuals.append(e)
    all_results = table('regression_results',pd.concat(results,ignore_index=True))
    all_coeff = table('coefficients',pd.concat(coefficients,ignore_index=True))
    table('fitted_and_residuals',pd.concat(residuals,ignore_index=True))
    for metric in ['r2','adj_r2','delta_r2','delta_adj_r2','hac_wald_p','nested_f_p']:
        table(f'primary_{metric}',primary_result.pivot(index='stock',columns='model',values=metric).reindex(config['tickers']).reindex(columns=config['models']),index=True)
    rank = primary_result.pivot(index='stock',columns='model',values='adj_r2').rank(axis=1,ascending=False,method='min')
    table('model_rankings',rank.reindex(config['tickers']).reindex(columns=config['models']),index=True)
    ext,summary,industries = extension_summary(primary_result)
    table('individual_extensions',ext); table('extension_summary',summary); table('industry_summary',industries)
    exposures = primary_coeff.query("model == 'M10' and covariance == 'HAC' and factor != 'alpha'").copy()
    exposures['coefficient_q_BH_150'] = multipletests(exposures.p,method='fdr_bh')[1]
    table('factor_exposures_hac',exposures)
    a = dict(primary=primary_result,primary_coefficients=primary_coeff,fits=primary_fits,extensions=ext,
             extension_summary=summary,industry_summary=industries,replication=replication,source_comparison=source_comparison,
             quality_gate=quality_gate)

    print('Phase 5: robustness, diagnostics, rolling estimates and forecasts',flush=True)
    correlation,vif,spanning = factor_diagnostics(joined[config['models']['M9']].reindex(requested),config['models']['M1'])
    table('factor_correlation',correlation,index=True);table('vif',vif);table('factor_spanning',spanning)
    diagnostic = table('residual_diagnostics',residual_diagnostics(primary_fits))
    conditional = []
    hac_sensitivity = []
    for (ticker,model),fit in primary_fits.items():
        if model in ['M9','M10']:
            for terms in [['LIQ'],['VOL'],['LIQ','VOL']]:
                conditional.append(dict(stock=ticker,model=model,terms=','.join(terms),
                        **conditional_test(fit,terms,hac_bandwidth(int(fit.nobs)))))
        if model!='M1':
            terms = [t for t in fit.params.index if t not in ['const']+config['models']['M1']]
            for lag in config['inference']['hac_sensitivity_lags']:
                hac_sensitivity.append(dict(stock=ticker,model=model,hac_lags=lag,**conditional_test(fit,terms,lag)))
    conditional = pd.DataFrame(conditional)
    conditional['hac_q_BH_90'] = multipletests(conditional.hac_wald_p,method='fdr_bh')[1]
    table('conditional_tests',conditional); table('hac_lag_sensitivity',pd.DataFrame(hac_sensitivity))
    volume_rows,loo_weight_rows = [],[]
    alt_size = config['volume']['alternative_group_size']
    for ticker in config['tickers']:
        loo5,w = construct_volume(ranking_dv,total,5,ticker)
        if w[ticker].ne(0).any(): raise ValueError('Leave-one-out factor contains target')
        wf = w.reindex(requested).copy(); wf['target'] = ticker
        loo_weight_rows.append(wf.reset_index())
        variants = {'original':vol,'leave_one_out_5':loo5,
            'leave_one_out_4':construct_volume(ranking_dv,total,alt_size,ticker)[0],
            'daily_dollar_leave_one_out_5':construct_volume(daily_dv,total,5,ticker)[0]}
        for name,v in variants.items():
            x = factors[config['models']['M1']].reindex(requested).copy(); x['VOL'] = v.reindex(requested)
            r,_,_ = fit_model(excess[ticker].reindex(requested),x,config['models']['M1'])
            volume_rows.append(dict(stock=ticker,variant=name,**r))
    vtable = pd.DataFrame(volume_rows)
    vtable['hac_q_variant'] = vtable.groupby('variant').hac_wald_p.transform(lambda s:multipletests(s,method='fdr_bh')[1])
    vtable['hac_q_BH_60'] = multipletests(vtable.hac_wald_p,method='fdr_bh')[1]
    table('volume_sensitivity',vtable)
    # A comparable 75-test family replaces original VOL with LOO VOL, leaving other tests fixed.
    corrected_extensions = ext[ext.factor.ne('VOL')].copy()
    replacement = vtable[vtable.variant.eq('leave_one_out_5')].copy()
    replacement['factor'],replacement['model'] = 'VOL_LOO','M6_LOO'
    replacement['industry'] = replacement.stock.map(config['industries'])
    corrected_extensions = pd.concat([corrected_extensions,replacement],ignore_index=True)
    corrected_extensions['hac_q_BH_revised75'] = multipletests(corrected_extensions.hac_wald_p,method='fdr_bh')[1]
    corrected_extensions['hac_q_BY_revised75'] = multipletests(corrected_extensions.hac_wald_p,method='fdr_by')[1]
    table('individual_extensions_revised_volume',corrected_extensions)
    pd.concat(loo_weight_rows,ignore_index=True).to_csv(processed/'volume_leave_one_out_weights.csv',index=False)
    rolling,stability = [],[]
    for ticker in config['tickers']:
        for model in ['M1','M10']:
            x = joined[config['models'][model]].reindex(requested).copy()
            if model=='M10': x['VOL'] = loo[ticker].reindex(requested)
            rr,ss = rolling_stability(excess[ticker].reindex(requested),x,config['forecast']['rolling_window'])
            rr['stock'],rr['model'] = ticker,model
            ss['stock'],ss['model'] = ticker,model
            rolling.append(rr);stability.append(ss)
    rolling = table('rolling_coefficients',pd.concat(rolling,ignore_index=True))
    stability = table('expanding_stability',pd.concat(stability,ignore_index=True))
    forecast,forecast_detail = (forecast_suite(excess,factors,vol,loo,config,requested)
        if config['forecast']['enabled'] else (pd.DataFrame(),pd.DataFrame()))
    table('forecast_summary',forecast);table('forecast_predictions',forecast_detail)
    a.update(correlation=correlation,vif=vif,spanning=spanning,residual_diagnostics=diagnostic,volume_sensitivity=vtable,
             rolling=rolling,stability=stability,forecast_summary=forecast,conditional_tests=conditional,
             corrected_extensions=corrected_extensions)
    validation['leave_one_out'] = 'pass: target has zero portfolio weight for every month and all 15 targets'
    validation['regression_outputs'] = dict(status='pass',rows=len(all_results),primary_stock_model_pairs=len(primary_result),
            coefficient_rows=len(all_coeff),primary_n_values=sorted(primary_result.n.unique().tolist()))

    print('Phase 6: rendering figures, result workbook and research report',flush=True)
    chart_files = create_charts(out/'charts',config,a)
    write_research_report(out/'reports/research_report.md',config,a,availability)
    workbook_tables = {
      'Validation status':pd.DataFrame({'status':[quality_gate['status']],'final_conclusions_permitted':[quality_gate['final_conclusions_permitted']],
          'qualification':['Incomplete independent corporate-action coverage; see independent_data_validation.md before interpreting results.']}),
      'Source classifications':quality_evidence['independent_source_classifications'],
      'Summary':summary,'Primary models':primary_result,'Legacy CVX check':replication,'Factor exposures HAC':exposures,
      'All models and samples':all_results,'All coefficients':all_coeff,'Volume sensitivity':vtable,
      'Revised VOL hypotheses':corrected_extensions,
      'Conditional LIQ VOL':conditional,'Factor correlations':correlation.reset_index(),
      'VIF':vif,'Factor spanning':spanning,'Diagnostics':diagnostic,'Industry comparisons':industries,
      'Forecast summary':forecast,'Return comparison':tables['return_methodology_comparison'],
      'Source coverage':cover,'Source comparisons':source_comparison,
      'Readme':pd.DataFrame({'topic':['Calculation engine','Sample','Returns','VOL','Inference','FDR','Interpretation','Data sources'],
                            'notes':['Finished table snapshots computed in Python. Run python main.py to refresh.',
                              'Primary: Feb 2020-Dec 2025, 71 monthly observations, all 15 stocks.',
                              'PROVISIONAL daily cash-reinvestment total return minus French RF; independent action coverage incomplete.',
                              'M9 original top-five minus bottom-five; M10 target leave-one-out, five names per leg.',
                              'OLS F tests and HAC chi-square Wald tests are separate. Coefficient intervals use t.',
                              'Individual family: 75 tests; all extensions: 135; each sample/type separate. See CSV column names.',
                              'In-sample association is not prediction or economic significance. Selected stocks and short sample.',
                              'French, AQR, Pastor-Stambaugh and Yahoo Finance. Source manifests and citations in reports.']})}
    export_workbook(out/'research_results.xlsx',workbook_tables)
    for entry in manifest:
        if sha256(root/entry['path'])!=entry['sha256']: raise ValueError('Original source modified')
    validation['original_files_unchanged'] = 'pass: SHA-256 matches before and after all processing'
    validation['charts'] = dict(status='generated',files=chart_files)
    validation['elapsed_seconds'] = round(time.perf_counter()-begin,2)
    validated_path=root/config['verification']['validated_directory']
    quality_gate['validated_files']={str(p.relative_to(root)):sha256(p) for p in sorted(validated_path.glob('*.csv'))}
    write_json(validated_path/'provenance.json',quality_gate)
    write_json(out/'reports/data_quality_gate.json',quality_gate)
    write_json(out/'reports/validation.json',validation)
    packages = ['pandas','numpy','scipy','statsmodels','matplotlib','seaborn','openpyxl','pytest','PyYAML','requests','yfinance']
    versions = {p:importlib.metadata.version(p) for p in packages}
    write_json(out/'reports/run_environment.json',dict(python=platform.python_version(),packages=versions,config_sha256=sha256(root/'config.yaml')))
    print(f'Finished: {len(primary_result)} primary stock/model fits, {len(all_results)} fits across all samples, '
          f'{len(chart_files)//len(config["output"]["formats"])} figures. Elapsed {time.perf_counter()-begin:.1f}s.',flush=True)
    print('Research report: outputs/reports/research_report.md',flush=True)
    from src.feature_parity import audit as audit_feature_parity
    audit_feature_parity(root,config)
    return a


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='config.yaml',help='Config relative to project root')
    parser.add_argument('--download',action='store_true',help='Explicitly fetch absent market snapshots and check official factor updates')
    parser.add_argument('--verify-download',action='store_true',help='Create fresh immutable academic/Nasdaq validation snapshot before estimation')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    config = yaml.safe_load((root/args.config).read_text(encoding='utf-8'))
    if args.download:
        from src.retrieval import download_data
        download_data(root,config)
    if args.verify_download:
        from src.source_retrieval import fetch_verification_sources
        fetch_verification_sources(root,config)
    execute(root,config)
