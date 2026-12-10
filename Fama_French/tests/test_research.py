from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def config():
    return yaml.safe_load((ROOT / 'config.yaml').read_text())


def test_percentage_units_and_missing_sentinels():
    from src.data_validation import numeric_returns
    x = numeric_returns(pd.Series([2.5, -99.99, -999, None]), 'percent', [-99.99, -999])
    assert x.iloc[0] == .025
    assert x.iloc[1:].isna().all()
    assert numeric_returns(pd.Series([.025]), 'decimal', []).iloc[0] == .025


def test_month_alignment_rejects_duplicates():
    from src.data_validation import monthly_index
    assert str(monthly_index(['202002', '03/31/2020'])[1]) == '2020-03'
    with pytest.raises(ValueError, match='Duplicate'):
        monthly_index(['202002', '2020-02-29'])


def test_returns_do_not_bridge_missing_months():
    from src.returns import price_returns, excess_returns
    prices = pd.DataFrame({'X': [100., 110., 121.]}, index=pd.PeriodIndex(['2020-01', '2020-02', '2020-04'], freq='M'))
    r = price_returns(prices)
    assert r.loc['2020-02', 'X'] == pytest.approx(.1)
    assert pd.isna(r.loc['2020-04', 'X'])
    rf = pd.Series([.001], index=pd.PeriodIndex(['2020-02'], freq='M'))
    assert excess_returns(r, rf).loc['2020-02', 'X'] == pytest.approx(.099)
    assert excess_returns(r, rf).loc['2020-03'].isna().all()


def test_sources_and_aqr_decimal_units():
    from src.data_loader import load_legacy, load_aqr, load_momentum, load_liquidity
    c = config()
    d = load_legacy(ROOT / c['inputs']['workbook'], c['tickers'])
    assert d['prices'].shape == (81, 15)
    assert d['factors'].loc['2020-02', 'Mkt_RF'] == -.0815
    bab = load_aqr(ROOT / c['inputs']['bab'], 'BAB')
    qmj = load_aqr(ROOT / c['inputs']['qmj'], 'QMJ')
    assert bab.loc['2020-02'] == pytest.approx(-.036833578449356676)
    assert qmj.loc['2020-02'] == pytest.approx(-.011984839889734651)
    assert load_momentum(ROOT / c['inputs']['mom']).loc['2020-03'] == pytest.approx(.082)
    liq = load_liquidity(ROOT / c['inputs']['liq'])
    assert liq.loc['2020-03'] == pytest.approx(-.124885)
    assert pd.isna(liq.loc['1962-08'])


def test_volume_uses_lagged_ranks_and_excludes_target():
    from src.volume_factor import construct_volume
    ix = pd.period_range('2020-01', periods=3, freq='M')
    dv = pd.DataFrame([[1, 2, 3, 4], [4, 3, 2, 1], [4, 3, 2, 1]], index=ix, columns=list('ABCD'))
    ret = pd.DataFrame([[0, 0, 0, 0], [.1, .2, .3, .4], [.2, .3, .4, .5]], index=ix, columns=list('ABCD'))
    f, w = construct_volume(dv, ret, group_size=1)
    assert pd.isna(f.iloc[0])
    assert f.iloc[1] == pytest.approx(.3)
    assert f.iloc[2] == pytest.approx(-.3)
    loo, weights = construct_volume(dv, ret, group_size=1, exclude='D')
    assert loo.iloc[1] == pytest.approx(.2)
    assert weights['D'].eq(0).all()
    ret.loc[ix[1], 'C'] = np.nan
    assert pd.isna(construct_volume(dv, ret, group_size=1, exclude='D')[0].iloc[1])


def test_volume_missing_ranking_month_is_not_skipped():
    from src.volume_factor import construct_volume
    ix = pd.PeriodIndex(['2020-01', '2020-03'], freq='M')
    dv = pd.DataFrame([[1., 2.], [1., 2.]], index=ix, columns=['A', 'B'])
    ret = dv / 100
    f, _ = construct_volume(dv, ret, group_size=1)
    assert pd.isna(f.loc['2020-03'])


def test_legacy_volume_reconstruction():
    from src.data_loader import load_legacy
    from src.volume_factor import construct_volume
    c = config()
    d = load_legacy(ROOT / c['inputs']['workbook'], c['tickers'])
    v, _ = construct_volume(d['prices'] * d['volumes'], d['returns'], group_size=5)
    ix = d['cached_vol'].dropna().index.intersection(v.dropna().index)
    np.testing.assert_allclose(v.loc[ix], d['cached_vol'].loc[ix], atol=2e-10, rtol=0)


def test_legacy_cvxs_all_saved_models():
    from src.data_loader import load_legacy
    from src.regression import replicate_legacy
    c = config()
    d = load_legacy(ROOT / c['inputs']['workbook'], c['tickers'])
    comparison = replicate_legacy(d, c)
    assert len(comparison) == 9
    assert comparison['passed'].all()
    row = comparison.set_index('model').loc['M1']
    assert row['n'] == 71
    assert row['r2'] == pytest.approx(.5797571406, abs=1e-9)
    assert row['adj_r2'] == pytest.approx(.5474307668, abs=1e-9)


