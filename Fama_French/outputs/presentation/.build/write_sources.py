"""Generate precise, current-snapshot presentation evidence locators."""
from pathlib import Path
import json,hashlib
import pandas as pd

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/presentation'
T=ROOT/'outputs/tables'
a=json.loads((OUT/'.build/audit.json').read_text())
def positions(d,mask):return ', '.join(str(int(i)+2) for i in d.index[mask])
def load(name):return pd.read_csv(T/(name+'.csv'))
r=load('regression_results');f=load('forecast_summary');c=load('independent_source_classifications')
lines=['# Presentation sources and numerical audit','',
 'Evidence freeze: November 12, 2026. Independent-data snapshot `'+a['quality_gate']['snapshot']+'`. Claims were audited before slide authoring. Current CSV outputs and code, not archived pre-validation outputs, are authoritative for this presentation.',
 '', 'CSV locators below are **physical file lines, counting the header as line 1**. Row predicates are also given so results remain findable if sort order changes. All return-based current findings are PROVISIONAL.',
 '', '## Slide 1: implementation and historical replication','',
 '| Claim | Exact source and locator |', '| --- | --- |',
 '| 15 selected stocks, 10 specifications, 71 identical months, Feb 2020–Dec 2025 | `outputs/tables/regression_results.csv`: `return_type=total_return, sample=common_primary`, lines '+positions(r,(r.return_type=='total_return')&(r['sample']=='common_primary'))+'. Columns `stock,model,n,start,end`. Configuration: `config.yaml`, `tickers`, `models`, `sample`. |',
 '| 450 fits, separated into 150 current primary, 150 legacy and 150 maximum-available | `outputs/tables/regression_results.csv`, all 450 data rows (lines 2–451). Group by `return_type,sample`; each of `(total_return,common_primary)`, `(legacy_price,common_primary)`, `(total_return,maximum_available)` has 150 rows. This is not 450 distinct current-primary fits. |',
 '| CVX legacy FF5: N=71, R²=0.579757, adjusted R²=0.547431 | `outputs/tables/cvx_legacy_replication.csv`, line 2, `model=M1`: `n=71,r2=0.579757140628,adj_r2=0.54743076683,passed=True`. All nine checkpoint rows pass. This is explicitly a historical PRICE-return replication, not the current return estimate. |',
 '| 49 passing tests (spoken) | Fresh `python -m pytest -q --tb=short` on November 12, 2026. Full terminal output: `.build/test_output.txt`. Audit script asserts exit code 0 and `49 passed`; `.build/audit.json` records `tests_passed=38`. |',
 '| One-command pipeline; original stock expansion; automated ingestion/output | `main.py` entry point; `README.md` installation/execution/methodology; `config.yaml` tickers, model definitions and output settings. |',
 '| Monthly excess returns, OLS, HAC and FDR | `src/regression.py:13` (`fit_model`), `:78` (`apply_fdr`), `:92` (`run_suite`); `main.py` subtracts same-month RF. See methodology below. |',
 '', '## Slide 2: exact chart observations','',
 'Original five-extension testing family: `outputs/tables/individual_extensions.csv`, 75 data rows, lines 2–76. Fit count is `sum(delta_adj_r2 > 0)`. Significance count is `sum(hac_wald_p_individual_BH < .05)`. It is the HAC incremental Wald test followed by BH, not a conventional nested F-test and not an unadjusted coefficient p-value.',
 '', '| Factor | Fit count /15 | HAC+BH count /15 | All source lines | Significant lines and stocks |', '| --- | ---: | ---: | --- | --- |']
for k,v in a['original_family'].items():
    lines.append(f'| {k} | {v["fit"]} | {v["bh"]} | {", ".join(map(str,v["rows"]))} | {", ".join(map(str,v["significant_rows"])) or "none"}; {", ".join(v["significant_stocks"]) or "none"} |')
lines+=['', 'The slide’s left chart uses MOM, BAB, QMJ and LIQ from this table. The right chart’s Original category uses VOL. `outputs/tables/extension_summary.csv` lines 2–6 independently summarize the same five factors; BAB is line 3.',
 '', 'Revised family: `outputs/tables/individual_extensions_revised_volume.csv`, 75 data rows, lines 2–76. It replaces original VOL with leave-one-out VOL and reruns BH over all 75 hypotheses. Fit uses `delta_adj_r2 > 0`; significance uses `hac_q_BH_revised75 < .05`.',
 '', '| Factor | Fit count /15 | Revised HAC+BH count /15 | All source lines | Significant lines and stocks |', '| --- | ---: | ---: | --- | --- |']
