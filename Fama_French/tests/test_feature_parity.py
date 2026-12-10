from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import yaml
from src.data_loader import load_legacy
from src.feature_parity import audit
from src.regression import fit_model

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def result():
    cfg=yaml.safe_load((ROOT/'config.yaml').read_text())
    out=ROOT/'outputs/feature_parity/test_run'
    return audit(ROOT,cfg,out),out,cfg

def test_summary_schema_excludes_coefficient_rows(result):
    _,_,cfg=result
    d=load_legacy(ROOT/'Fama_French.xlsx',cfg['tickers'])
    assert len(d['saved'])==10
    assert d['saved'].Model.is_unique
    assert 'FF5 + TUR' in d['saved'].Model.values

def test_tur_replication_and_discrepancy_are_retained(result):
    a,out,cfg=result
    f=pd.read_csv(out/'legacy_regression_observations.csv',index_col=0)
    x=np.column_stack([np.ones(len(f)),f[cfg['models']['M1']+['TUR']]])
    beta=np.linalg.lstsq(x,f.CVX,rcond=None)[0]
    r2=1-np.square(f.CVX-x@beta).sum()/np.square(f.CVX-f.CVX.mean()).sum()
    assert len(f)==71
    assert r2==pytest.approx(.6352126370114486,abs=1e-12)
    assert a['tur_result']['r2']==pytest.approx(r2)
    assert any(x['metric']=='r2' for x in a['summary_failures'])
    assert not a['tur_cross_stock_enabled']

def test_quarantine_and_model_identity(result):
    a,_,cfg=result
    assert not cfg['quarantined_legacy_features']['TUR']['include_in_cross_stock_models']
    assert all('TUR'not in factors for factors in cfg['models'].values())
    assert cfg['model_identity']['M9']=='original_VOL'
    assert cfg['model_identity']['M10']=='target_specific_leave_one_out_VOL'
    assert 'No TUR hypotheses added' in a['test_families']

def test_correlation_reference_defects_are_detected(result):
    _,out,_=result
    c=pd.read_csv(out/'correlation_formula_checks.csv')
    assert c.loc[c.cell.eq('B79'),'label_mismatch'].iloc[0]
    assert c.loc[c.cell.eq('B79'),'referenced_series'].iloc[0]=='QMJ / MOM'
    assert c.passed.all()

def test_tur_portfolio_definition_supersedes_growth_interpretation(result):
    a,out,_=result
    g=pd.read_csv(out/'tur_volume_growth_comparison.csv')
    assert len(g)==78
    assert not g.difference.abs().le(.00005).any()
    assert a['tur_user_provenance']['stock_scope_reported']=='15-stock workbook universe'
    assert a['tur_user_provenance']['group_size']==5
    assert not a['tur_cross_stock_enabled']