def test_model_specifications():
    c = config()
    assert len(c['models']) == 10
    assert len(c['models']['M1']) == 5
    assert len(c['models']['M9']) == 10
    assert 'RF' not in sum(c['models'].values(), [])
    assert c['volume']['robustness_model'] == 'M10'


def test_regression_nested_test_and_hac_are_distinct():
    from src.regression import fit_model
    rng = np.random.default_rng(723)
    ix = pd.period_range('2000-01', periods=180, freq='M')
    x = pd.DataFrame(rng.normal(size=(180, 2)), index=ix, columns=['A', 'B'])
    y = .01 + .4*x.A + .8*x.B + rng.normal(scale=.2, size=180)
    result, coefficients, fit = fit_model(y, x, ['A'])
    assert result['n'] == 180
    assert result['nested_f_p'] < 1e-20
    assert result['hac_wald_p'] < 1e-20
    assert result['r2'] > .9
    assert result['delta_r2'] > .5
    b = pd.DataFrame(coefficients).set_index(['covariance', 'factor'])
    from scipy.stats import t
    from statsmodels.stats.sandwich_covariance import cov_hac
    manual_se = np.sqrt(cov_hac(fit,nlags=result['hac_lags'],use_correction=True)[2,2])
    assert b.loc[('HAC','B'),'se'] == pytest.approx(manual_se)
    assert b.loc[('HAC','B'),'ci_high'] == pytest.approx(fit.params['B'] + t.ppf(.975,177)*manual_se)
    assert result['residual_std'] == pytest.approx(np.sqrt(fit.ssr/fit.df_resid))
    assert b.loc[('OLS', 'B'), 'beta'] == pytest.approx(b.loc[('HAC', 'B'), 'beta'])


def test_nested_comparison_uses_identical_observations():
    from src.regression import fit_model
    rng = np.random.default_rng(91)
    ix = pd.period_range('2000-01', periods=40, freq='M')
    x = pd.DataFrame(rng.normal(size=(40, 2)), columns=['A','B'], index=ix)
    x.iloc[0, 1] = np.nan
    y = pd.Series(rng.normal(size=40), index=ix)
    result, _, _ = fit_model(y, x, ['A'])
    assert result['n'] == 39
    assert result['baseline_n'] == 39


def test_forecast_has_no_future_information():
    from src.diagnostics import expanding_forecast
    rng = np.random.default_rng(4)
    ix = pd.period_range('2000-01', periods=72, freq='M')
    x = pd.DataFrame(rng.normal(size=(72,2)), index=ix, columns=['A','B'])
    y = pd.Series(rng.normal(size=72), index=ix)
    a = expanding_forecast(y,x,initial_train=48,lag=2)
    y2, x2 = y.copy(), x.copy()
    y2.iloc[60:] = 1000
    x2.iloc[60:] = 1000
    b = expanding_forecast(y2,x2,initial_train=48,lag=2)
    np.testing.assert_allclose(a.loc[:'2004-12','prediction'], b.loc[:'2004-12','prediction'])
    assert a.iloc[0]['train_end'] < a.index[0]
    assert a.iloc[0]['factor_date'] < a.index[0]


def test_offline_updated_factor_tampering_is_rejected():
    from src.data_loader import verify_cached_file
    path = ROOT/'data/raw/updates/ff5.csv'
    with pytest.raises(ValueError,match='hash'):
        verify_cached_file(path,{'sha256':'wrong'})


def test_primary_suite_rejects_missing_volume_endpoint():
    from src.regression import run_suite
    c = config()
    rng = np.random.default_rng(932)
    ix = pd.period_range('2020-02','2025-12',freq='M')
    ret = pd.DataFrame(rng.normal(size=(71,15)),index=ix,columns=c['tickers'])
    factor_names = [x for x in c['models']['M9'] if x!='VOL']
    factors = pd.DataFrame(rng.normal(size=(71,9)),index=ix,columns=factor_names)
    vol = pd.Series(rng.normal(size=71),index=ix,name='VOL')
    vol.iloc[-1] = np.nan
    loo = ret.copy()
    with pytest.raises(ValueError,match='common primary'):
        run_suite(ret,factors,vol,loo,c,'2020-02','2025-12','common_primary','test')


def test_partial_workbook_month_is_not_a_valid_ranking_signal():
    from src.returns import audit_workbook_months
    c=config()
    from src.returns import load_total_returns
    from src.data_loader import load_legacy
    legacy=load_legacy(ROOT/c['inputs']['workbook'],c['tickers'])
    _,_,_,daily=load_total_returns(ROOT/c['inputs']['total_returns'],c['tickers'])
    audit,suspect=audit_workbook_months(legacy['prices'],legacy['volumes'],daily)
    assert list(map(str,suspect))==['2026-09']
    assert audit.query("month == '2026-09'").close_mismatch.all()
    assert not audit.query("month <= '2025-12'").close_mismatch.any()
