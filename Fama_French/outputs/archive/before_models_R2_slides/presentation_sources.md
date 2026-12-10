# Presentation sources and numerical audit

Evidence freeze: November 12, 2026. Independent-data snapshot `20261112T191603695285Z`. Claims were audited before slide authoring. Current CSV outputs and code, not archived pre-validation outputs, are authoritative for this presentation.

CSV locators below are **physical file lines, counting the header as line 1**. Row predicates are also given so results remain findable if sort order changes. All return-based current findings are PROVISIONAL.

## Slide 1: implementation and historical replication

| Claim | Exact source and locator |
| --- | --- |
| 15 selected stocks, 10 specifications, 71 identical months, Feb 2020–Dec 2025 | `outputs/tables/regression_results.csv`: `return_type=total_return, sample=common_primary`, lines 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301. Columns `stock,model,n,start,end`. Configuration: `config.yaml`, `tickers`, `models`, `sample`. |
| 450 fits, separated into 150 current primary, 150 legacy and 150 maximum-available | `outputs/tables/regression_results.csv`, all 450 data rows (lines 2–451). Group by `return_type,sample`; each of `(total_return,common_primary)`, `(legacy_price,common_primary)`, `(total_return,maximum_available)` has 150 rows. This is not 450 distinct current-primary fits. |
| CVX legacy FF5: N=71, R²=0.579757, adjusted R²=0.547431 | `outputs/tables/cvx_legacy_replication.csv`, line 2, `model=M1`: `n=71,r2=0.579757140628,adj_r2=0.54743076683,passed=True`. All nine checkpoint rows pass. This is explicitly a historical PRICE-return replication, not the current return estimate. |
| 49 passing tests (spoken) | Fresh `python -m pytest -q --tb=short` on November 12, 2026. Full terminal output: `.build/test_output.txt`. Audit script asserts exit code 0 and `49 passed`; `.build/audit.json` records `tests_passed=38`. |
| One-command pipeline; original stock expansion; automated ingestion/output | `main.py` entry point; `README.md` installation/execution/methodology; `config.yaml` tickers, model definitions and output settings. |
| Monthly excess returns, OLS, HAC and FDR | `src/regression.py:13` (`fit_model`), `:78` (`apply_fdr`), `:92` (`run_suite`); `main.py` subtracts same-month RF. See methodology below. |

## Slide 2: exact chart observations

Original five-extension testing family: `outputs/tables/individual_extensions.csv`, 75 data rows, lines 2–76. Fit count is `sum(delta_adj_r2 > 0)`. Significance count is `sum(hac_wald_p_individual_BH < .05)`. It is the HAC incremental Wald test followed by BH, not a conventional nested F-test and not an unadjusted coefficient p-value.

| Factor | Fit count /15 | HAC+BH count /15 | All source lines | Significant lines and stocks |
| --- | ---: | ---: | --- | --- |
| MOM | 6 | 0 | 2, 7, 12, 17, 22, 27, 32, 37, 42, 47, 52, 57, 62, 67, 72 | none; none |
| BAB | 11 | 2 | 3, 8, 13, 18, 23, 28, 33, 38, 43, 48, 53, 58, 63, 68, 73 | 53, 58; DUK, NEE |
| QMJ | 5 | 1 | 4, 9, 14, 19, 24, 29, 34, 39, 44, 49, 54, 59, 64, 69, 74 | 14; NVDA |
| LIQ | 5 | 2 | 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75 | 10, 50; MSFT, CAT |
| VOL | 13 | 11 | 6, 11, 16, 21, 26, 31, 36, 41, 46, 51, 56, 61, 66, 71, 76 | 6, 16, 21, 36, 41, 46, 51, 56, 61, 66, 71; AAPL, NVDA, AMZN, JNJ, PG, KO, CAT, DUK, NEE, EMR, ITW |

The slide’s left chart uses MOM, BAB, QMJ and LIQ from this table. The right chart’s Original category uses VOL. `outputs/tables/extension_summary.csv` lines 2–6 independently summarize the same five factors; BAB is line 3.

Revised family: `outputs/tables/individual_extensions_revised_volume.csv`, 75 data rows, lines 2–76. It replaces original VOL with leave-one-out VOL and reruns BH over all 75 hypotheses. Fit uses `delta_adj_r2 > 0`; significance uses `hac_q_BH_revised75 < .05`.

