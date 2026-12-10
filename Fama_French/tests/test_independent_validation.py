from pathlib import Path
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_nasdaq_http_success_is_not_data_success():
    from src.independent_validation import parse_nasdaq_history
    with pytest.raises(ValueError,match='historical rows'):
        parse_nasdaq_history({'data':None,'status':{'rCode':200}})
    with pytest.raises(ValueError,match='historical rows'):
        parse_nasdaq_history({'data':{'tradesTable':{'rows':None}},'status':{'rCode':200}})


def test_nasdaq_prices_and_share_volume_keep_numeric_units():
    from src.independent_validation import parse_nasdaq_history
    p={'data':{'totalRecords':1,'tradesTable':{'rows':[{'date':'01/31/2020','close':'$100.25',
       'volume':'1,234,567','open':'$99.50','high':'$101','low':'$98'}]}},'status':{'rCode':200}}
    d=parse_nasdaq_history(p)
    assert d.loc['2020-01-31','Close']==100.25
    assert d.loc['2020-01-31','Volume']==1234567


def test_factor_revisions_are_compared_by_month_not_position():
    from src.independent_validation import compare_series
    old=pd.Series([.02,.01],index=pd.PeriodIndex(['2020-02','2020-01'],freq='M'))
    new=pd.Series([.01,.021],index=pd.PeriodIndex(['2020-01','2020-02'],freq='M'))
    result=compare_series(old,new,'MOM')
    assert result.set_index('month').loc['2020-02','difference']==pytest.approx(.001)
    assert not result.set_index('month').loc['2020-01','value_differs']


def test_cash_dividend_total_return_does_not_double_count_splits():
    from src.independent_validation import reconstruct_daily_returns
    d=pd.DataFrame({'Close':[100.,99.,50.], 'Adj Close':[99.,99.,50.],
                    'Dividends':[0.,1.,0.], 'Stock Splits':[0.,0.,2.]},
                   index=pd.to_datetime(['2020-01-29','2020-01-30','2020-01-31']))
    # Close is already split normalized: the event ratio must NOT multiply this series again.
    r=reconstruct_daily_returns(d)
    assert r.loc['2020-01-30','cash_reinvestment_return']==pytest.approx(0.)
    assert r.loc['2020-01-31','cash_reinvestment_return']==pytest.approx(50/99-1)
    assert r.loc['2020-01-30','back_adjustment_return']==pytest.approx(0.)


def test_source_gate_blocks_critical_discrepancies_and_labels_unverified_inputs():
    from src.independent_validation import research_gate
    with pytest.raises(ValueError,match='Critical'):
        research_gate([{'severity':'critical','resolved':False}],['Validated'])
    gate=research_gate([],['Validated','Requires investigation'])
    assert gate['estimation_permitted']
    assert gate['results_provisional']
    assert not gate['final_conclusions_permitted']


def test_near_exact_split_ratio_is_classified_as_basis_difference():
    from src.independent_validation import identify_price_basis
    index=pd.date_range('2020-01-01',periods=3)
    yahoo=pd.Series([10.,11.,12.],index=index)
    assert identify_price_basis(yahoo*4,yahoo,pd.Series(4.,index=index))=='historical_share_basis'
    assert identify_price_basis(yahoo,yahoo,pd.Series(4.,index=index))=='split_normalized'
    assert identify_price_basis(yahoo*1.5,yahoo,pd.Series(4.,index=index))=='unresolved'


def test_cash_reinvestment_is_distinct_from_backward_adjustment():
    from src.independent_validation import reconstruct_daily_returns
    d=pd.DataFrame({'Close':[100.,102.],'Adj Close':[99.,102.],
        'Dividends':[0.,1.],'Stock Splits':[0.,0.]},index=pd.to_datetime(['2020-01-30','2020-01-31']))
    r=reconstruct_daily_returns(d)
    assert r.cash_reinvestment_return.iloc[1]==pytest.approx(.03)
    assert r.back_adjustment_return.iloc[1]==pytest.approx(.03030303030303)


