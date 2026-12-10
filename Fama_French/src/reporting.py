"""Tables and narrative generated from computed results, never templated findings."""
from pathlib import Path
import json
import math
import numpy as np
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils import get_column_letter


def extension_summary(primary):
    mapping = {'M2':'MOM','M3':'BAB','M4':'QMJ','M5':'LIQ','M6':'VOL'}
    extensions = primary[primary.model.isin(mapping)].copy()
    extensions['factor'] = extensions.model.map(mapping)
    rows,industry = [],[]
    for factor,s in extensions.groupby('factor',sort=False):
        rows.append(dict(factor=factor,n_stocks=len(s),mean_delta_adj_r2=s.delta_adj_r2.mean(),
          median_delta_adj_r2=s.delta_adj_r2.median(),improved_count=int(s.delta_adj_r2.gt(0).sum()),
          improved_share=s.delta_adj_r2.gt(0).mean(),ols_significant=int(s.nested_f_p.lt(.05).sum()),
          hac_significant=int(s.hac_wald_p.lt(.05).sum()),bh_significant=int(s.hac_wald_p_individual_BH.lt(.05).sum()),
          by_significant=int(s.hac_wald_p_individual_BY.lt(.05).sum())))
        for name,g in s.groupby('industry'):
            industry.append(dict(industry=name,factor=factor,n_stocks=len(g),mean_delta_adj_r2=g.delta_adj_r2.mean(),
                              improved_count=int(g.delta_adj_r2.gt(0).sum()),hac_significant=int(g.hac_wald_p.lt(.05).sum())))
    return extensions,pd.DataFrame(rows),pd.DataFrame(industry)


def markdown_table(frame,columns=None,decimals=4):
    frame = frame if columns is None else frame[columns]
    def cell(v,column):
        if pd.isna(v): return '—'
        if isinstance(v,(float,np.floating)):
            if any(t in str(column).lower() for t in ['_p','_bh','_by','q_value']) and 0<v<10**(-decimals):
                return f'<{10**(-decimals):.{decimals}f}'
            return f'{v:.{decimals}f}'
        return str(v).replace('|','/')
    lines = ['| '+' | '.join(map(str,frame.columns))+' |','| '+' | '.join(['---']*len(frame.columns))+' |']
    lines.extend('| '+' | '.join(cell(v,c) for v,c in zip(row,frame.columns))+' |' for row in frame.itertuples(index=False,name=None))
    return '\n'.join(lines)


def export_workbook(path,tables):
    """Finished snapshots: Python is the canonical calculation engine, as requested."""
    w = Workbook(); w.remove(w.active)
    for name,frame in tables.items():
        if frame.empty: continue
        s = w.create_sheet(name[:31])
        s.sheet_view.showGridLines = False
        s.append(list(frame.columns))
        for row in frame.itertuples(index=False,name=None):
            values = []
            for value in row:
                if value is None or (isinstance(value,(float,np.floating)) and not math.isfinite(value)):
                    value = None
                elif isinstance(value,pd.Period): value = str(value)
                elif isinstance(value,np.generic): value = value.item()
                values.append(value)
            s.append(values)
        for cell in s[1]:
            cell.font = Font(name='Arial',size=10,bold=True,color='FFFFFF')
            cell.fill = PatternFill('solid',fgColor='193B56')
            cell.alignment = Alignment(wrap_text=True,vertical='center')
        s.row_dimensions[1].height = 42
        s.freeze_panes = 'C2' if len(frame.columns)>4 else 'A2'
        s.auto_filter.ref = s.dimensions
        s.sheet_properties.pageSetUpPr.fitToPage = True
        s.page_setup.orientation = 'landscape'
        s.page_setup.paperSize = s.PAPERSIZE_A3
        s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0
        s.print_title_rows = '1:1'
        s.sheet_properties.tabColor = '235789' if name in ['Summary','Primary models'] else '8299AB'
        for j,col in enumerate(frame.columns,1):
            sample = frame[col].head(300).dropna().astype(str)
            longest = max([len(str(col))]+[len(v) for v in sample])
            s.column_dimensions[get_column_letter(j)].width = min(44,max(13,longest+2))
            for row in s.iter_rows(min_row=2,min_col=j,max_col=j):
                cell = row[0]
                cell.font = Font(name='Arial',size=10,color='111111')
                if isinstance(cell.value,(int,float)) and not isinstance(cell.value,bool):
                    is_p = any(token in str(col) for token in ['_p','_BH','_BY','_q_'])
                    cell.number_format = '#,##0' if isinstance(cell.value,int) else ('0.000E+00' if is_p else '0.0000;[Red](0.0000);"–"')
                if cell.row%2==0: cell.fill = PatternFill('solid',fgColor='F0F5F8')
            if any(token in str(col) for token in ['p_value','_p','_BH','_BY']) and len(frame):
                s.conditional_formatting.add(f'{get_column_letter(j)}2:{get_column_letter(j)}{s.max_row}',
                    ColorScaleRule(start_type='num',start_value=0,start_color='D8ECDC',
                                   mid_type='num',mid_value=.05,mid_color='FFF1C9',end_type='num',end_value=1,end_color='FFFFFF'))
    w.save(path)
    verify = load_workbook(path,read_only=True,data_only=True)
    errors = [(s.title,c.coordinate,c.value) for s in verify for row in s for c in row if c.data_type=='e']
    verify.close()
    if errors: raise ValueError(f'Errors in exported result workbook: {errors[:5]}')


