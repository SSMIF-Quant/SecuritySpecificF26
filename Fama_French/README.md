# Additional equity factors beyond FF5

A complete Python migration of the supplied Fama–French spreadsheet research. The calculation engine is Python. Excel output contains finished result snapshots and does not require Excel to recalculate anything.

**Current research status: PROVISIONAL. Final conclusions are blocked.** The independent validation stage freshly checked all five official academic sources and Nasdaq price/volume histories for all 15 stocks. Complete independent dividend histories remain unavailable for most names. The [independent validation report](outputs/reports/independent_data_validation.md) and [machine-readable gate](outputs/reports/data_quality_gate.json) identify what passed and what remains unresolved. The prior run is preserved in `data/archive/pre_independent_validation/`.

## Run

Python 3.11–3.13 is recommended. This run was verified on Python 3.13.7 with the exact package versions in `requirements.txt`.

```bash
python -m pip install -r requirements.txt
python main.py
python -m pytest -q
```

The supplied datasets, immutable snapshots, and downloaded market/factor snapshots are included. The default run uses those files **without network access** and regenerates everything in about a minute on the current machine. Paths resolve relative to this project, regardless of the working directory. Original source files are never changed.

For a new installation without cached adjusted data:

```bash
python main.py --download
```

This explicitly downloads absent daily Yahoo histories using `yfinance` and checks the configured official FF5 and liquidity URLs. It never refreshes an existing snapshot silently. Download failures are reported or recorded in provenance. If required market data are absent, the pipeline fails with instructions instead of falling back to price returns. Public endpoints can change or rate-limit requests. In a network-restricted execution environment, the download command needs network permission; an ordinary cached run does not.

Create a **fresh independent verification snapshot** with:

```bash
python main.py --verify-download
```

This retrieves official French FF5/MOM, AQR USA BAB/QMJ, author-hosted LIQ and Nasdaq price/volume/dividend responses into a new dated directory. It preserves each response, URL, application/HTTP status, retrieval time and SHA-256. The default offline run verifies the active manifest and all cached hashes, regenerates data-quality evidence, then checks the gate **before corrected research regressions**. Exact historical CVX replication remains a separate preliminary validation step.

CRSP/WRDS credentials and Massive/Polygon API keys were not configured. A public Massive request returned HTTP 401 (API key required). No institutional entitlement or paid data access is implied. Nasdaq supplied all 15 price histories, but its NYSE dividend histories are unavailable. Missing action histories never become zero dividends. Observed issuer split anchors are cited in `data/reference/issuer_split_anchors.csv`; those five matches do not certify the absence of other actions.

To obtain another vintage, use a new cache directory and update the paths/date bounds in a copy of `config.yaml`, then run `python main.py --config your-config.yaml --download`. Keep prior raw snapshots and provenance. The replication gate intentionally remains tied to the supplied legacy workbook and original replication period.

## Start with the outputs

- `outputs/reports/research_report.md`: computed findings, statistical interpretation and limitations.
- `outputs/reports/source_inspection.md`: actual schemas, all sheet names, headers, date coverage, missing conventions, units, STOCKHISTORY assessment, and source differences.
- `outputs/reports/validation.json`: replication errors, sample gates, unchanged-file hashes and output counts.
- `outputs/reports/independent_data_validation.md`: external access, 20 input-source classifications, coverage, units, monthly/daily discrepancies, action checks and unresolved concerns.
- `outputs/reports/data_quality_gate.json`: estimation permission, provisional status, conclusion prohibition and selected-input hashes.
- `outputs/research_results.xlsx`: formatted, filterable finished tables. Very small p-values use scientific notation. Empty fields mean missing/not applicable, never zero returns.
- `outputs/charts/`: 13 focused figures, each in 320-DPI PNG and editable-text vector SVG.
- `outputs/tables/`: complete CSV exports, including all model, coefficient, diagnostic and robustness results.
- `data/processed/`: decimal factors, prices/volumes, returns/excess returns, aligned common panel, portfolio signals, memberships and separate original/revised VOL series.
- `data/validated/`: exact persisted selected factor/return inputs used by estimation, audited dollar-volume signals, Nasdaq monthly prices/volumes and qualification metadata. The directory name does **not** waive source caveats.

The workbook is a static export of Python results. Re-run Python after changing data or configuration. It contains no formulas or links to the legacy workbook. Exact regression output values are retained in CSV; displayed precision is a presentation choice.

## Data and provenance