| Factor | Fit count /15 | Revised HAC+BH count /15 | All source lines | Significant lines and stocks |
| --- | ---: | ---: | --- | --- |
| MOM | 6 | 0 | 2, 6, 10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50, 54, 58 | none; none |
| BAB | 11 | 1 | 3, 7, 11, 15, 19, 23, 27, 31, 35, 39, 43, 47, 51, 55, 59 | 47; NEE |
| QMJ | 5 | 1 | 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60 | 12; NVDA |
| LIQ | 5 | 2 | 5, 9, 13, 17, 21, 25, 29, 33, 37, 41, 45, 49, 53, 57, 61 | 9, 41; MSFT, CAT |
| VOL_LOO | 10 | 4 | 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76 | 68, 69, 70, 72; JNJ, PG, KO, DUK |

**Family qualification:** original VOL has 11 survivors versus four for LOO VOL in the revised family; BAB also changes from two survivors (DUK, NEE) to one (NEE) because BH is rerun. The BAB regression p-values themselves do not change. Chart counts intentionally compare the stated families and must not be described as a fixed-cutoff isolation of only the VOL construction effect.

## Visible validation notice and next steps

- `outputs/reports/data_quality_gate.json`: `status=PROVISIONAL`, `results_provisional=true`, `final_conclusions_permitted=false`, `requires_investigation_count=13`, `critical_unresolved_count=0`. Zero critical flags does not imply complete independent total-return validation.
- `outputs/tables/independent_source_classifications.csv`: 20 sources (five academic factor datasets plus 15 stock inputs). The 13 Requires investigation rows are lines 7, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21. MSFT and NVDA are Validated with caveats; AAPL has independent action matches but a retained daily-close discrepancy.
- `outputs/tables/independent_issues.csv`, lines 2–3: AAPL 2020-07-09 and JNJ 2023-08-23 daily close disagreements. Source cause unresolved; monthly endpoints agree and no dividend occurred on those dates. Full action completeness is a separate concern.
- `outputs/reports/independent_data_validation.md`: source coverage, provider methodology differences, dividend/split normalization, historical revisions, API/authentication limits and gate rationale. Preserve raw observations; no silent replacements.

## Spoken claims and Q&A

| Claim | Exact source / definition |
| --- | --- |
| No dependable prediction evidence; only 1/150 comparisons has positive OOS R² versus expanding mean | `outputs/tables/forecast_summary.csv`, lines 2–151: count `oos_r2_vs_mean > 0`. Only line 87 is positive (KO M6). Every row has n=21, Apr 2024–Dec 2025. This is exploratory evidence, not proof of universal predictive failure. |
| 48 initial training observations; factors dated t−2; revised historical vintages | `config.yaml`, `forecast.initial_train=48`, `forecast.factor_lag=2`; `src/diagnostics.py:42` (`expanding_forecast`) and `:62` (`forecast_suite`). Uses an assumed publication buffer, not true point-in-time releases. |
| QMJ–RMW correlation about .695 | `outputs/tables/factor_correlation.csv`, line 5, row RMW / column QMJ: .694681895489 (symmetric QMJ row). Current common primary. |
| FF5 explains about 79.7% of QMJ variation | `outputs/tables/factor_spanning.csv`, line 4, factor QMJ / `ff5_spanning_r2=.796951027644`. In-sample factor-on-FF5 OLS with intercept; not a claim about an economic risk premium. |
| BAB one survivor under original-family BY | `outputs/tables/extension_summary.csv`, line 3 / `by_significant=1`; individual `hac_wald_p_individual_BY`. BY sensitivity is separate from displayed BH counts. |
| 27 independent dividend matches each for AAPL, MSFT, NVDA | `outputs/tables/independent_source_classifications.csv`, lines 7–9, `dividend_events_yahoo=27`, `independently_matched_dividends=27`, `complete_independent_dividends=True`. `outputs/tables/independent_action_comparison.csv`, filter each stock and `event=dividend,status=matched`. These matches certify observed amounts/dates within available history, not every possible corporate action. |
| Five checked split anchors | `outputs/tables/independent_split_checks.csv`, lines 2–6: AAPL 2020-08-31 4:1; NVDA 2021-07-20 4:1 and 2024-06-10 10:1; AMZN 2022-06-06 20:1; NEE 2020-10-27 4:1. Each has matched=True and a checked issuer URL/date. |
| Five academic files verified and 15 external price histories | Gate JSON: `official_factor_sources_received=5`, `independent_price_histories_received=15`; classifications lines 2–6 and 7–21 contain definitions, retrieval times and provenance. Monthly comparisons are in `outputs/tables/independent_stock_monthly_comparison.csv`. |
| CRSP/WRDS and Massive/Polygon access unavailable | Independent validation report, access limitations section; no licensed source access or missing corporate-action observations are assumed. |

