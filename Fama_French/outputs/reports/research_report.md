# Additional equity factors beyond FF5

**PROVISIONAL ANALYSIS — final research conclusions are blocked.** Independent validation identified unresolved source qualifications. Full independent dividend and corporate-action coverage is not established for every stock. See [independent data validation](independent_data_validation.md) and data_quality_gate.json. The numerical comparisons below are provisional descriptive results. Main returns now compound daily cash reinvestment at the ex-date close; the prior adjusted-close series and previous run are preserved.

## Provisional descriptive comparisons

- Among published additions, BAB most often increases adjusted R² (11/15 stocks). Evidence after robust inference and multiplicity adjustment is concentrated in a few names.
- Original VOL improves adjusted R² for 13/15 stocks, versus 10/15 for leave-one-out VOL. LOO VOL survives HAC + BH in 4/15 stocks in the revised 75-test family. The difference is consistent with mechanical target inclusion; other construction effects remain possible.
- QMJ overlaps with RMW (correlation 0.695) and is substantially spanned by FF5. MOM improvements do not survive the primary 75-test HAC + BH adjustment.
- The exploratory lagged-factor forecast results do not establish reliable prediction. Contemporaneous fit improvements alone provide no forecasting evidence.

## Scope and validation

This study describes a selected universe of 15 surviving large US-listed companies. It does not estimate the market-wide prevalence of useful factors or establish risk premia, causal effects, trading profitability, or economic value. The primary dependent variable is monthly cash-reinvestment total return from split-normalized Yahoo closes and dividends, minus French RF. Corporate-action completeness remains provisional where independent coverage is unavailable. All primary model and stock comparisons use February 2020–December 2025, 71 observations.

All nine historical CVX specifications replicate the cached spreadsheet within 2×10⁻⁸. FF5: N = 71, R² = 0.579757141, adjusted R² = 0.547430767. The original volume spread also replicates to the tolerance recorded in validation.json. These are price-return replication results, distinct from the corrected-return analysis below.

The largest absolute overlapping source-versus-workbook factor difference is 0.00157 in decimal units. Detailed comparison is in factor_source_comparison.csv. Raw files remain unchanged and are hashed.

## Main results: individual additions

| factor | n_stocks | mean_delta_adj_r2 | improved_count | ols_significant | hac_significant | bh_significant | by_significant |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MOM | 15 | 0.0044 | 6 | 1 | 1 | 0 | 0 |
| BAB | 15 | 0.0133 | 11 | 3 | 4 | 2 | 1 |
| QMJ | 15 | 0.0047 | 5 | 1 | 4 | 1 | 0 |
| LIQ | 15 | 0.0088 | 5 | 2 | 2 | 2 | 2 |
| VOL | 15 | 0.0761 | 13 | 12 | 13 | 11 | 9 |

Improved count means higher adjusted R². Significance counts refer to the added factor conditional on FF5, at 5%. HAC BH and BY adjustments use the same family of 75 stock-by-individual-extension tests. BH relies on independence or appropriate positive dependence; BY is included for arbitrary-dependence sensitivity. Contemporaneous correlations across these stocks make raw counts dependent.

- **MOM**: adjusted R² increases for 6/15 stocks; mean change 0.44 percentage points. Stocks surviving HAC + BH: none.
- **BAB**: adjusted R² increases for 11/15 stocks; mean change 1.33 percentage points. Stocks surviving HAC + BH: DUK, NEE.
- **QMJ**: adjusted R² increases for 5/15 stocks; mean change 0.47 percentage points. Stocks surviving HAC + BH: NVDA.
- **LIQ**: adjusted R² increases for 5/15 stocks; mean change 0.88 percentage points. Stocks surviving HAC + BH: MSFT, CAT.
- **VOL**: adjusted R² increases for 13/15 stocks; mean change 7.61 percentage points. Stocks surviving HAC + BH: AAPL, NVDA, AMZN, JNJ, PG, KO, CAT, DUK, NEE, EMR, ITW.

## Joint specifications and rankings

