"""OLS estimates, matched-sample nested F tests and distinct HAC Wald tests."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from .data_validation import require_complete


def hac_bandwidth(n):
    return int(np.floor(4*(n/100)**(2/9)))


def fit_model(y, x, baseline, hac_lags=None):
    data = pd.concat([y.rename('__y'),x],axis=1).dropna()
    if len(data)<=len(x.columns)+2:
        raise ValueError('Insufficient regression degrees of freedom')
    if not np.isfinite(data.to_numpy()).all():
        raise ValueError('Nonfinite regression input')
    if isinstance(data.index,pd.PeriodIndex) and (np.diff(data.index.asi8)!=1).any():
        raise ValueError('Nonconsecutive monthly observations: HAC requires a regular sample')
    design = sm.add_constant(data[x.columns],has_constant='add')
    if np.linalg.matrix_rank(design)<design.shape[1]:
        raise ValueError('Rank-deficient regression design')
    fit = sm.OLS(data['__y'],design,missing='raise').fit()
    base = sm.OLS(data['__y'],sm.add_constant(data[baseline],has_constant='add'),missing='raise').fit()
    lags = hac_bandwidth(len(data)) if hac_lags is None else int(hac_lags)
    robust = fit.get_robustcov_results(cov_type='HAC',maxlags=lags,kernel='bartlett',use_correction=True,use_t=True)
    additions = [c for c in x.columns if c not in baseline]
    f_stat, f_p, f_df, w_stat, w_p = [np.nan]*5
    if additions:
        f_stat,f_p,f_df = fit.compare_f_test(base)
        restriction = np.zeros((len(additions),len(fit.params)))
        for row,factor in enumerate(additions):
            restriction[row,design.columns.get_loc(factor)] = 1
        wald = robust.wald_test(restriction,use_f=False,scalar=True)
        w_stat,w_p = float(wald.statistic),float(wald.pvalue)
    result = dict(n=int(fit.nobs),baseline_n=int(base.nobs),start=str(data.index.min()),end=str(data.index.max()),
        factors=','.join(x.columns),k=len(x.columns),r2=fit.rsquared,adj_r2=fit.rsquared_adj,
        alpha=float(fit.params.iloc[0]),alpha_p=float(fit.pvalues.iloc[0]),alpha_hac_p=float(robust.pvalues[0]),
        residual_std=np.sqrt(fit.ssr/fit.df_resid),residual_sample_std=np.std(fit.resid,ddof=1),
        delta_r2=fit.rsquared-base.rsquared,delta_adj_r2=fit.rsquared_adj-base.rsquared_adj,
        baseline_r2=base.rsquared,baseline_adj_r2=base.rsquared_adj,
        nested_f=float(f_stat),nested_f_p=float(f_p),nested_df=int(f_df) if additions else 0,
        hac_wald_chi2=w_stat,hac_wald_p=w_p,hac_wald_df=len(additions),hac_lags=lags,
        aic=fit.aic,bic=fit.bic,df_resid=int(fit.df_resid),condition_number=fit.condition_number)
    coefficients = []
    for covariance,res in [('OLS',fit),('HAC',robust)]:
        intervals = np.asarray(res.conf_int(alpha=.05))
        for j,name in enumerate(design.columns):
            coefficients.append(dict(covariance=covariance,factor='alpha' if name=='const' else name,
               beta=float(np.asarray(res.params)[j]),se=float(np.asarray(res.bse)[j]),
               t=float(np.asarray(res.tvalues)[j]),p=float(np.asarray(res.pvalues)[j]),
               ci_low=intervals[j,0],ci_high=intervals[j,1]))
    return result,coefficients,fit


def replicate_legacy(legacy, config):
    frame = legacy['regression'].loc[config['sample']['start']:config['sample']['end']]
    saved = legacy['saved']
    comparisons = []
    for i,(model,factors) in enumerate(list(config['models'].items())[:9]):
        result,_,_ = fit_model(frame['CVX'],frame[factors],config['models']['M1'])
        s = saved.iloc[i]
        pairs = [('r2','R²'),('adj_r2','Adjusted R²'),('alpha','Monthly Alpha'),('alpha_p','Alpha p-value')]
        row = dict(model=model,n=result['n'],expected_n=int(s['N']),passed=result['n']==int(s['N']))
        for metric,label in pairs:
            row[metric],row[f'expected_{metric}'] = result[metric],float(s[label])
            row[f'error_{metric}'] = result[metric]-float(s[label])
            row['passed'] &= abs(row[f'error_{metric}']) < 2e-8
        if model!='M1':
            row['nested_f_p'] = result['nested_f_p']
            row['expected_nested_f_p'] = float(s['Incremental F-test p-value'])
            row['passed'] &= abs(row['nested_f_p']-row['expected_nested_f_p'])<2e-8
        comparisons.append(row)
    return pd.DataFrame(comparisons)


def apply_fdr(results):
    results = results.copy()
    for family,mask in [('individual',results.model.isin(['M2','M3','M4','M5','M6'])),
                        ('all_extensions',results.model.ne('M1'))]:
        for pcol in ['nested_f_p','hac_wald_p']:
            valid = mask & results[pcol].notna()
            for method,code in [('BH','fdr_bh'),('BY','fdr_by')]:
                col = f'{pcol}_{family}_{method}'
                results[col] = np.nan
                if valid.any():
                    results.loc[valid,col] = multipletests(results.loc[valid,pcol],method=code)[1]
    return results


def run_suite(returns,factors,original_vol,loo_vol,config,start,end,sample,return_type,common=True):
    models = config['models']
    full_factors = factors.copy()
    full_factors['VOL'] = original_vol
    required = pd.concat([returns,full_factors[list(models['M9'])],loo_vol.add_prefix('loo_')],axis=1).loc[start:end]
    if common and sample=='common_primary':
        require_complete(required,pd.period_range(start,end,freq='M'),'common primary')
    common_index = required.dropna().index
    if common and len(common_index)==0:
        raise ValueError('No common regression sample')
    rows,coef_rows,resid_rows,fits = [],[],[],{}
    for ticker in config['tickers']:
        for model,columns in models.items():
            x = full_factors[columns].copy()
            variant = 'original'
            if model==config['volume']['robustness_model']:
                x['VOL'] = loo_vol[ticker]
                variant = 'leave_one_out_5'
            ix = common_index if common else pd.concat([returns[ticker],x],axis=1).loc[start:end].dropna().index
            result,coefficients,fit = fit_model(returns[ticker].reindex(ix),x.reindex(ix),models['M1'],config['inference']['hac_lags'])
            keys = dict(return_type=return_type,sample=sample,stock=ticker,industry=config['industries'][ticker],model=model,vol_variant=variant)
            rows.append({**keys,**result})
            coef_rows.extend([{**keys,**c} for c in coefficients])
            fits[(ticker,model)] = fit
            resid_rows.extend([dict(**keys,month=str(m),actual=float(fit.model.endog[i]),fitted=float(fit.fittedvalues.iloc[i]),
                                    residual=float(fit.resid.iloc[i])) for i,m in enumerate(fit.resid.index)])
    return apply_fdr(pd.DataFrame(rows)),pd.DataFrame(coef_rows),pd.DataFrame(resid_rows),fits


def conditional_test(fit,terms,lags):
    r = np.zeros((len(terms),len(fit.params)))
    for i,term in enumerate(terms):
        r[i,fit.params.index.get_loc(term)] = 1
    robust = fit.get_robustcov_results(cov_type='HAC',maxlags=lags,use_correction=True,use_t=True)
    return dict(ols_f_p=float(fit.f_test(r).pvalue),hac_wald_p=float(robust.wald_test(r,use_f=False,scalar=True).pvalue))
