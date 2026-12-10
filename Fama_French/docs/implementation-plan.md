# Fama–French migration implementation plan

Goal: migrate the supplied spreadsheet to an executable, audited Python research project and compute the requested results.

Architecture: immutable input snapshots, schema-driven parsers, explicit monthly decimal returns, a separate exact legacy replication, total-return research, conventional and HAC inference, machine-readable tables, static publication charts, and a generated report. The detailed user specification is the governing research design. The user explicitly requested continuous implementation and execution; no additional design approval is needed.

## Global constraints

- Never edit the five supplied source files; record SHA-256 hashes.
- Discover headers and monthly rows by content, never source row offsets.
- Preserve original price/volume observations and cached returns.
- Fail validation rather than invent data, fill factor returns, or relabel price returns.
- Primary period: 2020-02 through 2025-12. Separately determine available extended coverage.
- All 15 stocks, identical primary observations, intercept plus specified factors.
- M1–M9 as requested. M10 uses target-specific leave-one-out VOL with fixed five stocks per leg after exclusion, versus original VOL in M9.
- Yahoo dividend/split adjusted closes are a documented total-return proxy. Keep an offline cached run; institutional total returns remain a stronger optional replacement.

## Tasks and validation

- [x] Phase 1: inspect every workbook sheet, text preambles, schemas, date coverage, formats, missing values, formula/error inventory. Write source inventory and load standardized factors. Test units, duplicate rejection, missing months and sentinel handling.
- [x] Phase 2: fit exact cached CVX regression data; compare all nine saved models, including N, R², adjusted R², alpha and F p-values. Stop the main analysis on replication failure.
- [x] Phase 3: recover all price/volume and return blocks; reconstruct original lagged VOL and compare cached factor. Download/cache total-return data with corporate actions, validate coverage and compare workbook price returns. Build original, leave-one-out and a daily-dollar-volume sensitivity.
- [x] Phase 4: fit ten models per stock on the common original period, and separately extended common / optional maximum samples. Export fit, coefficients, residuals, nested OLS F, HAC Wald and FDR families. No longer complete common sample is available.
- [x] Phase 5: VIF, correlations/spanning regressions, residual autocorrelation/heteroskedasticity, rolling exposures and expanding stability. A strictly lagged-factor forecast experiment, with training-only transformations and historical-mean benchmark, is explicitly exploratory because source vintages are revised.
- [x] Phase 6: interpretable multi-panel charts as 320-DPI PNG and SVG, finished result workbook, concise generated Markdown report, source notes, README, dependency lock. Full pytest and single-command pipeline passed; charts visually inspected and workbook reopened/audited.

## Research decisions

- HAC Bartlett covariance, small-sample correction, Student t coefficient inference; bandwidth floor(4*(N/100)^(2/9)); robust joint Wald chi-square is distinct from ordinary nested F.
- FDR on the 75 individual extension hypotheses (15 stocks × five additions), and a separately identified family across all nonbaseline model hypotheses. Cross-stock dependence is a limitation; add Benjamini–Yekutieli sensitivity.
- Original monthly dollar volume is month-end close × monthly volume. Corrected factor uses total returns for legs. Daily sum(close × volume) is a transparent measurement sensitivity, not a claimed superior economic factor.
- No claim of prediction from contemporaneous realized factor regressions. Forecasting uses factors lagged two months to allow publication delay, 48 initial training months and expanding estimation. No tuned hyperparameters or investment-performance claims.
