# Research migration progress

Inputs found: all five supplied files. No existing project source code; this folder lies within a parent git repository.

Inspection: workbook contains cached 15-stock closes/volumes Jan 2020–Sep 2026, factors and CVX regression inputs/results. AQR numeric cells use percentage formats, confirming decimal storage. LIQ preamble identifies fourth column and -99 marker. Yahoo adjusted data available after allowing network access; default sandbox network is unavailable. Source files unchanged.

Implementation follows the user-provided phases; phase evidence will be appended here.

## Completed phase evidence

1. Inventoried every sheet in all three workbooks and both text files. Schema-driven parsers export headers, formula examples, missing/error conventions, coverage and unit evidence. Original five files match their recorded SHA-256 hashes after processing.
2. All nine historical CVX fits reproduce N=71 and saved R²/adjusted R²/alpha/p-values/nested F within 2e-8. Maximum R² error 6.97e-11. All 80 available original VOL returns reproduce within 4.37e-11.
3. Cached 1,717 daily observations per stock for all 15 names, including adjusted/ordinary closes, share volume and corporate actions. Downloaded current official FF5 and liquidity snapshots. Current Wharton liquidity still ends December 2025. September 2026 workbook closes are inconsistent with completed vendor closes for all 15 stocks; raw values remain intact, and that month is excluded from corrected ranking signals. Primary sample unaffected.
4. Executed 450 regressions: 150 common primary total-return-proxy fits, 150 separately labeled legacy price fits, and 150 maximum-available fits. Primary dates and N are identical. Exported 7,380 OLS/HAC coefficient rows plus residual/fitted values and model comparisons.
5. Computed nested conventional F and robust HAC chi-square Wald tests, BH/BY families, conditional LIQ/VOL tests, lag sensitivities, four volume variants, all-stock residual diagnostics, 48-month rolling M1/M10 estimates, expanding fit, and 21-month strictly lagged exploratory forecasts. Added a comparable revised 75-test family replacing original VOL with LOO VOL.
6. Generated 13 figures in 320-DPI PNG and SVG, complete CSV tables, a 19-sheet result workbook, generated reports and README. Reopened every exported workbook sheet: zero error cells. Visually inspected all figures as a contact sheet and key plots individually; fixed short-figure title/subtitle overlaps and p-value rounding. The forecast figure now labels its 21-month evaluation period and assumed publication delay explicitly.

## Review and final verification

An independent read-only review found no current primary estimation or temporal-leakage error. Its important validation findings were fixed: updated factor-cache hashes are checked during ingestion, and a missing primary VOL/LOO endpoint now fails rather than silently shortening the common sample. Added failing-then-passing regression tests for both. Forecast wording changed from factors “known” to factors “dated” two months earlier.

Final `python main.py`: exit 0, 450 fits, 13 figures, 37.7 seconds on the current machine. Final `python -m pytest -q --tb=short`: **19 passed**. `python -m compileall -q main.py src tests`: exit 0.

Remaining methodological limits are explicit in the report: public-vendor total-return proxy and complex corporate actions, revised vintages/assumed publication timing, selected surviving stocks, a 71-month primary period, dependent hypotheses, concentrated endogenous VOL portfolios, and a short exploratory forecast holdout. No missing data or uncomputed findings were invented.

## Independent validation extension (November 12, 2026)

The user's added requirement was implemented within the existing project. The previous tables/reports/workbook are archived in `data/archive/pre_independent_validation/`; all original raw files remain unchanged.

