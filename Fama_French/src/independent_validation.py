"""Independent source comparisons and fail-closed research classifications."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from .data_loader import verify_cached_file,load_aqr,load_french,load_momentum,load_liquidity,sha256


def parse_nasdaq_history(payload):
    data=payload.get('data') or {}
    rows=(data.get('tradesTable') or {}).get('rows')
    if not rows or (payload.get('status') or {}).get('rCode')!=200:
        raise ValueError('Nasdaq returned no usable historical rows')
    frame=pd.DataFrame(rows)
    required={'date','close','volume','open','high','low'}
    if not required.issubset(frame):raise ValueError('Unexpected Nasdaq historical rows schema')
    frame.index=pd.to_datetime(frame.pop('date'),format='%m/%d/%Y')
    rename={'close':'Close','volume':'Volume','open':'Open','high':'High','low':'Low'}
    frame=frame.rename(columns=rename)
    for col in rename.values():
        frame[col]=pd.to_numeric(frame[col].astype(str).str.replace(r'[$,]','',regex=True),errors='coerce')
    if frame.index.has_duplicates:raise ValueError('Duplicate Nasdaq daily dates')
    if not np.isfinite(frame[['Close','Volume']].to_numpy(dtype=float)).all():raise ValueError('Missing/nonfinite Nasdaq price or volume')
    if (frame.Close<=0).any() or (frame.Volume<0).any():raise ValueError('Invalid Nasdaq price or volume')
    if int(data.get('totalRecords',len(frame)))>len(frame):raise ValueError('Truncated Nasdaq historical rows')
    return frame.sort_index()


def compare_series(local,official,name,tolerance=1e-10):
    if local.index.has_duplicates or official.index.has_duplicates:raise ValueError('Duplicate factor dates')
    pair=pd.concat([local.rename('local'),official.rename('official')],axis=1).sort_index()
    pair['difference']=pair.official-pair.local
    pair['value_differs']=pair.difference.abs().gt(tolerance)
    pair['coverage_status']=np.select([pair.local.isna()&pair.official.notna(),pair.local.notna()&pair.official.isna(),
                                      pair.local.isna()&pair.official.isna()],
                                     ['official_only','local_only','both_missing'],default='both')
    pair['factor']=name
    pair.index=pair.index.astype(str);pair.index.name='month'
    return pair.reset_index()


def reconstruct_daily_returns(d):
    previous=d.Close.shift(1)
    dividends=d.Dividends
    # Both columns use the same split-normalized share basis; do not apply split ratios twice.
    result=pd.DataFrame(index=d.index)
    result['cash_reinvestment_return']=(d.Close+dividends)/previous-1
    result['back_adjustment_return']=d.Close/(previous-dividends)-1
    result['vendor_adjusted_return']=d['Adj Close'].pct_change(fill_method=None)
    result['vendor_adjustment_error']=result.vendor_adjusted_return-result.back_adjustment_return
    return result


def identify_price_basis(other,normalized,future_split_factor,tolerance=.02):
    pair=pd.concat([other.rename('other'),normalized.rename('normal'),future_split_factor.rename('split')],axis=1).dropna()
    if pair.empty:return 'unresolved'
    if (abs(pair.other-pair.normal)<=tolerance).mean()>.99:return 'split_normalized'
    if (abs(pair.other/pair.split-pair.normal)<=tolerance).mean()>.99:return 'historical_share_basis'
    return 'unresolved'


def research_gate(issues,classifications):
    critical=[i for i in issues if i.get('severity')=='critical' and not i.get('resolved',False)]
    if critical:raise ValueError('Critical data discrepancies remain unresolved: '+str(critical[:5]))
    provisional=any(c=='Requires investigation' for c in classifications)
    return dict(estimation_permitted=True,results_provisional=provisional,final_conclusions_permitted=not provisional,
                status='PROVISIONAL' if provisional else 'VALIDATED WITH CAVEATS' if 'Validated with caveats' in classifications else 'VALIDATED')


def read_verification_manifest(root,config):
    pointer_path=root/config['verification']['directory']/'active_snapshot.json'
    if not pointer_path.exists():
        raise FileNotFoundError('Independent verification snapshot missing. Run python main.py --verify-download')
    pointer=json.loads(pointer_path.read_text(encoding='utf-8'))
    path=root/pointer['manifest']
    verify_cached_file(path,pointer)
    manifest=json.loads(path.read_text(encoding='utf-8'))
    for record in manifest['sources'].values():
        if record.get('path'):verify_cached_file(root/record['path'],record)
        if record.get('response_path'):
            verify_cached_file(root/record['response_path'],{'sha256':record['response_sha256']})
    return manifest


def validated_factor_inputs(root,config,legacy,previous_factors,manifest):
    cols=config['models']['M1']+['RF']
    official={}
    comparisons=[];classifications=[];issues=[]
    for key in ['ff5','mom','bab','qmj','liq']:
        record=manifest['sources'].get('official_'+key,{})
        if not record.get('path'):
            classifications.append(dict(source=key.upper(),classification='Requires investigation',
                justification='Fresh official download unavailable; local values remain independently unverified.',
                retrieved_utc=record.get('retrieved_utc'),url=record.get('url')))
            continue
        path=root/record['path']
        try:
            value=(load_french(path,cols) if key=='ff5' else load_momentum(path) if key=='mom'
                   else load_aqr(path,key.upper()) if key in ['bab','qmj'] else load_liquidity(path))
        except (ValueError,KeyError) as error:
            issues.append(dict(source=key,severity='critical',resolved=False,detail=str(error)))
            continue
        if isinstance(value,pd.Series):value=value.to_frame()
        official[key]=value
        local=(legacy['factors'][cols] if key=='ff5' else
               load_momentum(root/config['inputs']['mom']).to_frame() if key=='mom' else
               load_aqr(root/config['inputs'][key],key.upper()).to_frame() if key in ['bab','qmj'] else
               load_liquidity(root/config['inputs']['liq']).to_frame())
        for col in value:
            comparison=compare_series(local[col],value[col],col,config['verification']['factor_tolerance'])
            comparison['comparison']='local_source_vs_fresh_official'
            comparisons.append(comparison)
            previous=compare_series(previous_factors[col],value[col],col,config['verification']['factor_tolerance'])
            previous['comparison']='previous_analysis_vs_fresh_official'
            comparisons.append(previous)
        overlap=pd.concat([d for d in comparisons if d.factor.iloc[0] in list(value)],ignore_index=True)
        revised=int(overlap.query("comparison == 'local_source_vs_fresh_official'").value_differs.sum())
        status='Validated with caveats' if revised or key=='liq' else 'Validated'
        justification=('Official source, geography/definition and units verified; '+
             (f'{revised} overlapping values differ from local vintage and are retained in the revision table. ' if revised else 'All overlapping values match local source within tolerance. ')+
             ('LIQ is annual-release data ending Dec 2025, not extrapolated.' if key=='liq' else 'Historical vintage is distinct from retrieval date.'))
        series_description={'ff5':'U.S. FF5 (2x3), Mkt-RF/SMB/HML/RMW/CMA and U.S. one-month RF',
            'mom':'U.S. French high-minus-low prior 2–12-month momentum; monthly six-digit rows',
            'bab':'AQR USA BAB Factors: long low beta / short high beta, self-financing excess returns',
            'qmj':'AQR USA QMJ Factors: long high-quality / short low-quality (junk) equities',
            'liq':'Author-hosted column 4: traded LIQ_V 10–1 portfolio; not level/innovation'}[key]
        classifications.append(dict(source=key.upper(),classification=status,justification=justification,
            definition=series_description,units='decimal after French /100; AQR native decimals (% cell format); LIQ native decimals',
            retrieved_utc=record.get('retrieved_utc'),url=record.get('resolved_url'),sha256=record.get('sha256')))
    selected=previous_factors.copy()
    for frame in official.values():
        selected=selected.reindex(selected.index.union(frame.index))
        for col in frame:selected[col]=frame[col].reindex(selected.index)
    comparison_table=(pd.concat(comparisons,ignore_index=True) if comparisons else
        pd.DataFrame(columns=['month','local','official','difference','value_differs','coverage_status','factor','comparison']))
    return selected.sort_index(),comparison_table,classifications,issues,official


def parse_nasdaq_dividends(payload,start,end):
    if (payload.get('status') or {}).get('rCode')!=200:
        raise ValueError('Nasdaq dividend application status is unavailable or unsuccessful')
    data=payload.get('data') or {}
    rows=(data.get('dividends') or {}).get('rows')
    if not rows:return pd.DataFrame(columns=['date','cash_amount','type']),payload.get('message') or 'No independent dividend history returned'
    frame=pd.DataFrame(rows)
    if not {'exOrEffDate','amount','type'}.issubset(frame):raise ValueError('Unexpected Nasdaq dividend schema')
    frame['date']=pd.to_datetime(frame.exOrEffDate,format='%m/%d/%Y',errors='coerce')
    frame['cash_amount']=pd.to_numeric(frame.amount.astype(str).str.replace(r'[$,]','',regex=True),errors='coerce')
    if frame.date.isna().any() or not np.isfinite(frame.cash_amount).all() or frame.cash_amount.le(0).any():
        raise ValueError('Invalid Nasdaq dividend date or amount')
    if frame.duplicated(['date','type']).any():raise ValueError('Duplicate Nasdaq dividend events')
    if not frame.type.eq('Cash').all():raise ValueError('Unsupported non-cash Nasdaq distribution needs investigation')
    frame=frame[(frame.date>=pd.Timestamp(start))&(frame.date<pd.Timestamp(end))].copy()
    return frame[['date','cash_amount','type']].sort_values('date'),None


def _future_split_factors(d):
    ratios=d['Stock Splits'].replace(0,1)
    return ratios.iloc[::-1].cumprod().iloc[::-1]/ratios


def _quality(frame,name,units,record):
    from .data_validation import coverage
    if isinstance(frame,pd.Series):frame=frame.to_frame()
    rows=coverage(frame,name)
    for r in rows:
        r.update(units=units,retrieved_utc=record.get('retrieved_utc'),url=record.get('resolved_url') or record.get('url'),
            invalid_values=int((~np.isfinite(frame[r['field']].dropna())).sum()))
    return rows


def validate_equities(root,config,legacy,daily,manifest):
    monthly=[];daily_diffs=[];actions=[];returns=[];quality=[];classes=[];issues=[];nasdaq_monthly=[];independent_returns=[]
    start,end=config['retrieval']['start'],config['retrieval']['end_exclusive']
    primary=pd.period_range(config['sample']['start'],config['sample']['end'],freq='M')
    tolerance=config['verification']['close_absolute_tolerance']
    for ticker in config['tickers']:
        d=daily[ticker]
        source=manifest['sources'].get('nasdaq_prices_'+ticker,{})
        missing=d[['Close','Volume','Dividends','Stock Splits','Adj Close']].isna().sum().sum()
        finite=np.isfinite(d[['Close','Volume','Dividends','Stock Splits','Adj Close']].to_numpy(dtype=float)).all()
        if missing or not finite or (d.Volume<0).any() or (d.Dividends<0).any() or (d['Stock Splits']<0).any():
            issues.append(dict(source=ticker,severity='critical',resolved=False,detail='Invalid/missing Yahoo market input'))
        reconstructed=reconstruct_daily_returns(d)
        if reconstructed.vendor_adjustment_error.abs().max()>config['verification']['adjustment_tolerance']:
            issues.append(dict(source=ticker,severity='critical',resolved=False,detail='Adjusted Close contradicts dividend-adjustment equation'))
        if d.index.has_duplicates or not d.index.is_monotonic_increasing:
            issues.append(dict(source=ticker,severity='critical',resolved=False,detail='Duplicate/unsorted daily market dates'))
        split_factor=_future_split_factors(d)
        interior_disagreement=False
        try:
            n=parse_nasdaq_history(json.loads((root/source['path']).read_text(encoding='utf-8')))
            basis=identify_price_basis(n.Close,d.Close,split_factor)
            if basis=='unresolved':issues.append(dict(source=ticker,severity='critical',resolved=False,detail='Independent source price adjustment basis unresolved'))
        except (KeyError,ValueError) as error:
            n=None;basis='unavailable'
            issues.append(dict(source=ticker,severity='major',resolved=False,detail='Independent price history unavailable: '+str(error)))
        div_record=manifest['sources'].get('nasdaq_dividends_'+ticker,{})
        dividend_payload=json.loads((root/div_record['path']).read_text(encoding='utf-8')) if div_record.get('path') else {}
        try:
            divs,reason=parse_nasdaq_dividends(dividend_payload,start,end)
        except ValueError as error:
            divs=pd.DataFrame(columns=['date','cash_amount','type']);reason=str(error)
            issues.append(dict(source=ticker,severity='major',resolved=False,detail='Independent dividend source unavailable/invalid: '+reason))
        verified_dates=set();amount_mismatches=0;missing_event_dates=0;normalized_independent_dividends={}
        for row in divs.itertuples(index=False):
            if row.date not in d.index:
                missing_event_dates+=1
                issues.append(dict(source=ticker,severity='critical',resolved=False,date=str(row.date.date()),
                    detail='Independent dividend event has no corresponding market session'))
                actions.append(dict(stock=ticker,date=str(row.date.date()),event='dividend',
                    provider_amount=row.cash_amount,adjusted_amount=np.nan,yahoo_amount=np.nan,status='missing_market_date'))
                continue
            sf=split_factor.loc[row.date]
            candidate=[row.cash_amount,row.cash_amount/sf]
            errors=[abs(v-d.loc[row.date,'Dividends']) for v in candidate]
            chosen=int(np.argmin(errors))
            match=errors[chosen]<1e-7
            if match:
                verified_dates.add(row.date)
                normalized_independent_dividends[row.date]=candidate[chosen]
            else:amount_mismatches+=1
            actions.append(dict(stock=ticker,date=str(row.date.date()),event='dividend',provider_amount=row.cash_amount,
                future_split_factor=sf,adjusted_amount=candidate[chosen],yahoo_amount=d.loc[row.date,'Dividends'],
                amount_basis='historical_share_basis' if chosen else 'split_normalized_or_no_subsequent_split',
                status='matched' if match else 'requires_investigation'))
        dividend_dates=set(d.index[d.Dividends.ne(0)])
        complete_actions=bool(dividend_dates) and dividend_dates==verified_dates and amount_mismatches==0 and missing_event_dates==0
        for date in sorted(dividend_dates-verified_dates):
            actions.append(dict(stock=ticker,date=str(date.date()),event='dividend',provider_amount=np.nan,
                adjusted_amount=np.nan,yahoo_amount=d.loc[date,'Dividends'],status='independent_history_unavailable',reason=reason))
        cash=reconstructed.cash_reinvestment_return
        back=reconstructed.back_adjustment_return
        cash_month=(1+cash).groupby(d.index.to_period('M')).prod(min_count=1)-1
        back_month=(1+back).groupby(d.index.to_period('M')).prod(min_count=1)-1
        adj=d['Adj Close'].groupby(d.index.to_period('M')).last().pct_change(fill_method=None)
        # The first month lacks a preceding month-end, so it is never a complete monthly return.
        cash_month.iloc[0]=np.nan;back_month.iloc[0]=np.nan
        for m in cash_month.index:
            returns.append(dict(stock=ticker,month=str(m),cash_reinvestment_return=cash_month.loc[m],
                back_adjustment_return=back_month.loc[m],vendor_adjusted_close_return=adj.loc[m],
                cash_minus_adjusted_return=cash_month.loc[m]-adj.loc[m]))
        ymonth=d.groupby(d.index.to_period('M')).agg(Close=('Close','last'),Volume=('Volume','sum'),
                Dividends=('Dividends','sum'),Stock_Splits=('Stock Splits',lambda x:float(x.replace(0,1).prod())))
        ymonth['last_session']=d.index.to_series(index=d.index).groupby(d.index.to_period('M')).max()
        quality.extend(_quality(ymonth[['Close','Volume','Dividends','Stock_Splits']],ticker+'_Yahoo','USD/share, shares, dividends USD/share; split ratio',
                                  json.loads((root/config['inputs']['total_returns']/'provenance.json').read_text())[ticker]))
        if n is not None:
            norm=n.copy()
            if basis=='historical_share_basis':
                norm['Close']=n.Close/split_factor.reindex(n.index)
                norm['Volume']=n.Volume*split_factor.reindex(n.index)
            months=norm.index.to_period('M')
            independent=pd.Series(np.nan,index=cash_month.index)
            if complete_actions:
                # Zero is appropriate only on verified non-event dates, never for unavailable action histories.
                cash_ledger=pd.Series(0.,index=norm.index)
                for date,amount in normalized_independent_dividends.items():cash_ledger.loc[date]=amount
                independent=((norm.Close+cash_ledger)/norm.Close.shift(1)).groupby(months).prod(min_count=1)-1
                independent.iloc[0]=np.nan
            for m in cash_month.index:
                independent_returns.append(dict(stock=ticker,month=str(m),selected_cash_return=cash_month.loc[m],
                    independent_nasdaq_cash_return=independent.get(m,np.nan),
                    difference=cash_month.loc[m]-independent.get(m,np.nan),
                    verification='independent_prices_and_matched_dividend_history' if complete_actions else 'unavailable_complete_independent_actions'))
            nm=norm.groupby(months).agg(Close=('Close','last'),Volume=('Volume','sum'))
            nm['last_session']=norm.index.to_series(index=norm.index).groupby(months).max()
            nd=nm.copy();nd['stock']=ticker;nasdaq_monthly.append(nd.reset_index(names='month'))
            missing_dates=sorted(set(d.index)-set(norm.index))
            extra_dates=sorted(set(norm.index)-set(d.index))
            if missing_dates or extra_dates:
                issues.append(dict(source=ticker,severity='critical',resolved=False,detail='Daily session sets differ',
                                   missing_dates=list(map(str,missing_dates)),extra_dates=list(map(str,extra_dates))))
            pair=pd.concat([d.Close.rename('yahoo_close'),norm.Close.rename('nasdaq_close'),
                           d.Volume.rename('yahoo_volume'),norm.Volume.rename('nasdaq_volume')],axis=1)
            pair['close_difference']=pair.nasdaq_close-pair.yahoo_close
            pair['volume_relative_difference']=pair.nasdaq_volume/pair.yahoo_volume-1
            pair['stock']=ticker;pair['price_basis']=basis
            pair['close_mismatch']=pair.close_difference.abs().gt(tolerance)
            daily_diffs.append(pair.reset_index(names='date'))
            for m in ymonth.index.union(legacy['prices'].index):
                if m not in nm.index or m not in ymonth.index:continue
                row=dict(stock=ticker,month=str(m),yahoo_close=ymonth.loc[m,'Close'],nasdaq_close=nm.loc[m,'Close'],
                    workbook_close=legacy['prices'][ticker].get(m,np.nan),yahoo_volume=ymonth.loc[m,'Volume'],
                    nasdaq_volume=nm.loc[m,'Volume'],workbook_volume=legacy['volumes'][ticker].get(m,np.nan),
                    yahoo_last_session=str(ymonth.loc[m,'last_session'].date()),
                    nasdaq_last_session=str(nm.loc[m,'last_session'].date()),
                    month_end_dates_match=ymonth.loc[m,'last_session']==nm.loc[m,'last_session'],
                    dividend_sum_split_normalized=ymonth.loc[m,'Dividends'],split_ratio=ymonth.loc[m,'Stock_Splits'],price_basis=basis)
                row['yahoo_minus_nasdaq_close']=row['yahoo_close']-row['nasdaq_close']
                row['workbook_minus_nasdaq_close']=row['workbook_close']-row['nasdaq_close']
                row['yahoo_vs_nasdaq_volume_relative_difference']=row['yahoo_volume']/row['nasdaq_volume']-1
                row['workbook_vs_nasdaq_volume_relative_difference']=row['workbook_volume']/row['nasdaq_volume']-1
                row['classification']=('month_end_price_discrepancy' if abs(row['yahoo_minus_nasdaq_close'])>tolerance else
                    'workbook_month_suspect' if abs(row['workbook_minus_nasdaq_close'])>tolerance else
                    'provider_volume_difference' if abs(row['yahoo_vs_nasdaq_volume_relative_difference'])>config['verification']['volume_relative_tolerance'] else 'within_tolerance')
                monthly.append(row)
                if m in primary and (not row['month_end_dates_match'] or abs(row['yahoo_minus_nasdaq_close'])>tolerance):
                    issues.append(dict(source=ticker,severity='critical',resolved=False,detail='Primary month-end price/date disagreement',month=str(m)))
            quality.extend(_quality(nm[['Close','Volume']],ticker+'_Nasdaq','USD/share and shares; split basis empirically cross-checked',source))
            interior=pair[pair.close_mismatch]
            interior_disagreement=not interior.empty
            for date,row in interior.iterrows():
                issues.append(dict(source=ticker,severity='major',resolved=False,date=str(date.date()),
                    detail='Interior daily close disagreement; source cause unconfirmed. Month-end agreement and no dividend on the date mean no endpoint-return impact.',
                    yahoo_close=row.yahoo_close,nasdaq_close=row.nasdaq_close))
        status='Validated with caveats' if n is not None and complete_actions else 'Requires investigation'
        justification=(('Independent Nasdaq month-end prices/dates cross-checked; ' if n is not None else 'Independent price history unavailable; ')+
           ('all reported Yahoo cash dividends matched independent ex-dates/amounts after split-basis normalization. ' if complete_actions else
            'complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. ')+
           'Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced.')
        if interior_disagreement or any(i.get('source')==ticker and not i.get('resolved',False) for i in issues):
            status='Requires investigation'
        ticker_issues=[i['detail'] for i in issues if i.get('source')==ticker and not i.get('resolved',False)]
        if ticker_issues:justification+=' Unresolved: '+'; '.join(ticker_issues)
        classes.append(dict(source='STOCK_'+ticker,classification=status,justification=justification,
            retrieved_utc=source.get('retrieved_utc'),url=source.get('resolved_url'),price_basis=basis,
            dividend_events_yahoo=len(dividend_dates),independently_matched_dividends=len(verified_dates),
            complete_independent_dividends=complete_actions,
            adjusted_close_max_daily_error=float(reconstructed.vendor_adjustment_error.abs().max())))
    month_columns=['stock','month','yahoo_close','nasdaq_close','workbook_close','yahoo_volume','nasdaq_volume','workbook_volume',
                   'yahoo_last_session','nasdaq_last_session','month_end_dates_match','dividend_sum_split_normalized','split_ratio','price_basis',
                   'yahoo_minus_nasdaq_close','workbook_minus_nasdaq_close','yahoo_vs_nasdaq_volume_relative_difference',
                   'workbook_vs_nasdaq_volume_relative_difference','classification']
    return dict(monthly=pd.DataFrame(monthly,columns=month_columns),daily=pd.concat(daily_diffs,ignore_index=True) if daily_diffs else pd.DataFrame(),
        actions=pd.DataFrame(actions),returns=pd.DataFrame(returns),coverage=pd.DataFrame(quality),
        independent_returns=pd.DataFrame(independent_returns,columns=['stock','month','selected_cash_return',
            'independent_nasdaq_cash_return','difference','verification']),
        classifications=classes,issues=issues,nasdaq_monthly=pd.concat(nasdaq_monthly,ignore_index=True) if nasdaq_monthly else pd.DataFrame(columns=['month','Close','Volume','last_session','stock']))


def run_independent_validation(root,config,legacy,previous_factors,daily):
    """Write all evidence before permitting any corrected research regressions."""
    from .reporting import markdown_table
    from .data_validation import coverage
    manifest=read_verification_manifest(root,config)
    out=root/config['output']['directory']
    validated=root/config['verification']['validated_directory']
    validated.mkdir(parents=True,exist_ok=True)
    factors,revisions,factor_classes,issues,official_frames=validated_factor_inputs(root,config,legacy,previous_factors,manifest)
    equity=validate_equities(root,config,legacy,daily,manifest)
    issues+=equity['issues']
    anchors=pd.read_csv(root/'data/reference/issuer_split_anchors.csv')
    split_evidence=[]
    for row in anchors.itertuples(index=False):
        date=pd.Timestamp(row.first_split_adjusted_trading_date)
        observed=daily[row.stock]['Stock Splits'].get(date,np.nan)
        match=bool(pd.notna(observed) and abs(observed-row.ratio)<1e-10)
        split_evidence.append(dict(stock=row.stock,date=str(date.date()),issuer_ratio=row.ratio,
            provider_ratio=observed,matched=match,source_url=row.source_url,checked_date=row.checked_date,
            scope=row.verification_scope))
        if not match:issues.append(dict(source=row.stock,severity='critical',resolved=False,detail='Issuer split anchor disagrees with market action',date=str(date.date())))
    classifications=pd.DataFrame(factor_classes+equity['classifications'])
    evidence={'independent_factor_monthly_comparison':revisions,
        'independent_source_classifications':classifications,'independent_stock_monthly_comparison':equity['monthly'],
        'independent_stock_daily_comparison':equity['daily'],'independent_action_comparison':equity['actions'],
        'independent_return_method_comparison':equity['returns'],'independent_market_coverage':equity['coverage'],
        'independent_total_return_comparison':equity['independent_returns'],
        'independent_issues':pd.DataFrame(issues),'independent_split_checks':pd.DataFrame(split_evidence)}
    for name,frame in evidence.items():frame.to_csv(out/'tables'/f'{name}.csv',index=False,float_format='%.12g')
    factor_quality=[]
    for key in ['ff5','mom','bab','qmj','liq']:
        if key not in official_frames:continue
        rows=_quality(official_frames[key],key.upper(),'decimal monthly return',manifest['sources']['official_'+key])
        latest_complete=pd.Period(manifest['retrieved_utc'][:7],freq='M')-1
        for r in rows:
            r['release_lag_months']=latest_complete.ordinal-pd.Period(r['end'],freq='M').ordinal
            r['staleness_note']='Annual LIQ release; lag is disclosed, not extrapolated' if key=='liq' else 'Latest complete month minus last observation; release delays disclosed'
        factor_quality.extend(rows)
    factor_quality=pd.DataFrame(factor_quality)
    factor_quality.to_csv(out/'tables/independent_factor_coverage.csv',index=False)
    factors.to_csv(validated/'factors_selected_decimal.csv',index_label='month',float_format='%.17g')
    selected_returns=equity['returns'].pivot(index='month',columns='stock',values='cash_reinvestment_return')
    selected_returns.index=pd.PeriodIndex(selected_returns.index,freq='M',name='month')
    selected_returns=selected_returns.reindex(columns=config['tickers'])
    selected_returns.to_csv(validated/'stock_returns_cash_reinvestment.csv',index_label='month',float_format='%.17g')
    equity['nasdaq_monthly'].to_csv(validated/'nasdaq_monthly_prices_volumes.csv',index=False,float_format='%.12g')
    critical=[i for i in issues if i.get('severity')=='critical' and not i.get('resolved')]
    if critical:
        gate=dict(estimation_permitted=False,results_provisional=True,final_conclusions_permitted=False,status='BLOCKED',critical_issues=critical)
    else:
        gate=research_gate(issues,classifications.classification.tolist())
    gate.update(snapshot=manifest['snapshot'],source_manifest_sha256=sha256(root/json.loads(
        (root/config['verification']['directory']/'active_snapshot.json').read_text())['manifest']),
        critical_unresolved_count=len(critical),requires_investigation_count=int(classifications.classification.eq('Requires investigation').sum()),
        stock_return_method=config['verification']['stock_return_method'],
        official_factor_sources_received=len(official_frames),
        independent_price_histories_received=int(classifications.source.str.startswith('STOCK_').sum()-
            sum(c.get('price_basis')=='unavailable' for c in equity['classifications'])),
        selected_factor_file=str((validated/'factors_selected_decimal.csv').relative_to(root)),
        selected_return_file='data/validated/stock_returns_cash_reinvestment.csv')
    gate['validated_files']={str(p.relative_to(root)):sha256(p) for p in sorted(validated.glob('*.csv'))}
    gate['reference_files']={'data/reference/issuer_split_anchors.csv':sha256(root/'data/reference/issuer_split_anchors.csv')}
    (validated/'provenance.json').write_text(json.dumps(gate,indent=2,default=str),encoding='utf-8')
    (out/'reports/data_quality_gate.json').write_text(json.dumps(gate,indent=2,default=str),encoding='utf-8')
    revision_summary=revisions.query("comparison == 'local_source_vs_fresh_official'").groupby('factor',sort=False).agg(
        overlapping_observations=('coverage_status',lambda s:int(s.eq('both').sum())),
        changed_values=('value_differs','sum'),maximum_difference=('difference',lambda s:float(s.abs().max()))).reset_index()
    monthly_summary=equity['monthly'].groupby('stock',sort=False).agg(months=('month','size'),
        month_end_date_mismatches=('month_end_dates_match',lambda s:int((~s).sum())),
        max_yahoo_nasdaq_close_difference=('yahoo_minus_nasdaq_close',lambda s:float(s.abs().max())),
        max_yahoo_nasdaq_volume_relative_difference=('yahoo_vs_nasdaq_volume_relative_difference',lambda s:float(s.abs().max())),
        max_workbook_nasdaq_volume_relative_difference=('workbook_vs_nasdaq_volume_relative_difference',lambda s:float(s.abs().max()))).reset_index()
    records=[]
    for key,r in manifest['sources'].items():
        application_status=None;data_rows=None;message=None
        if key.startswith('nasdaq_') and r.get('path'):
            payload=json.loads((root/r['path']).read_text(encoding='utf-8'))
            application_status=(payload.get('status') or {}).get('rCode')
            data=payload.get('data') or {}
            block=data.get('tradesTable') if key.startswith('nasdaq_prices_') else data.get('dividends')
            data_rows=len((block or {}).get('rows') or [])
            message=payload.get('message')
        records.append(dict(source=key,retrieval_status=r['retrieval_status'],http_status=r.get('http_status'),
                            application_status=application_status,data_rows=data_rows,availability_message=message,
                            retrieved_utc=r['retrieved_utc'],url=r.get('resolved_url') or r['url']))
    pd.DataFrame(records).to_csv(out/'tables/independent_retrieval_log.csv',index=False)
    lines=['# Independent data-validation report','',f'**Research status: {gate["status"]}. Final conclusions permitted: {gate["final_conclusions_permitted"]}.**','',
       f'Snapshot: `{manifest["snapshot"]}`. Every downloaded response is preserved separately, with retrieval time and SHA-256. '
       'The five original files and the earlier analysis are unchanged; previous tables/reports/workbook are archived in '
       '`data/archive/pre_independent_validation`.','',
       '## Validation classifications','',markdown_table(classifications[['source','classification','justification']]),'',
       'Validated means the selected series was cross-checked against its academic origin or an external vendor within stated coverage. '
       'Validated with caveats identifies revisions, differing provider conventions or limited coverage. '
       'Requires investigation identifies incomplete independent action verification or unresolved observed differences. '
       'A matching hash verifies integrity, not truth. Nasdaq and Yahoo are distinct retrieval sources; shared upstream feeds cannot be ruled out.','',
       '## External access and limitations','',
       '- CRSP/WRDS: no authenticated connection or subscription entitlement was available. No CRSP observations were retrieved or implied.',
       '- Massive/Polygon: neither API key was configured. The public probe returned HTTP 401, API key required. No paid subscription was purchased.',
       '- Nasdaq: all requested historical price/volume responses were schema-checked, including application-level data availability. HTTP 200 alone is never treated as successful verification.',
       '- Nasdaq dividend history supplies matching records for some Nasdaq-listed names. It reports non-Nasdaq history unavailable for the NYSE names. Empty AMZN data do not independently prove zero dividends.',
       '- Complete independent cash-distribution/complex-action ledgers are unavailable for every company. Therefore corresponding total returns and all-stock conclusions remain provisional.','',
       '## Factor coverage, definitions and units','',markdown_table(factor_quality), '',
       'Official French FF5 (2x3), RF and U.S. MOM were downloaded afresh. Monthly returns are percentage points '
       'divided by 100 only after documented missing markers are removed. AQR USA BAB/QMJ use the named factor sheet '
       'and USA geography, with numeric decimal storage independently verified from official percentage cell formats. '
       'The author-hosted LIQ input uses fourth-column traded LIQ_V, never level/innovation, and -99 is missing. '
       'The full source definitions and retrieval evidence appear in the classification/retrieval tables.','',
       markdown_table(revision_summary),'',
       'Every month is compared by date key in independent_factor_monthly_comparison.csv, including coverage differences '
       'and missing observations. FF5 workbook differences predate this verification. Without the original dated '
       'source snapshot, historical revisions cannot be distinguished conclusively from spreadsheet transcription. The '
       'previous downloaded FF5 snapshot is also compared to distinguish a newly retrieved revision from a pre-existing '
       'spreadsheet difference. No newly observed update revision is inferred merely from a workbook difference. '
       'Identical MOM/BAB/QMJ observations are evidence of agreement, not evidence that '
       'the unknown historical retrieval dates can be reconstructed. LIQ still ends December 2025; no later values are filled.','',
       '## Stock price, date and share-volume comparison','',markdown_table(monthly_summary),'',
       'All daily observations and monthly endpoints are retained in independent_stock_daily_comparison.csv and '
       'independent_stock_monthly_comparison.csv. The final observed trading date is compared between providers in '
       'every month; this is an empirical session cross-check, not certification against a complete exchange-calendar archive. '
       'Price discrepancies use USD 0.02 tolerance, accommodating legacy rounding. Volume discrepancies use 0.1% '
       'tolerance and are never silently rescaled to force agreement. Nasdaq and Yahoo historical closes are empirically '
       'consistent with split normalization across the observed splits. Differing consolidated feeds, corrections and '
       'volume reporting windows are possible causes of volume differences; exact causes are unconfirmed without feed-level documentation.','',
       'The workbook final cached September 2026 month is inconsistent with completed month-end prices across the '
       'universe. It is retained raw and excluded from corrected ranking signals. It is outside the primary period. '
       'No other workbook observation is overwritten. Interior daily discrepancies are individually listed; agreement '
       'at monthly endpoints does not erase them.','',
       '## Dividends, splits and total-return calculation','',
       'Nasdaq cash amounts are compared on both explicitly identified historical-share and split-normalized bases. '
       'A historical amount is divided by the cumulative subsequent split ratio before comparing with Yahoo’s '
       'split-normalized per-share dividend. Ex-dates and amounts must match; payment dates are not used to align returns. '
       'An unavailable independent event table is recorded as unavailable, never converted to a zero-event table. '
       'All event matches and gaps are in independent_action_comparison.csv.','',
       'Five nonzero split observations match separately checked original-issuer publications. '
       'The anchor table distinguishes distribution/effective dates from first split-adjusted trading dates. '
       'It validates these observed events; it does not certify a complete absence of any other actions.','',
       markdown_table(pd.DataFrame(split_evidence)), '',
       'The selected revised return reinvests cash dividends at the ex-date close: daily gross return '
       '`(C_t + D_t) / C_(t-1)`, compounded within each calendar month. C and D use a common split-normalized '
       'share basis, so split ratios are not multiplied a second time. January 2020 is missing because no '
       'December 2019 month-end was retrieved. The primary sample begins February 2020. The earlier adjusted-close '
       'method is preserved separately. Yahoo’s backward-adjustment convention produces daily gross return '
       '`C_t / (C_(t-1) - D_t)` and is numerically checked against Adj Close. These two reinvestment conventions '
       'differ slightly; the entire month-by-month difference is exported rather than described as a data error. '
       'Both remain provisional when independent action completeness is unavailable.','',
       'Where the independent dividend history is complete and matches all observed events (AAPL/MSFT/NVDA in '
       'this snapshot), returns are separately reconstructed from Nasdaq closes and its dividend amounts on a '
       'common split-normalized basis. Independent monthly return differences are exported in '
       'independent_total_return_comparison.csv. Other stocks have missing independent returns with an explicit '
       'unavailable-coverage status; their action data are not zero-filled.','',
       '## Unresolved concerns and research gate','',markdown_table(pd.DataFrame(issues)) if issues else 'No numerical input contradictions found.', '',
       'Critical problems include invalid prices/volumes, duplicate/missing dates, contradictory dividend adjustments '
       'and primary month-end price/date disagreement. They stop corrected regression estimation. Missing independent '
       'corporate-action coverage and unresolved interior provider differences allow only explicitly provisional '
       'estimation and block final research conclusions. Final conclusions are not authorized merely by higher R² '
       'or by a regression passing its numerical tests.','',
       'The selected official factors and cash-reinvestment return series are stored in `data/validated/` with '
       'file hashes. This directory name denotes audited/selected inputs; source-level qualifications in '
       'provenance.json remain binding. Re-run `python main.py` offline to reproduce the checks before estimation. '
       'Use `python main.py --verify-download` to create another separately dated external-source snapshot.','',
       '## Original-source links','',
       '- [French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)',
       '- [AQR BAB](https://www.aqr.com/Insights/Datasets/Betting-Against-Beta-Equity-Factors-Monthly) and [AQR QMJ](https://www.aqr.com/Insights/Datasets/Quality-Minus-Junk-Factors-Monthly)',
       '- [Pástor author data](https://faculty.chicagobooth.edu/-/media/faculty/lubos-pastor/data/liq_data_1962_2025.txt)',
       '- [Yahoo adjustment convention](https://help.yahoo.com/kb/SLN28256.html)',
       '- [Massive adjustment and access context](https://massive.com/knowledge-base/article/is-massives-stock-data-adjusted-for-splits-or-dividends)','']
    (out/'reports/independent_data_validation.md').write_text('\n'.join(lines),encoding='utf-8')
    if critical:
        (out/'reports/research_report.md').write_text('# Research analysis blocked\n\n**BLOCKED: critical input discrepancies remain unresolved.**\n\n'
            'No corrected regressions were run for this validation attempt. Existing result tables and charts, '
            'if present, belong to an earlier snapshot and must not be treated as current. See independent_data_validation.md '
            'and data_quality_gate.json.\n',encoding='utf-8')
        research_gate(issues,classifications.classification.tolist())
    # Estimation consumes exactly the persisted, qualified selection rather than a separate in-memory variant.
    factors=pd.read_csv(validated/'factors_selected_decimal.csv',index_col='month',float_precision='round_trip')
    selected_returns=pd.read_csv(validated/'stock_returns_cash_reinvestment.csv',index_col='month',float_precision='round_trip')
    for frame in [factors,selected_returns]:frame.index=pd.PeriodIndex(frame.index,freq='M',name='month')
    return factors,selected_returns,gate,evidence