def test_research_outputs_propagate_validation_gate():
    import json
    gate=json.loads((ROOT/'outputs/reports/data_quality_gate.json').read_text())
    assert not gate['final_conclusions_permitted']
    r=pd.read_csv(ROOT/'outputs/tables/regression_results.csv')
    assert 'analysis_status' in r
    assert r.analysis_status.eq('PROVISIONAL').all()
    assert not r.final_conclusions_permitted.any()
    report=(ROOT/'outputs/reports/research_report.md').read_text(encoding='utf-8')
    assert 'PROVISIONAL' in report[:1000]
    assert 'cash' in report[:2500].lower()


def test_all_sources_have_explicit_classification_and_monthly_evidence():
    c=pd.read_csv(ROOT/'outputs/tables/independent_source_classifications.csv')
    assert len(c)==20
    assert set(c.classification).issubset({'Validated','Validated with caveats','Requires investigation'})
    assert c.justification.notna().all()
    f=pd.read_csv(ROOT/'outputs/tables/independent_factor_monthly_comparison.csv')
    assert set(f.factor)=={'Mkt_RF','SMB','HML','RMW','CMA','RF','MOM','BAB','QMJ','LIQ'}
    m=pd.read_csv(ROOT/'outputs/tables/independent_stock_monthly_comparison.csv')
    assert m.stock.nunique()==15
    assert m.month_end_dates_match.all()


def test_missing_independent_primary_session_blocks_certification(monkeypatch):
    import yaml
    import src.independent_validation as v
    from src.data_loader import load_legacy
    from src.returns import load_total_returns
    config=yaml.safe_load((ROOT/'config.yaml').read_text())
    legacy=load_legacy(ROOT/config['inputs']['workbook'],config['tickers'])
    config['tickers']=['MSFT']
    _,_,_,daily=load_total_returns(ROOT/config['inputs']['total_returns'],config['tickers'])
    manifest=v.read_verification_manifest(ROOT,config)
    original=v.parse_nasdaq_history
    def with_missing_session(payload):
        return original(payload).drop(pd.Timestamp('2020-02-28'))
    monkeypatch.setattr(v,'parse_nasdaq_history',with_missing_session)
    result=v.validate_equities(ROOT,config,legacy,daily,manifest)
    assert result['classifications'][0]['classification']=='Requires investigation'
    assert any(i['severity']=='critical' for i in result['issues'])


def test_independent_dividend_on_missing_session_is_not_silently_ignored(monkeypatch):
    import yaml
    import src.independent_validation as v
    from src.data_loader import load_legacy
    from src.returns import load_total_returns
    config=yaml.safe_load((ROOT/'config.yaml').read_text())
    legacy=load_legacy(ROOT/config['inputs']['workbook'],config['tickers'])
    config['tickers']=['MSFT']
    _,_,_,daily=load_total_returns(ROOT/config['inputs']['total_returns'],config['tickers'])
    manifest=v.read_verification_manifest(ROOT,config)
    original=v.parse_nasdaq_dividends
    def add_extra_dividend(payload,start,end):
        events,reason=original(payload,start,end)
        events=pd.concat([events,pd.DataFrame({'date':[pd.Timestamp('2020-02-15')],'cash_amount':[.5],'type':['Cash']})],ignore_index=True)
        return events,reason
    monkeypatch.setattr(v,'parse_nasdaq_dividends',add_extra_dividend)
    result=v.validate_equities(ROOT,config,legacy,daily,manifest)
    assert not result['classifications'][0]['complete_independent_dividends']
    assert result['classifications'][0]['classification']=='Requires investigation'


@pytest.mark.parametrize('fault',['application_status','bad_date','duplicate'])
def test_dividend_parser_rejects_invalid_events(fault):
    from src.independent_validation import parse_nasdaq_dividends
    row={'exOrEffDate':'02/19/2020','amount':'$0.51','type':'Cash'}
    payload={'status':{'rCode':400 if fault=='application_status' else 200},'data':{'dividends':{'rows':[row]}}}
    if fault=='bad_date':row['exOrEffDate']='not-a-date'
    if fault=='duplicate':payload['data']['dividends']['rows'].append(dict(row))
    with pytest.raises(ValueError):parse_nasdaq_dividends(payload,'2020-01-01','2021-01-01')