| stock | model | adj_r2 | delta_adj_r2 | hac_wald_p_all_extensions_BH |
| --- | --- | --- | --- | --- |
| AAPL | M9 | 0.6229 | 0.0617 | 0.0076 |
| AMZN | M6 | 0.7157 | 0.0772 | <0.0001 |
| CAT | M9 | 0.6668 | 0.2385 | <0.0001 |
| CVX | M3 | 0.5744 | 0.0199 | 0.0672 |
| DUK | M9 | 0.5629 | 0.3237 | <0.0001 |
| EMR | M9 | 0.6753 | 0.0591 | 0.0136 |
| ITW | M9 | 0.7692 | 0.0294 | 0.0188 |
| JNJ | M6 | 0.3742 | 0.0787 | 0.0016 |
| JPM | M7 | 0.7810 | 0.0126 | 0.0076 |
| KO | M9 | 0.5618 | 0.1398 | <0.0001 |
| MSFT | M9 | 0.7286 | 0.0320 | 0.0023 |
| NEE | M9 | 0.3405 | 0.2178 | <0.0001 |
| NVDA | M9 | 0.6576 | 0.1508 | <0.0001 |
| PG | M6 | 0.5452 | 0.0576 | 0.0068 |
| XOM | M2 | 0.5146 | 0.0139 | 0.1124 |

M7 adds MOM/BAB/QMJ, M8 also adds LIQ, M9 adds all five factors (ten factors total). M10 replaces M9’s original VOL with target-specific leave-one-out VOL and retains the other nine factors. Each robust joint test compares its added-factor coefficients with zero conditional on FF5. The all-extension BH column uses 135 hypotheses (15 stocks × nine nonbaseline specifications), separately from the 75 individual-addition family. M9 and M10 are alternative regressor sets and are not compared using a nested F test.

## Redundancy and the volume factor

QMJ–RMW correlation is **0.695** in the common period. Correlation alone does not establish redundancy. The following spanning regressions describe how much each added factor is explained by the five baseline factors; stock-level incremental tests above address the research question directly.

| factor | ff5_spanning_r2 | residual_std | alpha | alpha_hac_p |
| --- | --- | --- | --- | --- |
| MOM | 0.3704 | 0.0336 | 0.0032 | 0.3464 |
| BAB | 0.1287 | 0.0296 | -0.0004 | 0.9195 |
| QMJ | 0.7970 | 0.0160 | 0.0001 | 0.9728 |
| LIQ | 0.1763 | 0.0467 | -0.0025 | 0.7030 |
| VOL | 0.4521 | 0.0435 | 0.0120 | 0.0212 |

Original VOL–published LIQ correlation is **0.307**. VOL is a high-minus-low trading-activity portfolio, whereas LIQ is a return spread sorted on historical liquidity betas. They are different constructs. Conditional tests of VOL and LIQ within M9/M10 are in conditional_tests.csv. Within M10, VOL remains significant at the 5% HAC level for 6/15 stocks after conditioning on published LIQ and all other factors. This is evidence of residual association in selected companies, not validation of a market-wide liquidity premium.

| variant | improved | hac_significant | bh_variant_15 | bh_all_variants_60 |
| --- | --- | --- | --- | --- |
| daily_dollar_leave_one_out_5 | 11 | 6 | 4 | 5 |
| leave_one_out_4 | 9 | 6 | 5 | 5 |
| leave_one_out_5 | 10 | 6 | 4 | 4 |
| original | 13 | 13 | 13 | 12 |

The preceding BH counts use either 15 tests within one variant or all 60 volume-sensitivity tests, as indicated in their column names. For comparison with published-factor additions, individual_extensions_revised_volume.csv replaces original VOL with LOO VOL in a complete 75-test family. In that family, LOO VOL survives HAC + BH for 4/15 stocks. The large original-VOL fit improvements therefore require caution about direct target inclusion.

The original monthly signal is month-end workbook Close × monthly shares traded. At month t, rankings use only t−1 dollar volume, and equal-weighted total returns of the top five minus bottom five generate VOL. Original price-return VOL is retained separately for replication. Leave-one-out portfolios exclude the target before ranking and keep five names per leg (14 eligible, four in the middle). The four-per-leg and sum-of-daily-close-times-volume variants are explicitly labeled measurement/group-size sensitivities, not data-mined replacements. Five-stock legs are concentrated, correlated with firm size and industry, and ignore transaction costs, borrow costs and market impact. Leave-one-out removes direct contemporaneous self-inclusion but does not eliminate common-return endogeneity or selection bias.

## Industries and robustness