for k,v in a['revised_family'].items():
    lines.append(f'| {k} | {v["fit"]} | {v["bh"]} | {", ".join(map(str,v["rows"]))} | {", ".join(map(str,v["significant_rows"])) or "none"}; {", ".join(v["significant_stocks"]) or "none"} |')
lines+=['', '**Family qualification:** original VOL has 11 survivors versus four for LOO VOL in the revised family; BAB also changes from two survivors (DUK, NEE) to one (NEE) because BH is rerun. The BAB regression p-values themselves do not change. Chart counts intentionally compare the stated families and must not be described as a fixed-cutoff isolation of only the VOL construction effect.',
 '', '## Visible validation notice and next steps','',
 '- `outputs/reports/data_quality_gate.json`: `status=PROVISIONAL`, `results_provisional=true`, `final_conclusions_permitted=false`, `requires_investigation_count=13`, `critical_unresolved_count=0`. Zero critical flags does not imply complete independent total-return validation.',
 '- `outputs/tables/independent_source_classifications.csv`: 20 sources (five academic factor datasets plus 15 stock inputs). The 13 Requires investigation rows are lines '+positions(c,c.classification.eq('Requires investigation'))+'. MSFT and NVDA are Validated with caveats; AAPL has independent action matches but a retained daily-close discrepancy.',
 '- `outputs/tables/independent_issues.csv`, lines 2–3: AAPL 2020-07-09 and JNJ 2023-08-23 daily close disagreements. Source cause unresolved; monthly endpoints agree and no dividend occurred on those dates. Full action completeness is a separate concern.',
 '- `outputs/reports/independent_data_validation.md`: source coverage, provider methodology differences, dividend/split normalization, historical revisions, API/authentication limits and gate rationale. Preserve raw observations; no silent replacements.',
 '', '## Spoken claims and Q&A','',
 '| Claim | Exact source / definition |', '| --- | --- |',
 '| No dependable prediction evidence; only 1/150 comparisons has positive OOS R² versus expanding mean | `outputs/tables/forecast_summary.csv`, lines 2–151: count `oos_r2_vs_mean > 0`. Only line '+str(a['forecasts']['positive_rows'][0])+' is positive (KO M6). Every row has n=21, Apr 2024–Dec 2025. This is exploratory evidence, not proof of universal predictive failure. |',
 '| 48 initial training observations; factors dated t−2; revised historical vintages | `config.yaml`, `forecast.initial_train=48`, `forecast.factor_lag=2`; `src/diagnostics.py:42` (`expanding_forecast`) and `:62` (`forecast_suite`). Uses an assumed publication buffer, not true point-in-time releases. |',
 '| QMJ–RMW correlation about .695 | `outputs/tables/factor_correlation.csv`, line 5, row RMW / column QMJ: .694681895489 (symmetric QMJ row). Current common primary. |',
 '| FF5 explains about 79.7% of QMJ variation | `outputs/tables/factor_spanning.csv`, line 4, factor QMJ / `ff5_spanning_r2=.796951027644`. In-sample factor-on-FF5 OLS with intercept; not a claim about an economic risk premium. |',
 '| BAB one survivor under original-family BY | `outputs/tables/extension_summary.csv`, line 3 / `by_significant=1`; individual `hac_wald_p_individual_BY`. BY sensitivity is separate from displayed BH counts. |',
 '| 27 independent dividend matches each for AAPL, MSFT, NVDA | `outputs/tables/independent_source_classifications.csv`, lines 7–9, `dividend_events_yahoo=27`, `independently_matched_dividends=27`, `complete_independent_dividends=True`. `outputs/tables/independent_action_comparison.csv`, filter each stock and `event=dividend,status=matched`. These matches certify observed amounts/dates within available history, not every possible corporate action. |',
 '| Five checked split anchors | `outputs/tables/independent_split_checks.csv`, lines 2–6: AAPL 2020-08-31 4:1; NVDA 2021-07-20 4:1 and 2024-06-10 10:1; AMZN 2022-06-06 20:1; NEE 2020-10-27 4:1. Each has matched=True and a checked issuer URL/date. |',
 '| Five academic files verified and 15 external price histories | Gate JSON: `official_factor_sources_received=5`, `independent_price_histories_received=15`; classifications lines 2–6 and 7–21 contain definitions, retrieval times and provenance. Monthly comparisons are in `outputs/tables/independent_stock_monthly_comparison.csv`. |',
 '| CRSP/WRDS and Massive/Polygon access unavailable | Independent validation report, access limitations section; no licensed source access or missing corporate-action observations are assumed. |',
 '', '## Statistical and return definitions','',
 '- Baseline FF5: intercept plus Mkt_RF, SMB, HML, RMW, CMA. Extensions M2–M6 add one of MOM, BAB, QMJ, LIQ or original VOL. M10 uses target-specific LOO VOL with all published extensions; the one-factor LOO comparison used in the chart is separately constructed for the revised 75-test family.',
 '- Primary dependent variable: monthly cash-reinvestment total return minus same-month RF, in decimals. Daily gross return `(C_t + D_t) / C_(t−1)`, compounded by month. Both price and dividend use a common split-normalized basis. Splits are not applied twice. Incomplete independent dividend/action coverage makes current total returns provisional. `data/validated/stock_returns_cash_reinvestment.csv` is selected by the current gate.',
 '- HAC: `src/regression.py:9`, lag `floor(4*(N/100)^(2/9))`, giving three at N=71; Bartlett kernel, finite-sample correction, coefficient t intervals. Added coefficients are tested jointly with an asymptotic chi-square Wald reference; conventional nested OLS F-test is stored separately.',
 '- BH threshold q<.05 across 15 stocks × five individual additions=75 tests. Revised family substitutes LOO VOL. BY is exported as dependence sensitivity. Separate 135 joint/specification and 150 M10 coefficient families are not used in these chart counts.',
 '- Original VOL: previous calendar month dollar-volume rankings; equal weight five highest minus five lowest. LOO excludes the target before ranking; 14 eligible stocks still supply five per leg, four middle. `src/volume_factor.py:6` and `:33`. This removes direct self-inclusion, not sector concentration, endogenous exposures or selection/survivorship limitations.',
 '', '## Original academic definitions','',
 '- FF5 and U.S. MOM: [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); official U.S. FF5 2×3 and momentum files. FF returns are percentage points converted to decimals.',
 '- U.S. BAB and QMJ: [AQR datasets](https://www.aqr.com/Insights/Datasets). USA columns; Excel underlying decimals with percentage cell formatting. BAB is a leveraged/deleveraged low-beta versus high-beta excess-return spread; QMJ is high quality minus junk.',
 '- Traded LIQ_V: [Pástor liquidity data](https://faculty.chicagobooth.edu/lubos-pastor/data). Fourth data column of the author-hosted file; native decimals. Not liquidity level or innovation. Dataset ends December 2025 in this snapshot.',
 '- Exact original source URLs and retrieval timestamps: `outputs/tables/independent_source_classifications.csv`, lines 2–6. Current files were compared with local vintage, with discrepancies retained; FF5 has four revised overlapping values. Do not equate the current official vintage with the historical spreadsheet vintage.',
 '', '## Input fingerprints','',
 'SHA-256 anchors freeze the evidence used by the build. Source files were rechecked before deck creation. The source team deck is preserved unchanged.',
 '', '| File | SHA-256 |', '| --- | --- |']
for name,digest in a['source_hashes'].items():lines.append(f'| `{name}` | `{digest}` |')
lines+=['', '## Reproduction and scope','',
 'Private build helpers in `.build/`: `audit_claims.py` verifies counts and reruns tests; `write_sources.py` creates this locator document; `build_deck.py` creates both editable decks without changing original research outputs. Native charts contain embedded data workbooks. The preserved source masters/layouts/title styles establish the team design. The two-section-slide build is not a refresh of market inputs.',
 '', 'The selected 15 stocks are not a representative random sample of the U.S. market. Explanatory fit, statistical significance, prediction and economic profitability are distinct. The slides do not claim stock-selection alpha, validated trading signals or readiness for live use.']
(OUT/'presentation_sources.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Wrote exact claim sources and evidence hashes.')
