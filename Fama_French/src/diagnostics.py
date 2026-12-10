"""Diagnostics and explicitly lagged exploratory forecasts."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import jarque_bera
from statsmodels.stats.diagnostic import acorr_ljungbox, het_breuschpagan, breaks_cusumolsresid
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson
from .regression import hac_bandwidth, fit_model


def residual_diagnostics(fits):
    rows = []
    for (stock,model),fit in fits.items():
        lags = [min(6,int(fit.nobs)//5),min(12,int(fit.nobs)//4)]
        lb = acorr_ljungbox(fit.resid,lags=lags,return_df=True)
        bp = het_breuschpagan(fit.resid,fit.model.exog)
        jb = jarque_bera(fit.resid)
        cusum = breaks_cusumolsresid(fit.resid,ddof=len(fit.params))
        influence = fit.get_influence()
        rows.append(dict(stock=stock,model=model,durbin_watson=durbin_watson(fit.resid),
            ljung_box_lag1=lags[0],ljung_box_p1=lb.lb_pvalue.iloc[0],
            ljung_box_lag2=lags[1],ljung_box_p2=lb.lb_pvalue.iloc[1],bp_lm_p=bp[1],
            jarque_bera_p=jb.pvalue,cusum_p=cusum[1],max_cooks_d=influence.cooks_distance[0].max(),
            max_leverage=influence.hat_matrix_diag.max()))
    return pd.DataFrame(rows)


def factor_diagnostics(factors,baseline):
    x = factors.dropna()
    design = sm.add_constant(x,has_constant='add')
    vif = pd.DataFrame([dict(factor=c,vif=variance_inflation_factor(design.to_numpy(),i))
                        for i,c in enumerate(design.columns) if c!='const'])
    span = []
    for col in [c for c in x if c not in baseline]:
        result,coeff,_ = fit_model(x[col],x[baseline],baseline)
        span.append(dict(factor=col,ff5_spanning_r2=result['r2'],residual_std=result['residual_std'],
                         alpha=result['alpha'],alpha_hac_p=result['alpha_hac_p']))
    return x.corr(),vif,pd.DataFrame(span)


def expanding_forecast(y,x,initial_train=48,lag=2):
    if lag<1:
        raise ValueError('Predictive factors must be lagged')
    full = pd.period_range(min(y.index.min(),x.index.min()),max(y.index.max(),x.index.max()),freq='M')
    shifted = x.reindex(full).shift(lag)
    frame = pd.concat([y.reindex(full).rename('__y'),shifted],axis=1).dropna()
    design = sm.add_constant(frame[x.columns],has_constant='add')
    rows = []
    for i in range(initial_train,len(frame)):
        train_x,train_y = design.iloc[:i],frame['__y'].iloc[:i]
        if np.linalg.matrix_rank(train_x)<train_x.shape[1]:
            raise ValueError('Rank deficient forecast training data')
        fit = sm.OLS(train_y,train_x).fit()
        rows.append(dict(month=frame.index[i],actual=frame['__y'].iloc[i],
            prediction=float(design.iloc[i].to_numpy()@fit.params.to_numpy()),
            historical_mean=float(train_y.mean()),train_end=frame.index[i-1],factor_date=frame.index[i]-lag,
            train_n=len(train_y)))
    return pd.DataFrame(rows).set_index('month') if rows else pd.DataFrame()


def forecast_suite(returns,factors,vol,loo,config,index):
    predictions,summaries = [],[]
    for ticker in config['tickers']:
        for model,columns in config['models'].items():
            x = factors.copy()
            x['VOL'] = loo[ticker] if model=='M10' else vol
            # Restrict information dates first, ensuring identical evaluation windows across models.
            forecast = expanding_forecast(returns[ticker].reindex(index),x[columns].reindex(index),
                       config['forecast']['initial_train'],config['forecast']['factor_lag'])
            if forecast.empty:
                continue
            error = forecast.actual-forecast.prediction
            bench = forecast.actual-forecast.historical_mean
            summaries.append(dict(stock=ticker,model=model,n=len(forecast),start=str(forecast.index.min()),end=str(forecast.index.max()),
                 rmse=np.sqrt(np.mean(error**2)),mae=np.mean(abs(error)),mean_benchmark_rmse=np.sqrt(np.mean(bench**2)),
                 oos_r2_vs_mean=1-np.sum(error**2)/np.sum(bench**2)))
            f = forecast.reset_index()
            f['stock'],f['model'] = ticker,model
            predictions.append(f)
    summary = pd.DataFrame(summaries)
    if len(summary):
        base = summary[summary.model.eq('M1')].set_index('stock').rmse
        summary['rmse_change_vs_M1'] = summary.rmse-summary.stock.map(base)
    return summary,pd.concat(predictions,ignore_index=True) if predictions else pd.DataFrame()


def rolling_stability(y,x,window=48):
    frame = pd.concat([y.rename('__y'),x],axis=1).dropna()
    rolling,expanding = [],[]
    for i in range(window,len(frame)+1):
        sub = frame.iloc[i-window:i]
        fit = sm.OLS(sub['__y'],sm.add_constant(sub[x.columns],has_constant='add')).fit()
        hac = fit.get_robustcov_results(cov_type='HAC',maxlags=hac_bandwidth(window),use_correction=True,use_t=True)
        ci = np.asarray(hac.conf_int())
        for j,term in enumerate(fit.params.index):
            rolling.append(dict(month=str(sub.index[-1]),factor=term,beta=fit.params.iloc[j],ci_low=ci[j,0],ci_high=ci[j,1],n=window))
        ex = frame.iloc[:i]
        ef = sm.OLS(ex['__y'],sm.add_constant(ex[x.columns],has_constant='add')).fit()
        expanding.append(dict(month=str(ex.index[-1]),n=i,adj_r2=ef.rsquared_adj,alpha=ef.params.iloc[0]))
    return pd.DataFrame(rolling),pd.DataFrame(expanding)