| industry | factor | n_stocks | mean_delta_adj_r2 | improved_count | hac_significant |
| --- | --- | --- | --- | --- | --- |
| Consumer discretionary | MOM | 1 | 0.0132 | 1 | 0 |
| Consumer staples | MOM | 2 | -0.0011 | 0 | 0 |
| Energy | MOM | 2 | 0.0149 | 2 | 0 |
| Financials | MOM | 1 | 0.0061 | 1 | 0 |
| Health care | MOM | 1 | 0.0004 | 1 | 0 |
| Industrials | MOM | 3 | -0.0018 | 0 | 0 |
| Technology | MOM | 3 | -0.0058 | 0 | 0 |
| Utilities | MOM | 2 | 0.0209 | 1 | 1 |
| Consumer discretionary | BAB | 1 | 0.0086 | 1 | 0 |
| Consumer staples | BAB | 2 | 0.0053 | 2 | 0 |
| Energy | BAB | 2 | 0.0061 | 1 | 1 |
| Financials | BAB | 1 | -0.0011 | 0 | 0 |
| Health care | BAB | 1 | 0.0164 | 1 | 0 |
| Industrials | BAB | 3 | 0.0045 | 2 | 0 |
| Technology | BAB | 3 | 0.0043 | 2 | 1 |
| Utilities | BAB | 2 | 0.0631 | 2 | 2 |
| Consumer discretionary | QMJ | 1 | -0.0003 | 0 | 0 |
| Consumer staples | QMJ | 2 | 0.0182 | 2 | 1 |
| Energy | QMJ | 2 | -0.0066 | 0 | 0 |
| Financials | QMJ | 1 | -0.0004 | 0 | 0 |
| Health care | QMJ | 1 | 0.0193 | 1 | 1 |
| Industrials | QMJ | 3 | 0.0002 | 1 | 1 |
| Technology | QMJ | 3 | 0.0137 | 1 | 1 |
| Utilities | QMJ | 2 | -0.0069 | 0 | 0 |
| Consumer discretionary | LIQ | 1 | -0.0030 | 0 | 0 |
| Consumer staples | LIQ | 2 | -0.0052 | 0 | 0 |
| Energy | LIQ | 2 | -0.0047 | 0 | 0 |
| Financials | LIQ | 1 | -0.0036 | 0 | 0 |
| Health care | LIQ | 1 | 0.0099 | 1 | 0 |
| Industrials | LIQ | 3 | 0.0467 | 2 | 1 |
| Technology | LIQ | 3 | 0.0048 | 1 | 1 |
| Utilities | LIQ | 2 | -0.0031 | 1 | 0 |
| Consumer discretionary | VOL | 1 | 0.0772 | 1 | 1 |
| Consumer staples | VOL | 2 | 0.0811 | 2 | 2 |
| Energy | VOL | 2 | 0.0023 | 1 | 1 |
| Financials | VOL | 1 | -0.0036 | 0 | 0 |
| Health care | VOL | 1 | 0.0787 | 1 | 1 |
| Industrials | VOL | 3 | 0.0588 | 3 | 3 |
| Technology | VOL | 3 | 0.0643 | 3 | 3 |
| Utilities | VOL | 2 | 0.2264 | 2 | 2 |

Industries are coarse descriptive groupings. Several contain one stock, so sector conclusions are weak. Inspect all stocks rather than generalizing the CVX result. HAC lag sensitivities (0, 3, 6, 12), residual Ljung–Box tests, heteroskedasticity, influence, CUSUM and 48-month rolling exposures are exported. These diagnostics are exploratory and their p-values are not multiplicity-adjusted. Rolling windows overlap and 71 months provide limited power for structural-stability conclusions.

## Inference and fit measures

OLS coefficients include an intercept. Conventional standard errors and nested F tests reproduce spreadsheet logic. HAC uses Bartlett Newey–West covariance, finite-sample n/(n−k) correction, and L = floor[4(N/100)^(2/9)] (L = 3 for N = 71). Coefficient p-values and 95% intervals use Student t with OLS residual degrees of freedom. HAC additional-factor tests use an asymptotic Wald χ² with degrees of freedom equal to the number of restrictions. The ordinary F and robust Wald tests answer the same coefficient restriction under different covariance assumptions and are reported separately. HAC does not correct endogeneity, omitted variables or model misspecification.