- Fresh immutable snapshots of official French FF5/RF/MOM, AQR USA BAB/QMJ and Pástor author-hosted LIQ were retrieved. Every monthly value and coverage difference is exported. MOM/BAB/QMJ/LIQ match the local files. Four FF5 workbook differences occur only in July 2026; no new change relative to the prior official FF5 download was observed. Original vintage dates are unknown, so revision versus transcription cannot be conclusively distinguished.
- Nasdaq supplied independent daily price/volume histories for all 15 stocks, 1,717 sessions each, January 2020–October 2026. Monthly endpoints and dates agree with Yahoo within tolerance. Two interior daily close differences remain unresolved: AAPL July 9, 2020 and JNJ August 23, 2023. Share-volume differences are retained and not silently corrected or attributed to an unverified cause.
- Nasdaq independently matches 27 dividend events each for AAPL/MSFT/NVDA after explicit split-basis normalization. Other complete independent dividend histories are unavailable. Five observed split events match separately checked original issuer publications, with effective/distribution dates distinguished from first split-adjusted trading dates. Absence of other actions is not certified.
- CRSP/WRDS authentication and Massive/Polygon keys were unavailable; a public Massive probe returned 401. No licensed or paid data access was implied. HTTP retrieval success is distinguished from application-level data availability.
- Main returns now compound cash dividends reinvested at ex-date closes on a common split-normalized basis. The previous adjusted-close-ratio method is preserved, and its distinct backward-adjustment convention is checked numerically. For the three names with independent matched dividend histories, Nasdaq-based monthly returns are separately reconstructed; all other independent return series remain missing.
- Estimation reads the exact persisted, hash-recorded selected datasets from `data/validated/`. The validation gate runs before corrected regressions. Critical contradictions block estimation. Incomplete independent verification permits only provisional estimates, with final conclusions blocked. Status appears in CSV outputs, all charts, the 21-sheet workbook and the research report.
- Current classification: 3 `Validated`, 4 `Validated with caveats`, 13 `Requires investigation`. The current gate records zero unresolved critical monthly endpoint contradictions, `results_provisional=true`, and `final_conclusions_permitted=false`.
- Independent review exposed certification holes involving missing sessions, ignored unexpected dividend dates, malformed/duplicate action rows and nonfinite inputs. Each was covered by a failing-then-passing regression test. A separate isolated failure-case QA run confirmed that all external verification sources unavailable still produces a complete provisional report/gate without crashing.

Final verification after this extension: `python main.py` exit 0 (450 fits, 13 figures, 45.7 seconds); `python -m pytest -q --tb=short` **38 passed**; compileall exit 0. All original and selected-input hashes verified. Reopened every exported workbook sheet: zero error cells. Visually inspected the updated provisional figure label. No final research conclusions are released while the source qualifications remain unresolved.


## Feature-parity correction

The original migration omitted TUR as a research specification, despite importing its cached observations. Full inventory and comparisons now reside in outputs/feature_parity. The summary loader formerly accepted repeated coefficient rows based on model-label prefixes; it now selects numeric N summary rows. All ten historical summaries and all populated coefficient rows are independently refitted. TUR is numerically reproducible but its stored results differ slightly and its source is unidentified. No TUR cross-stock conclusions are permitted. Seven correlation formulas reference the wrong displayed factor pair; the workbook also mixes sample windows. Existing same-sample Python results remain supported for their defined families, not as complete coverage of every workbook label.

Prior tables/reports/presentation were copied to outputs/archive/before_feature_parity. Primary regression tables remain untouched. M9 original VOL / M10 target-specific LOO VOL identities are explicit in config. The complete suite passes 42 tests. Presentation caveats updated only after this audit; no speculative histories or test-family changes.


TUR provenance clarification: the user identifies STOCKHISTORY total share volume / yfinance shares outstanding. Recorded in data/reference/tur_user_provenance.json. Of the primary 71 TUR observations, 25 are negative, ruling out an untransformed turnover ratio. Awaiting transformation/aggregation and historical denominator vintage; no existing estimates or testing families changed.

User follow-up tentatively identifies TUR as a CVX turnover change/growth series created by a teammate. Do not treat intended monthly coverage as confirmed historical denominators. The constant-denominator proportional-growth candidate matches 0/78 stored months; no shares history inferred. Full suite now passes 43 tests. Presentation remains a prior provisional snapshot pending exact construction evidence.


## Confirmed TUR portfolio definition (supersedes tentative growth interpretation)

The user confirms the same 15 stocks, equal-weighted top-five minus bottom-five current-month returns, sorted on previous-month volume/shares outstanding. Each stock used a fixed most-recent yfinance shares value. Negative factor returns are expected; the CVX-growth diagnostic is withdrawn as irrelevant. Missing original snapshot values/date block reconstruction and LOO membership. Later-dated fixed denominators introduce hindsight in historical ranks; a lagged numerator does not eliminate it.

Implemented turnover portfolio constructor and six additional tests; full suite 49 passed. Separately computed 15 cached-TUR exploratory fits and 90-test sensitivity, leaving original75/revised75 and primary tables unchanged. Cached TUR improves adjusted R² in 10/15 and has nine HAC/BH survivors in both TUR15 and combined90. These are retrospective associations, not independently validated or point-in-time factor evidence. Original published-factor/VOL survivor counts do not change in combined90. Presentation caveats updated to explain the fixed-denominator risk; current stock-return limits remain.