def test_all_official_sources_unavailable_produces_provisional_evidence():
    import copy,yaml
    from src.independent_validation import read_verification_manifest,validated_factor_inputs
    from src.data_loader import load_legacy
    config=yaml.safe_load((ROOT/'config.yaml').read_text())
    legacy=load_legacy(ROOT/config['inputs']['workbook'],config['tickers'])
    manifest=copy.deepcopy(read_verification_manifest(ROOT,config))
    for key,record in manifest['sources'].items():
        if key.startswith('official_'):record.pop('path',None)
    selected,comparison,classes,issues,official=validated_factor_inputs(ROOT,config,legacy,legacy['factors'],manifest)
    assert comparison.empty
    assert len(classes)==5
    assert all(c['classification']=='Requires investigation' for c in classes)
    assert not official


def test_unavailable_independent_history_has_typed_empty_monthly_evidence():
    import copy,yaml
    from src.independent_validation import read_verification_manifest,validate_equities
    from src.data_loader import load_legacy
    from src.returns import load_total_returns
    config=yaml.safe_load((ROOT/'config.yaml').read_text())
    legacy=load_legacy(ROOT/config['inputs']['workbook'],config['tickers']);config['tickers']=['MSFT']
    _,_,_,daily=load_total_returns(ROOT/config['inputs']['total_returns'],config['tickers'])
    manifest=copy.deepcopy(read_verification_manifest(ROOT,config));manifest['sources']['nasdaq_prices_MSFT'].pop('path')
    result=validate_equities(ROOT,config,legacy,daily,manifest)
    assert result['monthly'].empty
    assert {'stock','month','month_end_dates_match'}.issubset(result['monthly'].columns)
    assert result['classifications'][0]['classification']=='Requires investigation'


def test_nonfinite_market_volume_blocks_estimation():
    import yaml
    from src.independent_validation import read_verification_manifest,validate_equities,research_gate
    from src.data_loader import load_legacy
    from src.returns import load_total_returns
    config=yaml.safe_load((ROOT/'config.yaml').read_text())
    legacy=load_legacy(ROOT/config['inputs']['workbook'],config['tickers']);config['tickers']=['MSFT']
    _,_,_,daily=load_total_returns(ROOT/config['inputs']['total_returns'],config['tickers'])
    daily['MSFT']['Volume']=daily['MSFT']['Volume'].astype(float)
    daily['MSFT'].iloc[0,daily['MSFT'].columns.get_loc('Volume')]=np.inf
    result=validate_equities(ROOT,config,legacy,daily,read_verification_manifest(ROOT,config))
    with pytest.raises(ValueError,match='Critical'):
        research_gate(result['issues'],[r['classification']for r in result['classifications']])


def test_independent_return_reconstruction_and_split_evidence():
    r=pd.read_csv(ROOT/'outputs/tables/independent_total_return_comparison.csv')
    checked=r[r.independent_nasdaq_cash_return.notna()]
    assert set(checked.stock)=={'AAPL','MSFT','NVDA'}
    assert checked.difference.abs().max()<1e-5
    assert r[~r.stock.isin(['AAPL','MSFT','NVDA'])].independent_nasdaq_cash_return.isna().all()
    s=pd.read_csv(ROOT/'outputs/tables/independent_split_checks.csv')
    assert len(s)==5 and s.matched.all()
    liq=pd.read_csv(ROOT/'outputs/tables/independent_factor_coverage.csv').query("source == 'LIQ'").iloc[0]
    assert liq.missing==65
    assert liq.duplicates==0


def test_chart_and_workbook_carry_provisional_status():
    from openpyxl import load_workbook
    text=(ROOT/'outputs/charts/model_comparison.svg').read_text(encoding='utf-8')
    assert 'PROVISIONAL' in text
    w=load_workbook(ROOT/'outputs/research_results.xlsx',read_only=True,data_only=True)
    assert w.sheetnames[0]=='Validation status'
    assert w.worksheets[0]['A2'].value=='PROVISIONAL'
    assert w.worksheets[0]['B2'].value is False
    w.close()