The five original project files remain at the project root. `data/raw/legacy/` contains immutable copies. SHA-256 checks fail if an original changes relative to its snapshot. `outputs/reports/source_inventory.json` inventories every sheet, content-discovered headers, cached errors and formula examples. Source row positions are discovered, never encoded in the parsers.

| Series | Selection and units | Source |
| --- | --- | --- |
| FF5, RF | Official downloaded monthly CSV, percent divided by 100; workbook decimal series preserved for replication | [Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) |
| MOM | Six-digit monthly rows only; percent divided by 100; annual rows excluded | [French momentum](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_mom_factor.html) |
| BAB | `BAB Factors` sheet, `USA`; decimals verified from percentage cell formats | [AQR BAB](https://www.aqr.com/Insights/Datasets/Betting-Against-Beta-Equity-Factors-Monthly) |
| QMJ | `QMJ Factors` sheet, `USA`; same unit verification | [AQR QMJ](https://www.aqr.com/Insights/Datasets/Quality-Minus-Junk-Factors-Monthly) |
| LIQ | Column four `LIQ_V`, decimals; `-99` missing | [Wharton current liquidity file](https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/liq_data_1962_2025.txt) |
| Stocks | Daily `Close`, `Volume`, cash dividends and splits; `Adj Close` retained for convention checks | [Yahoo methodology](https://help.yahoo.com/kb/SLN28256.html); independent Nasdaq historical/dividend endpoint URLs are recorded per ticker |

French `-99.99` and `-999` markers are masked before scaling. Blank/error workbook cells become missing. All series use unique `Period[M]` keys. The readers reject duplicate months. Missing factor observations are never filled with zero, carried forward or extrapolated. Returns do not bridge missing months. Interior gaps cause HAC estimation to fail because its lags require regular monthly spacing.

Raw Yahoo daily columns and corporate-action events are cached separately from the workbook data. `data/raw/market/provenance.json` records URLs, download timestamps, package version, units, requested intervals and SHA-256 hashes. `data/raw/updates/provenance.json` does the same for FF5/LIQ, including the failed obsolete liquidity URL. Both market and update hashes are verified during ingestion. `outputs/reports/run_environment.json` records versions and the configuration hash.

The current official liquidity file still stops at **December 2025**. AQR inputs extend through August 2026, and French data through September 2026. Consequently there is no longer complete common ten-factor sample. Maximum-available comparisons are exported separately.

## Stock returns and STOCKHISTORY

The legacy sheet calculates `(Close_t / Close_(t-1)) - 1`. It contains cached closes/volumes for all 15 stocks, January 2020–September 2026, but no surviving STOCKHISTORY call or dividend/corporate-action ledger. [Microsoft documents](https://support.microsoft.com/en-us/excel/functions/stockhistory-function) the last trading-day Close property and does not expose an adjusted-close property. The cached workbook cannot certify dividend treatment.

Prices match vendor split-normalized closes within rounding through the primary period. Total-return proxy differences in dividend months support the conclusion that the legacy calculations exclude dividends. Split tests inspect NVDA’s 2024 action and the cached histories. This is evidence about the supplied series, not a guarantee for every STOCKHISTORY instrument or date.

The revised main analysis compounds **daily cash-dividend reinvestment at the ex-date close**: gross return `(Close_t + Dividend_t) / Close_(t-1)`, with both fields on the same split-normalized share basis. It subtracts same-month French RF after monthly compounding. A split ratio is never applied again to an already split-normalized Close. Cash dividends and complex actions remain provisional where complete independent action data are unavailable.

The previous adjusted-close-ratio method is preserved separately in `data/processed/stock_returns_adjusted_close_previous_method.csv` and the prior run archive. Yahoo's backward dividend adjustment implies gross return `Close_t / (Close_(t-1) - Dividend_t)`, which differs slightly from reinvesting cash at the ex-date close. `independent_return_method_comparison.csv` reports that difference by stock/month. `independent_total_return_comparison.csv` separately reconstructs Nasdaq-based returns for the three names with matching complete observed dividend histories; the other independent series stay missing. No price returns are silently relabeled as total returns.

Estimation re-reads the persisted 17-digit selected inputs from `data/validated/`, with exact file hashes and explicit source qualifications in provenance.json. Four July 2026 FF5 workbook differences are outside the primary period. Without the original dated source vintage, revisions cannot be distinguished conclusively from spreadsheet transcription differences; the earlier official FF5 snapshot matches the new download.

**Publication limitation:** Yahoo is a public vendor rather than a licensed CRSP total-return field. Validate special distributions, spin-offs/exchange offers (including JNJ/Kenvue) and other complex corporate actions against CRSP/Bloomberg/Refinitiv or another licensed total-return source before making submission-grade claims. To use such a source, replace the `load_total_returns` adapter with monthly simple total returns and separately sourced trading-price/volume data; preserve source field definitions, timestamps, adjustment conventions and hashes. Do not feed adjusted closes into dollar-volume calculations.

September 2026 workbook closes differ by more than USD 0.02 from completed vendor month-end closes for every stock. This suggests an incomplete/stale final cached month; its precise cause is unknown. Its raw values are retained, and its dollar-volume ranking signal is excluded from corrected portfolios. This does not affect the February 2020–December 2025 primary period. Earlier provider volume definitions also differ, motivating the daily-dollar-volume sensitivity.

## Models and samples

All regressions include an intercept and use monthly excess returns. The primary table contains **150 stock/model fits**, 15 stocks × ten specifications, on the same **71 months**, February 2020–December 2025. A second 150-fit table reproduces legacy price-return methodology across all stocks. A further 150 fits use each specification’s maximum available sample. Exact CVX checkpoints are validated before corrected-return results are computed.

| Model | Factors added to FF5 |
| --- | --- |
| M1 | None |
| M2 | MOM |
| M3 | BAB |
| M4 | QMJ |
| M5 | LIQ |
| M6 | Original VOL |
| M7 | MOM, BAB, QMJ |
| M8 | MOM, BAB, QMJ, LIQ |
| M9 | MOM, BAB, QMJ, LIQ, original VOL |
| M10 | MOM, BAB, QMJ, LIQ, target-specific leave-one-out VOL |

M9 has ten factors, plus its intercept. M10 uses a genuinely different explanatory portfolio. Its coefficients are tested against FF5, not against M9 with an invalid nested F test.

Maximum-available rows are labeled `maximum_available`. For each extended regression, FF5 is refitted on the **same observations** before computing ΔR² and nested tests. Compare these within pairs; model rankings across unequal samples confound specification and sample changes.

## VOL construction

1. Original signal: month-end workbook trading Close × monthly share volume, an approximation to total dollar turnover.
2. Rank the universe on **previous calendar month’s** signal. No contemporaneous ranking information is used.
3. Return = equal-weighted top-five stock returns minus equal-weighted bottom-five returns. This is a self-financing spread; RF cancels and is not subtracted again.
4. Replication uses legacy price returns. Corrected original VOL uses total-return proxies for portfolio legs.
5. Leave-one-out excludes the target before ranking. The remaining 14 stocks retain **five per leg** and four middle stocks. Alphabetical ticker order breaks signal ties deterministically.
6. Robustness variants use four per leg after exclusion, or lagged sums of daily vendor Close × Volume with five per leg.

Original and revised series and portfolio weights stay separately identifiable. Yahoo Close and Volume are preserved on the vendor’s split-normalized basis, independent of dividend-adjusted Close. They are not represented as reconstructed actual exchange-tape prices. Missing signals or selected-stock returns produce a missing factor, never renormalized portfolios.

The selected stocks create concentration, industry/size exposure and survivorship bias. Direct target inclusion mechanically affects original VOL regressions. LOO removes direct self-inclusion, but does not establish an exogenous liquidity factor. Transaction costs, shorting constraints and financing costs are unmodeled.

## Inference

- Conventional OLS coefficients, standard errors, t, p, 95% intervals, alpha, R²/adjusted R², AIC/BIC and residual statistics are exported.
- Residual standard deviation is `sqrt(SSE / df_resid)`; sample residual SD is separately exported.
- Ordinary nested-model F tests use conventional covariance and matched samples.
- Newey–West/HAC uses Bartlett weights, finite-sample correction, and `floor(4*(N/100)**(2/9))` lags: three at N=71. Coefficient inference uses t with OLS residual degrees of freedom. Additional-factor significance uses distinct asymptotic Wald χ² tests. Sensitivities use 0, 3, 6 and 12 lags.
- Individual extension FDR family: 75 tests (five factors × 15 stocks), separately for OLS F and HAC Wald. BH and dependence-robust BY are exported.
- Joint/specification family: 135 tests (nine nonbaseline models × 15 stocks), separate from individual tests. Each return type and sample has its own family.
- LOO VOL replaces original VOL in a separately labeled revised 75-test family. Volume variants also have clearly labeled 15-test/60-test sensitivity families. Conditional LIQ/VOL tests use a 90-test family. M10 exposure coefficients have a separate 150-coefficient BH table.

Residual autocorrelation, Breusch–Pagan, Jarque–Bera, CUSUM, leverage/Cook’s distance, VIF, factor spanning, industry summaries, rolling 48-month M1/M10 coefficients and expanding-sample fit are exported. Diagnostic p-values are exploratory. All inferential limitations, including small samples and dependent stocks, remain relevant after HAC/FDR.

## Forecast experiment

Contemporaneous factor-model fitted values are explanatory, not forecasts. The optional experiment predicts return t using factors **dated t−2**, trains only on earlier observations, and expands from 48 complete training months. It produces 21 forecasts per stock/model in this sample, compares against each training window’s historical mean, and reports RMSE/MAE and OOS R². No model tuning or standardization uses test observations.

The two-month publication buffer is an assumption. Revised historical factor/price vintages and a short holdout prevent a real-time prediction claim. Negative OOS R² means worse squared-error performance than the expanding historical-mean benchmark. No trading-performance or economic-profitability conclusion follows.

## Code and tests

`main.py` orchestrates the six validated phases. `src/` separates source loading, validation, returns, factor integration, volume portfolios, regression, diagnostics, charts, reporting and optional downloads. `config.yaml` contains tickers/industry mapping, dates, model lists, inputs and output settings.

The pytest suite covers decimal/percent conversion, AQR storage formats, French/liquidity sentinels, duplicate month rejection, missing-month behavior, excess returns, lagged/LOO membership, exact volume and CVX spreadsheet replication, model specifications, independently reconstructed HAC covariance/intervals, paired nested-sample tests, forecast temporal isolation, update-hash rejection, complete primary-sample enforcement, corporate actions and generated-output integrity.

Independent-validation tests additionally cover HTTP-versus-application success, Nasdaq numeric units, per-month factor revisions, split-basis classification, distinct dividend reinvestment conventions, provisional status propagation, missing sessions, unexpected dividend dates, duplicate/malformed events, unavailable official sources, unavailable equity histories and nonfinite input rejection. Critical contradictions block estimation. Incomplete independent verification permits only provisional estimates, with `final_conclusions_permitted=false` propagated into results and reports.

`docs/implementation-plan.md` and `docs/progress.md` record implementation and validation decisions. The default test run reads the generated outputs, so run the pipeline before the full suite on a fresh installation. Tests do not alter original datasets.

Respect each provider’s terms and redistribution restrictions before sharing the raw datasets publicly.


## Workbook feature parity

`python -m src.feature_parity` inventories every populated workbook cell/formula/cache, refits all ten historical model summaries, and audits coefficient and correlation outputs. It also runs at the end of `python main.py`. See `outputs/feature_parity/feature_parity_report.md`.

The user confirms TUR as a 15-stock turnover-sorted return spread: rank previous-month share volume divided by shares outstanding; this month's equal-weighted top-five return minus bottom-five return. Each stock used one most-recent yfinance shares value across the entire history. This supersedes the tentative CVX-growth explanation. Negative TUR returns are expected. The old volume-growth diagnostic is superseded and says nothing about this factor's validity.

The most-recent denominator introduces hindsight if its snapshot postdates historical formation months. It must not be presented as point-in-time research. Exact legacy reconstruction requires the original 15 shares values, retrieval date and consistent split basis. A separate historical-as-of shares version would be a robustness construction. Cached TUR alone cannot supply memberships or leave-one-out TUR. Do not substitute today's shares for the missing original snapshot.

`src/turnover_factor.py` implements lagged equal-weight sorting and target exclusion with explicit inputs, group sizes, no missing-shares imputation and a matching share-basis contract. It does not validate historical availability merely because supplied rows have monthly dates. Independent reconstruction remains blocked by missing original inputs.

`python -m src.turnover_factor --cached-exploratory` runs 15 separately labeled, retrospective cached-TUR fits. The parity audit also produces these when `run_cached_exploratory` is enabled. They use current provisional stock total excess returns over the same 71 months, HAC inference, a new TUR15 BH/BY family, and a separately labeled combined90 sensitivity. Existing original75/revised75 results are unchanged. The additional 15 cached fits are separate from the 450 existing fits. Self-inclusion, hindsight, post-selection and stock-return validation prevent final conclusions.

M9 uses original VOL; M10 uses target-specific leave-one-out VOL with the same published factors. No TUR hypothesis is inserted into their configuration or old testing families. All 49 tests pass. The incomplete Exposures FF5+VOL+QMJ label and stored TUR numerical discrepancies remain documented gaps. See data/reference/tur_user_provenance.json for user-supplied methodology versus independent verification.
