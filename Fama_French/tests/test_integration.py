from pathlib import Path
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_full_pipeline_outputs_are_complete():
    path = ROOT/'outputs/tables/regression_results.csv'
    assert path.exists(), 'Run the full research pipeline before integration verification'
    r = pd.read_csv(path)
    primary = r.query("return_type == 'total_return' and sample == 'common_primary'")
    assert len(primary)==150
    assert primary.n.eq(71).all()
    assert primary.start.eq('2020-02').all()
    assert primary.end.eq('2025-12').all()
    assert primary.groupby('stock').model.nunique().eq(10).all()
    assert primary.query("model == 'M10'").vol_variant.eq('leave_one_out_5').all()
    assert primary.query("model != 'M1'").hac_wald_p.notna().all()
    assert primary.query("model == 'M1'").nested_f_p.isna().all()
    assert primary.n.eq(primary.baseline_n).all()


def test_coefficient_and_multiple_testing_exports():
    c = pd.read_csv(ROOT/'outputs/tables/coefficients.csv')
    c = c.query("return_type == 'total_return' and sample == 'common_primary'")
    assert set(c.covariance)=={'OLS','HAC'}
    assert c[['beta','se','t','p','ci_low','ci_high']].notna().all().all()
    assert (c.ci_low<=c.beta).all() and (c.ci_high>=c.beta).all()
    r = pd.read_csv(ROOT/'outputs/tables/regression_results.csv')
    s = r.query("return_type == 'total_return' and sample == 'common_primary' and model in ['M2','M3','M4','M5','M6']")
    assert len(s)==75
    assert (s.hac_wald_p_individual_BH+1e-14>=s.hac_wald_p).all()


def test_generated_deliverables_and_unchanged_sources():
    import json
    from src.data_loader import sha256
    manifest = json.loads((ROOT/'outputs/reports/source_manifest.json').read_text())
    for entry in manifest:
        assert sha256(ROOT/entry['path'])==entry['sha256']
    assert (ROOT/'outputs/reports/research_report.md').stat().st_size>3000
    assert (ROOT/'outputs/research_results.xlsx').exists()
    assert len(list((ROOT/'outputs/charts').glob('*.png')))>=8
    assert len(list((ROOT/'outputs/charts').glob('*.svg')))>=8


def test_market_total_returns_remain_separate_from_trading_prices():
    from src.returns import load_total_returns
    r,prices,dv,daily = load_total_returns(ROOT/'data/raw/market',['CVX','NVDA'])
    assert r.loc['2020-02','CVX'] == pytest.approx(prices.loc['2020-02','CVX']/prices.loc['2020-01','CVX']-1)
    d = daily['NVDA']
    assert d.loc['2024-06','Stock Splits'].max()==10
    assert r.loc['2024-06','NVDA']>-.5
    assert daily['CVX'].Dividends.sum()>0
    assert dv.loc['2020-02','CVX']>0