Residual standard deviation is sqrt(SSE / residual degrees of freedom); the sample residual SD is also exported. AIC/BIC are conventional Gaussian OLS criteria. Maximum-available specifications refit FF5 on their own observations for valid within-pair ΔR² and nested tests; raw rankings across different samples are not valid. Higher R² is in-sample association. Adjusted R², p-values and AIC/BIC do not establish forecasting ability or economic significance, and monthly alpha is not annualized in the results.

## Out-of-sample experiment

| model | n_stocks | mean_oos_r2 | median_oos_r2 | stocks_beating_mean | stocks_beating_lagged_ff5 |
| --- | --- | --- | --- | --- | --- |
| M1 | 15 | -0.2492 | -0.1997 | 0 | 0 |
| M2 | 15 | -0.2717 | -0.2443 | 0 | 5 |
| M3 | 15 | -0.2595 | -0.2111 | 0 | 4 |
| M4 | 15 | -0.2843 | -0.2669 | 0 | 2 |
| M5 | 15 | -0.2720 | -0.2469 | 0 | 6 |
| M6 | 15 | -0.2389 | -0.2208 | 1 | 5 |
| M7 | 15 | -0.3340 | -0.3196 | 0 | 3 |
| M8 | 15 | -0.3615 | -0.3388 | 0 | 3 |
| M9 | 15 | -0.3414 | -0.3583 | 0 | 5 |
| M10 | 15 | -0.3341 | -0.3552 | 0 | 4 |

Each model predicts return t from factor returns dated t−2. An expanding window starts with 48 complete training observations. There are 21 forecasts per stock/model, 2024-04–2025-12. The historical-mean benchmark is estimated using each training window only. Hyperparameters are not tuned. This avoids use of realized factor t in forecasts and avoids fitting on test outcomes. However, the historical factor and price snapshots are revised vintages, and an exact publication archive was not available. A two-month lag is an assumed availability buffer, not verified release-time data. The holdout is short and this is an exploratory pseudo-out-of-sample exercise. It cannot support a real-time predictive or investment-performance claim.

## Coverage and remaining limitations

Complete common sample ends **2025-12**. No longer complete common sample is supported by the available liquidity observations. The maximum-available comparison is separately labeled in regression_results.csv.

- Main returns compound daily cash dividends reinvested at the ex-date close. Yahoo adjusted-close ratios use a slightly different backward-adjustment convention and are exported separately. Validate complete distributions and complex actions against licensed data before publication.
- Workbook Close/Volume adjustment provenance is incomplete. Vendor columns are preserved on their own split-normalized basis; they are not represented as reconstructed raw exchange-tape prices.
- French and AQR update historical returns, so cached inputs and hashes are required to reproduce this run. AQR disclosures note full-history reconstruction on updates.
- The current official Wharton download was verified and still ends in December 2025. The obsolete finance.wharton URL returned 404. No missing later observations were invented.
- September 2026 workbook closes are inconsistent with completed vendor month-end closes for every stock. That month is retained raw and excluded as a corrected volume-ranking signal; the primary period is unaffected.
- Small sample, many regressors, selected surviving firms, dependent stocks, multiple hypotheses, source revisions and concentrated custom portfolios limit interpretation.
- This is explanatory time-series research on selected stocks; it is not a cross-sectional asset-pricing test of whether these factors command premia.

## Outputs

CSV tables are in `../tables/`, PNG/SVG figures in `../charts/`, and the finished snapshot workbook is `../research_results.xlsx`. `source_inspection.md`, source manifests and validation.json document all data gates. Run `python main.py` to regenerate from the cached data, and `python -m pytest -q` to validate.

## Sources

- [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html).
- [AQR BAB monthly](https://www.aqr.com/Insights/Datasets/Betting-Against-Beta-Equity-Factors-Monthly) and [QMJ monthly](https://www.aqr.com/Insights/Datasets/Quality-Minus-Junk-Factors-Monthly).
- [Pástor–Stambaugh liquidity data library](https://finance.wharton.upenn.edu/~stambaug/) and supplied LIQ_V TXT preamble.
- [Microsoft STOCKHISTORY definition](https://support.microsoft.com/en-us/excel/functions/stockhistory-function).
- [Yahoo adjusted-close methodology](https://help.yahoo.com/kb/SLN28256.html).
- [statsmodels OLS covariance documentation](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.OLSResults.get_robustcov_results.html).