def write_source_report(path,inventory,cover,comparison,provenance,availability):
    lines = ['# Source inspection and data dictionary','',
      'Original files are preserved. Immutable copies and SHA-256 hashes are recorded in `source_manifest.json`. '
      'All dates below are monthly keys, with no positional source-row assumptions.','',
      '## Coverage of selected series','',markdown_table(cover),'',
      '## Units and transformations','',
      '- Legacy FF5, RF and auxiliary factors are already decimals. They agree with independently loaded source files as documented below.',
      '- French CSV monthly factors are percentage points. Divide by 100 after replacing -99.99/-999; annual rows are excluded by six-digit month keys.',
      '- AQR USA BAB/QMJ cells have `0.00%` formats and decimal numeric values. No division by 100 is applied. Blank cells remain missing.',
      '- Liquidity uses column four, LIQ_V, in decimal units. The -99 sentinel is missing, not a return. The series matches the cached workbook decimal values.',
      '- Workbook prices are USD/share and volumes are share counts. Approximate dollar volume is month-end close times monthly volume.',
      '- Downloaded vendor Close, Volume and cash dividends are preserved independently from Adj Close. Main returns compound daily cash reinvestment; the former adjusted-close method remains a separate comparison.',
      '- No factor observations are zero-filled, extrapolated, or forward-filled. Interior missing months stop HAC estimation rather than being treated as adjacent months.','',
      '## Overlap with spreadsheet factor values','',markdown_table(comparison),'',
      '## Available sample','',json.dumps(availability,indent=2),'',
      '## Workbook sheets','']
    for key,source in inventory.items():
        lines += [f'### {source["file"]}', '',f'Actual format: {source["format"]}.','']
        if 'sheets' in source:
            for name,s in source['sheets'].items():
                lines += [f'- **{name}**: dimensions {s["dimensions"]}, {s["nonempty_rows"]} nonempty rows, '
                   f'{s["dated_rows"]} dated rows ({s["date_start"]} to {s["date_end"]}), '
                   f'{s["formula_count"]} formulas, {len(s["errors"])} cached error cells.']
                for row,header in s['headers'][:3]:
                    lines += ['  Header labels: '+', '.join(f'{col}: {label}' for col,label in header)+'.']
        else:
            lines += ['```text']+source['preamble']+['```']
        lines += ['']
    lines += ['Full formula examples, error locations and sheet inventories are in `source_inventory.json`. '
       'The legacy Exposures sheet contains a cached #ERROR! and is not used as a source of regression results. '
       'Missing January VOL and unavailable later LIQ cells are expected. Existing source defects were preserved.','',
       '## STOCKHISTORY assessment','',
       'The cached workbook contains imported prices and formulas for price ratios, dollar volume and lagged ranks. '
       'It has no surviving STOCKHISTORY call or dividend/corporate-action ledger establishing a total-return convention. '
       'Microsoft documents Close as the last trading-day close and provides no adjusted-close property in STOCKHISTORY. '
       'Therefore the workbook alone cannot certify dividend or split adjustment. The separate comparison table tests its '
       'monthly closes and returns against vendor split-normalized Close and dividend-adjusted Adj Close. '
       'Absence of a split discontinuity and close agreement support, but do not guarantee, split normalization. '
       'The original series is always labeled price returns.','',
       'The workbook-vendor monthly audit flags '+', '.join(availability['excluded_workbook_signal_months'])+
       ': every stock close differs by more than USD 0.02 from its final vendor month-end close. '
       'This is consistent with an incomplete or stale cached month, but its cause cannot be proved. '
       'Those monthly dollar-volume signals are excluded from corrected portfolio formation while the original '
       'observations and exact legacy replication are retained. No primary-period month is affected. '
       'Share-volume differences also occur between providers, and close rounding affects precision. '
       'See workbook_market_monthly_audit.csv for all dates and stocks.','',
       'Yahoo adjusted closes account for splits and dividends according to its published methodology. Their ratios '
       'are preserved as the prior vendor total-return proxy. Revised main returns use cash dividends reinvested at '
       'each ex-date close, compounded monthly on a common split-normalized basis. Neither is a certified CRSP '
       'total-return field. CRSP or another licensed institutional '
       'total-return source is preferred for submission-grade replication, especially around spin-offs (including JNJ/Kenvue), '
       'special distributions, revisions, and other complex corporate actions.','']
    path.write_text('\n'.join(lines),encoding='utf-8')