## Statistical and return definitions

- Baseline FF5: intercept plus Mkt_RF, SMB, HML, RMW, CMA. Extensions M2–M6 add one of MOM, BAB, QMJ, LIQ or original VOL. M10 uses target-specific LOO VOL with all published extensions; the one-factor LOO comparison used in the chart is separately constructed for the revised 75-test family.
- Primary dependent variable: monthly cash-reinvestment total return minus same-month RF, in decimals. Daily gross return `(C_t + D_t) / C_(t−1)`, compounded by month. Both price and dividend use a common split-normalized basis. Splits are not applied twice. Incomplete independent dividend/action coverage makes current total returns provisional. `data/validated/stock_returns_cash_reinvestment.csv` is selected by the current gate.
- HAC: `src/regression.py:9`, lag `floor(4*(N/100)^(2/9))`, giving three at N=71; Bartlett kernel, finite-sample correction, coefficient t intervals. Added coefficients are tested jointly with an asymptotic chi-square Wald reference; conventional nested OLS F-test is stored separately.
- BH threshold q<.05 across 15 stocks × five individual additions=75 tests. Revised family substitutes LOO VOL. BY is exported as dependence sensitivity. Separate 135 joint/specification and 150 M10 coefficient families are not used in these chart counts.
- Original VOL: previous calendar month dollar-volume rankings; equal weight five highest minus five lowest. LOO excludes the target before ranking; 14 eligible stocks still supply five per leg, four middle. `src/volume_factor.py:6` and `:33`. This removes direct self-inclusion, not sector concentration, endogenous exposures or selection/survivorship limitations.

## Original academic definitions

