"""Lagged turnover-sorted return spreads; requires supplied shares history."""
import numpy as np
import pandas as pd
from .volume_factor import construct_volume


def construct_turnover(volumes,shares,returns,*,group_size,volume_basis,shares_basis,exclude=None):
    """Equal-weight high-minus-low return spread using previous-month V/S.

    Both share quantities must use the same split basis. Inputs must be monthly
    and historically available at portfolio formation; the caller must validate
    that provenance. Missing shares are never filled or replaced with current
    values. Declared basis equality is a contract, not independent verification.
    Exclusion precedes sorting, keeping group_size on each side.
    """
    if not volume_basis or volume_basis=='unknown' or volume_basis!=shares_basis:
        raise ValueError('Volume and shares must have the same documented share basis')
    if not all(isinstance(x.index,pd.PeriodIndex) and x.index.freqstr=='M' for x in [volumes,shares,returns]):
        raise ValueError('Monthly PeriodIndex required')
    if any(x.index.has_duplicates or x.columns.has_duplicates for x in [volumes,shares,returns]):
        raise ValueError('Duplicate dates or stocks')
    if set(volumes.columns)!=set(shares.columns) or set(volumes.columns)!=set(returns.columns):
        raise ValueError('Identical stock universe required')
    if not isinstance(group_size,int) or isinstance(group_size,bool) or group_size<1:
        raise ValueError('Positive integer group size required')
    if (shares.le(0)&shares.notna()).any().any():
        raise ValueError('Shares outstanding must be positive')
    if (volumes.lt(0)&volumes.notna()).any().any():
        raise ValueError('Volume must be nonnegative')
    if any(np.isinf(x.to_numpy(dtype=float)).any() for x in [volumes,shares,returns]):
        raise ValueError('Infinite input')
    turnover=volumes.div(shares.reindex(index=volumes.index,columns=volumes.columns))
    # Common portfolio engine performs the one-month lag and target exclusion.
    factor,weights=construct_volume(turnover,returns,group_size,exclude)
    factor.name='TUR_LOO' if exclude is not None else 'TUR'
    return factor,weights


def analyze_cached_tur(root,config,destination):
    """Explicit exploratory associations with unverified cached TUR, not rebuilt TUR.

    Keeps all existing hypotheses/results unchanged. The 90-test table is a new
    sensitivity family (original75 plus TUR15), not a replacement for original75.
    """
    from pathlib import Path
    from statsmodels.stats.multitest import multipletests
    from .data_loader import load_legacy
    from .regression import fit_model
    root=Path(root);out=Path(destination);out.mkdir(parents=True,exist_ok=True)
    def read(path):
        d=pd.read_csv(root/path,index_col=0);d.index=pd.PeriodIndex(d.index,freq='M');return d
    legacy=load_legacy(root/config['inputs']['workbook'],config['tickers'])
    ix=pd.period_range(config['sample']['start'],config['sample']['end'],freq='M')
    factors=read('data/validated/factors_selected_decimal.csv').reindex(ix)
    returns=read('data/validated/stock_returns_cash_reinvestment.csv').reindex(ix)
    x=factors[config['models']['M1']].copy();x['TUR']=legacy['regression'].TUR.reindex(ix)
    if x.isna().any().any() or returns.isna().any().any() or factors.RF.isna().any():
        raise ValueError('Cached TUR exploratory analysis requires complete identical sample')
    rows=[];coefficients=[]
    for stock in config['tickers']:
        result,coef,_=fit_model(returns[stock]-factors.RF,x,config['models']['M1'])
        rows.append(dict(stock=stock,model='FF5 + cached TUR',factor='TUR',**result,
            analysis_status='PROVISIONAL_UNVERIFIED_CACHED_TUR',final_conclusions_permitted=False,
            factor_source='original workbook cached spread; shares history unverified',loo_available=False))
        coefficients.extend(dict(stock=stock,**c)for c in coef)
    d=pd.DataFrame(rows)
    for code,method in [('BH','fdr_bh'),('BY','fdr_by')]:d['hac_q_'+code+'_TUR15']=multipletests(d.hac_wald_p,method=method)[1]
    original=pd.read_csv(root/'outputs/tables/individual_extensions.csv')
    assert len(original)==75
    assert original.n.eq(len(ix)).all() and original.start.eq(str(ix.min())).all() and original.end.eq(str(ix.max())).all()
    # Check the baseline data match the source for the pre-existing family.
    for stock in config['tickers']:
        assert abs(d.set_index('stock').loc[stock,'baseline_r2']-original.loc[original.stock.eq(stock),'baseline_r2'].iloc[0])<1e-9
    sensitivity=pd.concat([original[['stock','factor','hac_wald_p']].assign(origin='original75'),
        d[['stock','factor','hac_wald_p']].assign(origin='cached_TUR15')],ignore_index=True)
    for code,method in [('BH','fdr_bh'),('BY','fdr_by')]:sensitivity['hac_q_'+code+'_combined90']=multipletests(sensitivity.hac_wald_p,method=method)[1]
    sensitivity['analysis_status']='PROVISIONAL_WITH_UNVERIFIED_TUR'
    d.to_csv(out/'cached_tur_cross_stock_exploratory.csv',index=False)
    pd.DataFrame(coefficients).to_csv(out/'cached_tur_coefficients_exploratory.csv',index=False)
    sensitivity.to_csv(out/'combined90_sensitivity.csv',index=False)
    lines=['# Cached TUR exploratory analysis','',
        'These 15 fits use the original workbook TUR spread, not a reconstruction or an independently validated factor. The user confirms fixed most-recent shares denominators per stock. A later-dated snapshot introduces hindsight into historical ranks despite the one-month volume lag. Original snapshot values/date and memberships are missing. Own-stock self-inclusion cannot be corrected from the cached spread. Results are retrospective provisional associations, not point-in-time factor evidence or predictive validation.',
        '',f'Identical {len(ix)} months, {ix.min()}–{ix.max()}, current cash-reinvestment stock excess returns and selected FF5 data. Higher adjusted R²: {int(d.delta_adj_r2.gt(0).sum())}/15. HAC + BH q<.05 in the separate TUR15 family: {int(d.hac_q_BH_TUR15.lt(.05).sum())}/15. HAC uses the existing three-lag Bartlett inference.',
        '', 'TUR15 is a new exploratory family selected after viewing the CVX result. Combined90 is a separate sensitivity family adding these 15 hypotheses to original75. Existing original75/revised75 and M9/M10 outputs are unchanged. No leave-one-out TUR results are fabricated.',
        '', '| Factor | Original75 BH survivors | Combined90 BH survivors |', '| --- | ---: | ---: |']
    for factor,g in original.groupby('factor',sort=False):
        n=int(sensitivity.loc[sensitivity.factor.eq(factor),'hac_q_BH_combined90'].lt(.05).sum())
        lines.append(f'| {factor} | {int(g.hac_wald_p_individual_BH.lt(.05).sum())} | {n} |')
    lines.append(f'| TUR | Not in original75 | {int(sensitivity.loc[sensitivity.factor.eq("TUR"),"hac_q_BH_combined90"].lt(.05).sum())} |')
    (out/'cached_tur_exploratory_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return d,sensitivity


if __name__=='__main__':
    import argparse,yaml
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cached-exploratory',action='store_true',required=True)
    parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    d,s=analyze_cached_tur(root,yaml.safe_load((root/'config.yaml').read_text()),root/'outputs/feature_parity')
    print(f'Computed {len(d)} separately labeled cached-TUR fits and {len(s)} combined-family sensitivities; primary results unchanged.')
