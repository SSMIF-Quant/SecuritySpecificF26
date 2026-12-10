import numpy as np
import pandas as pd
import pytest
from src.turnover_factor import construct_turnover


def inputs():
    ix=pd.period_range('2020-01',periods=3,freq='M')
    v=pd.DataFrame([[100,90,80,70],[1,2,3,4],[1,1,1,1]],index=ix,columns=list('ABCD'))
    shares=pd.DataFrame([[100,10,100,10]]*3,index=ix,columns=v.columns)
    returns=pd.DataFrame([[0,0,0,0],[.1,.2,.3,.4],[.1,.2,.3,.4]],index=ix,columns=v.columns)
    return v,shares,returns


def test_turnover_uses_lagged_ratio_not_volume_or_growth():
    v,s,r=inputs()
    f,w=construct_turnover(v,s,r,group_size=1,volume_basis='historical',shares_basis='historical')
    # Prior ratios: A=1, B=9, C=.8, D=7. Long B, short C.
    assert np.isnan(f.iloc[0])
    assert f.iloc[1]==pytest.approx(-.1)
    assert w.iloc[1].to_dict()==dict(A=0,B=1,C=-1,D=0)


def test_turnover_missing_shares_never_forward_filled():
    v,s,r=inputs();s.iloc[0,0]=np.nan
    f,_=construct_turnover(v,s,r,group_size=1,volume_basis='historical',shares_basis='historical')
    assert np.isnan(f.iloc[1])


def test_turnover_leave_one_out_excludes_target_before_ranking():
    v,s,r=inputs()
    f,w=construct_turnover(v,s,r,group_size=1,exclude='B',volume_basis='historical',shares_basis='historical')
    assert w.B.eq(0).all()
    assert f.iloc[1]==pytest.approx(.1)  # D minus C


def test_turnover_rejects_inconsistent_share_basis():
    v,s,r=inputs()
    with pytest.raises(ValueError,match='basis'):
        construct_turnover(v,s,r,group_size=1,volume_basis='historical',shares_basis='split_adjusted')


def test_turnover_rejects_incomplete_universe_and_nonpositive_shares():
    v,s,r=inputs()
    with pytest.raises(ValueError,match='universe'):
        construct_turnover(v,s.drop(columns='A'),r,group_size=1,volume_basis='historical',shares_basis='historical')
    s.iloc[0,0]=0
    with pytest.raises(ValueError,match='positive'):
        construct_turnover(v,s,r,group_size=1,volume_basis='historical',shares_basis='historical')


def test_cached_exploration_preserves_primary_family_and_labels():
    from pathlib import Path
    import hashlib,yaml
    from statsmodels.stats.multitest import multipletests
    from src.turnover_factor import analyze_cached_tur
    root=Path(__file__).resolve().parents[1]
    original=root/'outputs/tables/individual_extensions.csv'
    before=hashlib.sha256(original.read_bytes()).hexdigest()
    d,s=analyze_cached_tur(root,yaml.safe_load((root/'config.yaml').read_text()),root/'outputs/feature_parity/test_run')
    assert len(d)==15 and d.n.eq(71).all()
    assert len(s)==90 and s.origin.eq('cached_TUR15').sum()==15
    np.testing.assert_allclose(d.hac_q_BH_TUR15,multipletests(d.hac_wald_p,method='fdr_bh')[1])
    np.testing.assert_allclose(s.hac_q_BH_combined90,multipletests(s.hac_wald_p,method='fdr_bh')[1])
    assert not d.final_conclusions_permitted.any()
    assert not d.loo_available.any()
    assert before==hashlib.sha256(original.read_bytes()).hexdigest()