- FF5 and U.S. MOM: [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); official U.S. FF5 2×3 and momentum files. FF returns are percentage points converted to decimals.
- U.S. BAB and QMJ: [AQR datasets](https://www.aqr.com/Insights/Datasets). USA columns; Excel underlying decimals with percentage cell formatting. BAB is a leveraged/deleveraged low-beta versus high-beta excess-return spread; QMJ is high quality minus junk.
- Traded LIQ_V: [Pástor liquidity data](https://faculty.chicagobooth.edu/lubos-pastor/data). Fourth data column of the author-hosted file; native decimals. Not liquidity level or innovation. Dataset ends December 2025 in this snapshot.
- Exact original source URLs and retrieval timestamps: `outputs/tables/independent_source_classifications.csv`, lines 2–6. Current files were compared with local vintage, with discrepancies retained; FF5 has four revised overlapping values. Do not equate the current official vintage with the historical spreadsheet vintage.

## Input fingerprints

SHA-256 anchors freeze the evidence used by the build. Source files were rechecked before deck creation. The source team deck is preserved unchanged.

| File | SHA-256 |
| --- | --- |
| `README.md` | `bd0ffe8080ffda1146b567c6ffb159132e9148f3092409fb4b14567d6b9bce0f` |
| `docs/progress.md` | `b98f04c052ab730489d01abff3abd3f8b156aab1d1c2256460c174c2d6b564a5` |
| `docs/data-verification-plan.md` | `a5911970a30b0c4ce61981e19a3b853c3c07b76ca8fff5639102638c94c2cd9c` |
| `config.yaml` | `0e9599aeeb1db81a241ee188ff182777b0d7ab509daa01abf52f9c29e0baf5b5` |
| `outputs/reports/research_report.md` | `6fe44ae61977d3449e062c8e614c54998e3689a6b275cb5c88780ae50e1a9b3c` |
| `outputs/reports/independent_data_validation.md` | `41345d9e189029625bb2c77674ff0159d240efcd6fbad772d3496b1ee2f424e4` |
| `outputs/reports/data_quality_gate.json` | `8233535344c4bc5a2af8e0e7eea57e79e02968a87e1d27c49dcb28ebba52b44c` |
| `src/regression.py` | `071d900ad4de8f1c582c18988e73aad7f98b39e2fbbbe5af5818b47da5b3225a` |
| `src/diagnostics.py` | `74edcf7aff1aa4c2c4c901ae8d8c5ac514f5c7bda1db5f156302b9b6706bf50b` |
| `src/volume_factor.py` | `8425f56148be73708a20142e7372b41f21f8fb7428344c3e1bf23c3c231f3c00` |
| `src/independent_validation.py` | `22c2fb33a2f4decbf73696af1327c92a4d045b2074c472cc9561b13dc56f035d` |
| `main.py` | `bc398920668c12722ea10f0fd258231e562b6ce8170e7016ce37e56fe59ceb57` |
| `Quant Team Updates.pptx` | `8559421d8d2c513755950d4c6bfc1f4263a9926715ac30f46de5c50d05d1bbea` |
| `outputs/tables/regression_results.csv` | `920ff1d1276180d6585a92cede7b46339a93ba72062d9f8e5a04826ff4efb073` |
| `outputs/tables/cvx_legacy_replication.csv` | `1e3927e4bcc50431b824624a0e822f9a1c965ad8ac5938792087ef50c7fb4394` |
| `outputs/tables/extension_summary.csv` | `c424cf8c0a4e436a1e949c8016357c43e4357f9e349fd64e8af47869273d734b` |
| `outputs/tables/individual_extensions.csv` | `20b29e50842d6d21294e4991d4a64db1bc181231604e2d2c005582e76d8a49d3` |
| `outputs/tables/individual_extensions_revised_volume.csv` | `29e6bca6f8632e7da1deffcf12858958bf208f57aaec95ea28639730d3f29bcd` |
| `outputs/tables/independent_source_classifications.csv` | `1feecf4543ce5b95fc9f2249045ba9b75293cb5c7f6d86d50bf1bc9ba6e8c97a` |
| `outputs/tables/independent_issues.csv` | `54a38eceb1bc2e10635dd7caa2a8758b14adefcede62d3bb45a6e9b4ef984248` |
| `outputs/tables/forecast_summary.csv` | `881919800e6c46e2a9ebca9b35db04dcde51fef53a47f98de144b2cdffebee21` |
| `outputs/tables/primary_adj_r2.csv` | `2fd818ea2e28b6633231f60c4270625a1e0b945258fc9e6f4c5ee5541e600e05` |
| `outputs/tables/primary_hac_wald_p.csv` | `26d0be2932ca9b9c7724aa931f657233facba64b917899eb9648cfdf908ce12e` |
| `outputs/tables/factor_correlation.csv` | `33e88f52d215f3ded05563c294337c73fec41e2f5f603429bd6ec4ae859bf1e2` |
| `outputs/tables/factor_spanning.csv` | `406a09bd262e77efc7215a2e238339c77d4ea2122fabaa88905b5cd402972750` |

## Reproduction and scope

Private build helpers in `.build/`: `audit_claims.py` verifies counts and reruns tests; `write_sources.py` creates this locator document; `build_deck.py` creates both editable decks without changing original research outputs. Native charts contain embedded data workbooks. The preserved source masters/layouts/title styles establish the team design. The two-section-slide build is not a refresh of market inputs.

The selected 15 stocks are not a representative random sample of the U.S. market. Explanatory fit, statistical significance, prediction and economic profitability are distinct. The slides do not claim stock-selection alpha, validated trading signals or readiness for live use.


## Confirmed TUR methodology and separate exploratory families

User-supplied definition: data/reference/tur_user_provenance.json. TUR is the current-month equal-weighted return of the five highest previous-month turnover stocks minus the five lowest, across the 15-stock workbook universe. Turnover uses STOCKHISTORY share volume divided by a fixed most-recent yfinance shares value for each stock. The original snapshot date/values are unavailable. Later-dated fixed denominators introduce hindsight in cross-sectional rankings; volume lag alone does not fix this. The CVX-growth interpretation is superseded.

Numerical construction module: src/turnover_factor.py; tests/test_turnover_factor.py. Tests are synthetic correctness checks, not independent verification of original ranks. Exact reconstruction and LOO TUR are blocked by absent inputs.

Supplementary fits: outputs/feature_parity/cached_tur_cross_stock_exploratory.csv, lines 2–16. 15 rows, each N=71, current cash-reinvestment stock excess returns. Count delta_adj_r2>0 gives 10; count hac_q_BH_TUR15<.05 gives 9. Coefficients and HAC intervals: cached_tur_coefficients_exploratory.csv. Combined90 sensitivity: combined90_sensitivity.csv lines 2–76 original hypotheses, 77–91 TUR hypotheses. Both BH and BY columns are explicitly named combined90; old q-values are unchanged. Nine TUR survivors under combined90 BH; original MOM/BAB/QMJ/LIQ/VOL survivor counts remain 0/2/1/2/11. These are retrospective provisional associations, not a validated factor finding or predictive backtest. Cached return construction type, self-inclusion, hindsight, post-selection and stock-action gaps remain material.