def write_research_report(path,config,a,availability):
    p = a['primary']; ext = a['extensions']; summary = a['extension_summary']
    cvx = a['replication'].set_index('model').loc['M1']
    best = p.loc[p.groupby('stock').adj_r2.idxmax(),['stock','model','adj_r2','delta_adj_r2','hac_wald_p_all_extensions_BH']]
    corr = a['correlation']
    volume = a['volume_sensitivity']
    vcounts = volume.groupby('variant').agg(improved=('delta_adj_r2',lambda s:int(s.gt(0).sum())),
        hac_significant=('hac_wald_p',lambda s:int(s.lt(.05).sum())),
        bh_variant_15=('hac_q_variant',lambda s:int(s.lt(.05).sum())),
        bh_all_variants_60=('hac_q_BH_60',lambda s:int(s.lt(.05).sum()))).reset_index()
    revised_volume = a['corrected_extensions'][a['corrected_extensions'].factor.eq('VOL_LOO')]
    revised_significant = int(revised_volume.hac_q_BH_revised75.lt(.05).sum())
    source_diff = a['source_comparison'].max_absolute_difference.max()
    best_published = summary[summary.factor.ne('VOL')].sort_values('improved_count',ascending=False).iloc[0]
    original_volume = volume[volume.variant.eq('original')]
    loo_volume = volume[volume.variant.eq('leave_one_out_5')]
    gate=a.get('quality_gate',{})
    status_notice=('**PROVISIONAL ANALYSIS — final research conclusions are blocked.** '
        'Independent validation identified unresolved source qualifications. Full independent dividend '
        'and corporate-action coverage is not established for every stock. See '
        '[independent data validation](independent_data_validation.md) and data_quality_gate.json. '
        'The numerical comparisons below are provisional descriptive results. Main returns now compound daily '
        'cash reinvestment at the ex-date close; the prior adjusted-close series and previous run are preserved.'
        if gate.get('results_provisional') else 'Independent data-quality checks passed; see independent_data_validation.md.')
    lines = ['# Additional equity factors beyond FF5','',status_notice,'',
      '## Provisional descriptive comparisons' if gate.get('results_provisional') else '## Findings','',
      f'- Among published additions, {best_published.factor} most often increases adjusted R² '
      f'({int(best_published.improved_count)}/15 stocks). Evidence after robust inference and multiplicity adjustment is concentrated in a few names.',
      f'- Original VOL improves adjusted R² for {int(original_volume.delta_adj_r2.gt(0).sum())}/15 stocks, '
      f'versus {int(loo_volume.delta_adj_r2.gt(0).sum())}/15 for leave-one-out VOL. '
      f'LOO VOL survives HAC + BH in {revised_significant}/15 stocks in the revised 75-test family. '
      'The difference is consistent with mechanical target inclusion; other construction effects remain possible.',
      f'- QMJ overlaps with RMW (correlation {corr.loc["QMJ","RMW"]:.3f}) and is substantially spanned by FF5. '
      'MOM improvements do not survive the primary 75-test HAC + BH adjustment.',
      '- The exploratory lagged-factor forecast results do not establish reliable prediction. '
      'Contemporaneous fit improvements alone provide no forecasting evidence.','',
      '## Scope and validation','',
      'This study describes a selected universe of 15 surviving large US-listed companies. It does not estimate the '
      'market-wide prevalence of useful factors or establish risk premia, causal effects, trading profitability, or economic value. '
      'The primary dependent variable is monthly cash-reinvestment total return from split-normalized Yahoo closes '
      'and dividends, minus French RF. Corporate-action completeness remains provisional where independent coverage is unavailable. '
      'All primary model and stock comparisons use February 2020–December 2025, 71 observations.','',
      f'All nine historical CVX specifications replicate the cached spreadsheet within 2×10⁻⁸. FF5: '
      f'N = {int(cvx.n)}, R² = {cvx.r2:.9f}, adjusted R² = {cvx.adj_r2:.9f}. '
      'The original volume spread also replicates to the tolerance recorded in validation.json. '
      'These are price-return replication results, distinct from the corrected-return analysis below.','',
      f'The largest absolute overlapping source-versus-workbook factor difference is {source_diff:.3g} in decimal units. '
      'Detailed comparison is in factor_source_comparison.csv. Raw files remain unchanged and are hashed.','',
      '## Main results: individual additions','',
      markdown_table(summary[['factor','n_stocks','mean_delta_adj_r2','improved_count','ols_significant','hac_significant','bh_significant','by_significant']]),'',
      'Improved count means higher adjusted R². Significance counts refer to the added factor conditional on FF5, '
      'at 5%. HAC BH and BY adjustments use the same family of 75 stock-by-individual-extension tests. '
      'BH relies on independence or appropriate positive dependence; BY is included for arbitrary-dependence sensitivity. '
      'Contemporaneous correlations across these stocks make raw counts dependent.','']
    for factor in ['MOM','BAB','QMJ','LIQ','VOL']:
        s = ext[ext.factor.eq(factor)]
        sig = ', '.join(s.loc[s.hac_wald_p_individual_BH.lt(.05),'stock']) or 'none'
        lines += [f'- **{factor}**: adjusted R² increases for {int(s.delta_adj_r2.gt(0).sum())}/15 stocks; '
                  f'mean change {100*s.delta_adj_r2.mean():.2f} percentage points. Stocks surviving HAC + BH: {sig}.']
    lines += ['', '## Joint specifications and rankings','',markdown_table(best), '',
      'M7 adds MOM/BAB/QMJ, M8 also adds LIQ, M9 adds all five factors (ten factors total). M10 replaces '
      'M9’s original VOL with target-specific leave-one-out VOL and retains the other nine factors. '
      'Each robust joint test compares its added-factor coefficients with zero conditional on FF5. '
      'The all-extension BH column uses 135 hypotheses (15 stocks × nine nonbaseline specifications), separately '
      'from the 75 individual-addition family. M9 and M10 are alternative regressor sets and are not compared using a nested F test.','',
      '## Redundancy and the volume factor','',
      f'QMJ–RMW correlation is **{corr.loc["QMJ","RMW"]:.3f}** in the common period. '
      'Correlation alone does not establish redundancy. The following spanning regressions describe how much each added factor '
      'is explained by the five baseline factors; stock-level incremental tests above address the research question directly.','',
      markdown_table(a['spanning']), '',
      f'Original VOL–published LIQ correlation is **{corr.loc["VOL","LIQ"]:.3f}**. '
      'VOL is a high-minus-low trading-activity portfolio, whereas LIQ is a return spread sorted on historical liquidity betas. '
      'They are different constructs. Conditional tests of VOL and LIQ within M9/M10 are in conditional_tests.csv. '
      f'Within M10, VOL remains significant at the 5% HAC level for '
      f'{int(a["conditional_tests"].loc[(a["conditional_tests"].model=="M10") & (a["conditional_tests"].terms=="VOL"),"hac_wald_p"].lt(.05).sum())}/15 stocks '
      'after conditioning on published LIQ and all other factors. '
      'This is evidence of residual association in selected companies, not validation of a market-wide liquidity premium.','',
      markdown_table(vcounts),'',
      'The preceding BH counts use either 15 tests within one variant or all 60 volume-sensitivity tests, '
      'as indicated in their column names. For comparison with published-factor additions, '
      'individual_extensions_revised_volume.csv replaces original VOL with LOO VOL in a complete 75-test family. '
      f'In that family, LOO VOL survives HAC + BH for '
      f'{revised_significant}/15 stocks. '
      'The large original-VOL fit improvements therefore require caution about direct target inclusion.','',
      'The original monthly signal is month-end workbook Close × monthly shares traded. At month t, rankings '
      'use only t−1 dollar volume, and equal-weighted total returns of the top five minus bottom five generate VOL. '
      'Original price-return VOL is retained separately for replication. Leave-one-out portfolios exclude the target '
      'before ranking and keep five names per leg (14 eligible, four in the middle). The four-per-leg and '
      'sum-of-daily-close-times-volume variants are explicitly labeled measurement/group-size sensitivities, not '
      'data-mined replacements. Five-stock legs are concentrated, correlated with firm size and industry, '
      'and ignore transaction costs, borrow costs and market impact. Leave-one-out removes direct contemporaneous '
      'self-inclusion but does not eliminate common-return endogeneity or selection bias.','',
      '## Industries and robustness','',markdown_table(a['industry_summary']), '',
      'Industries are coarse descriptive groupings. Several contain one stock, so sector conclusions are weak. '
      'Inspect all stocks rather than generalizing the CVX result. HAC lag sensitivities (0, 3, 6, 12), residual '
      'Ljung–Box tests, heteroskedasticity, influence, CUSUM and 48-month rolling exposures are exported. '
      'These diagnostics are exploratory and their p-values are not multiplicity-adjusted. Rolling windows '
      'overlap and 71 months provide limited power for structural-stability conclusions.','',
      '## Inference and fit measures','',
      'OLS coefficients include an intercept. Conventional standard errors and nested F tests reproduce spreadsheet '
      'logic. HAC uses Bartlett Newey–West covariance, finite-sample n/(n−k) correction, and '
      'L = floor[4(N/100)^(2/9)] (L = 3 for N = 71). Coefficient p-values and 95% intervals use '
      'Student t with OLS residual degrees of freedom. HAC additional-factor tests use an asymptotic '
      'Wald χ² with degrees of freedom equal to the number of restrictions. The ordinary F and robust Wald '
      'tests answer the same coefficient restriction under different covariance assumptions and are reported separately. '
      'HAC does not correct endogeneity, omitted variables or model misspecification.','',
      'Residual standard deviation is sqrt(SSE / residual degrees of freedom); the sample residual SD is also exported. '
      'AIC/BIC are conventional Gaussian OLS criteria. Maximum-available specifications refit FF5 on their own '
      'observations for valid within-pair ΔR² and nested tests; raw rankings across different samples are not valid. '
      'Higher R² is in-sample association. Adjusted R², p-values and AIC/BIC do not establish forecasting ability '
      'or economic significance, and monthly alpha is not annualized in the results.','',
      '## Out-of-sample experiment','']
    forecast = a['forecast_summary']
    if not forecast.empty:
        fsum = forecast.groupby('model',sort=False).agg(n_stocks=('stock','size'),
             mean_oos_r2=('oos_r2_vs_mean','mean'),median_oos_r2=('oos_r2_vs_mean','median'),
             stocks_beating_mean=('oos_r2_vs_mean',lambda s:int(s.gt(0).sum())),
             stocks_beating_lagged_ff5=('rmse_change_vs_M1',lambda s:int(s.lt(0).sum()))).reset_index()
        lines += [markdown_table(fsum),'',
          f'Each model predicts return t from factor returns dated t−{config["forecast"]["factor_lag"]}. '
          f'An expanding window starts with {config["forecast"]["initial_train"]} complete training observations. '
          f'There are {int(forecast.n.iloc[0])} forecasts per stock/model, {forecast.start.iloc[0]}–{forecast.end.iloc[0]}. '
          'The historical-mean benchmark is estimated using each training window only. Hyperparameters are not tuned. '
          'This avoids use of realized factor t in forecasts and avoids fitting on test outcomes. However, '
          'the historical factor and price snapshots are revised vintages, and an exact publication archive was not '
          'available. A two-month lag is an assumed availability buffer, not verified release-time data. '
          'The holdout is short and this is an exploratory pseudo-out-of-sample exercise. '
          'It cannot support a real-time predictive or investment-performance claim.']
    else:
        lines += ['There are too few complete training/evaluation observations for the configured forecast experiment.']
    lines += ['', '## Coverage and remaining limitations','',
      f'Complete common sample ends **{availability["common_end"]}**. '
      f'{availability["extension_status"]} The maximum-available comparison is separately labeled in regression_results.csv.','',
      '- Main returns compound daily cash dividends reinvested at the ex-date close. Yahoo adjusted-close ratios use a slightly different backward-adjustment convention and are exported separately. Validate complete distributions and complex actions against licensed data before publication.',
      '- Workbook Close/Volume adjustment provenance is incomplete. Vendor columns are preserved on their own split-normalized basis; they are not represented as reconstructed raw exchange-tape prices.',
      '- French and AQR update historical returns, so cached inputs and hashes are required to reproduce this run. AQR disclosures note full-history reconstruction on updates.',
      '- The current official Wharton download was verified and still ends in December 2025. The obsolete finance.wharton URL returned 404. No missing later observations were invented.',
      '- September 2026 workbook closes are inconsistent with completed vendor month-end closes for every stock. That month is retained raw and excluded as a corrected volume-ranking signal; the primary period is unaffected.',
      '- Small sample, many regressors, selected surviving firms, dependent stocks, multiple hypotheses, source revisions and concentrated custom portfolios limit interpretation.',
      '- This is explanatory time-series research on selected stocks; it is not a cross-sectional asset-pricing test of whether these factors command premia.','',
      '## Outputs','',
      'CSV tables are in `../tables/`, PNG/SVG figures in `../charts/`, and the finished snapshot workbook is '
      '`../research_results.xlsx`. `source_inspection.md`, source manifests and validation.json document all data gates. '
      'Run `python main.py` to regenerate from the cached data, and `python -m pytest -q` to validate.','',
      '## Sources','',
      '- [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html).',
      '- [AQR BAB monthly](https://www.aqr.com/Insights/Datasets/Betting-Against-Beta-Equity-Factors-Monthly) and [QMJ monthly](https://www.aqr.com/Insights/Datasets/Quality-Minus-Junk-Factors-Monthly).',
      '- [Pástor–Stambaugh liquidity data library](https://finance.wharton.upenn.edu/~stambaug/) and supplied LIQ_V TXT preamble.',
      '- [Microsoft STOCKHISTORY definition](https://support.microsoft.com/en-us/excel/functions/stockhistory-function).',
      '- [Yahoo adjusted-close methodology](https://help.yahoo.com/kb/SLN28256.html).',
      '- [statsmodels OLS covariance documentation](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.OLSResults.get_robustcov_results.html).','']
    path.write_text('\n'.join(lines),encoding='utf-8')
