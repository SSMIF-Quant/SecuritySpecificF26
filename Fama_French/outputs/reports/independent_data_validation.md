# Independent data-validation report

**Research status: PROVISIONAL. Final conclusions permitted: False.**

Snapshot: `20261112T191603695285Z`. Every downloaded response is preserved separately, with retrieval time and SHA-256. The five original files and the earlier analysis are unchanged; previous tables/reports/workbook are archived in `data/archive/pre_independent_validation`.

## Validation classifications

| source | classification | justification |
| --- | --- | --- |
| FF5 | Validated with caveats | Official source, geography/definition and units verified; 4 overlapping values differ from local vintage and are retained in the revision table. Historical vintage is distinct from retrieval date. |
| MOM | Validated | Official source, geography/definition and units verified; All overlapping values match local source within tolerance. Historical vintage is distinct from retrieval date. |
| BAB | Validated | Official source, geography/definition and units verified; All overlapping values match local source within tolerance. Historical vintage is distinct from retrieval date. |
| QMJ | Validated | Official source, geography/definition and units verified; All overlapping values match local source within tolerance. Historical vintage is distinct from retrieval date. |
| LIQ | Validated with caveats | Official source, geography/definition and units verified; All overlapping values match local source within tolerance. LIQ is annual-release data ending Dec 2025, not extrapolated. |
| STOCK_AAPL | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; all reported Yahoo cash dividends matched independent ex-dates/amounts after split-basis normalization. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. Unresolved: Interior daily close disagreement; source cause unconfirmed. Month-end agreement and no dividend on the date mean no endpoint-return impact. |
| STOCK_MSFT | Validated with caveats | Independent Nasdaq month-end prices/dates cross-checked; all reported Yahoo cash dividends matched independent ex-dates/amounts after split-basis normalization. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_NVDA | Validated with caveats | Independent Nasdaq month-end prices/dates cross-checked; all reported Yahoo cash dividends matched independent ex-dates/amounts after split-basis normalization. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_AMZN | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_JPM | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_XOM | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_JNJ | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. Unresolved: Interior daily close disagreement; source cause unconfirmed. Month-end agreement and no dividend on the date mean no endpoint-return impact. |
| STOCK_PG | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_KO | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_CAT | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_DUK | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_NEE | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_EMR | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_ITW | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |
| STOCK_CVX | Requires investigation | Independent Nasdaq month-end prices/dates cross-checked; complete independent dividend history unavailable; missing endpoint data are not interpreted as zero events. Provider share-volume differences and any interior daily-price discrepancies are retained in detailed tables. No raw observations replaced. |

Validated means the selected series was cross-checked against its academic origin or an external vendor within stated coverage. Validated with caveats identifies revisions, differing provider conventions or limited coverage. Requires investigation identifies incomplete independent action verification or unresolved observed differences. A matching hash verifies integrity, not truth. Nasdaq and Yahoo are distinct retrieval sources; shared upstream feeds cannot be ruled out.

## External access and limitations

- CRSP/WRDS: no authenticated connection or subscription entitlement was available. No CRSP observations were retrieved or implied.
- Massive/Polygon: neither API key was configured. The public probe returned HTTP 401, API key required. No paid subscription was purchased.
- Nasdaq: all requested historical price/volume responses were schema-checked, including application-level data availability. HTTP 200 alone is never treated as successful verification.
- Nasdaq dividend history supplies matching records for some Nasdaq-listed names. It reports non-Nasdaq history unavailable for the NYSE names. Empty AMZN data do not independently prove zero dividends.
- Complete independent cash-distribution/complex-action ledgers are unavailable for every company. Therefore corresponding total returns and all-stock conclusions remain provisional.

## Factor coverage, definitions and units

| source | field | start | end | rows | observations | missing | absent_months | duplicates | units | retrieved_utc | url | invalid_values | release_lag_months | staleness_note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FF5 | Mkt_RF | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal monthly return | 2026-11-12T19:16:03.696723+00:00 | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip | 0 | 1 | Latest complete month minus last observation; release delays disclosed |
| FF5 | SMB | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal monthly return | 2026-11-12T19:16:03.696723+00:00 | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip | 0 | 1 | Latest complete month minus last observation; release delays disclosed |
| FF5 | HML | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal monthly return | 2026-11-12T19:16:03.696723+00:00 | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip | 0 | 1 | Latest complete month minus last observation; release delays disclosed |
| FF5 | RMW | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal monthly return | 2026-11-12T19:16:03.696723+00:00 | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip | 0 | 1 | Latest complete month minus last observation; release delays disclosed |
| FF5 | CMA | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal monthly return | 2026-11-12T19:16:03.696723+00:00 | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip | 0 | 1 | Latest complete month minus last observation; release delays disclosed |
| FF5 | RF | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal monthly return | 2026-11-12T19:16:03.696723+00:00 | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip | 0 | 1 | Latest complete month minus last observation; release delays disclosed |
| MOM | MOM | 1927-01 | 2026-09 | 1197 | 1197 | 0 |  | 0 | decimal monthly return | 2026-11-12T19:16:03.697044+00:00 | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Momentum_Factor_CSV.zip | 0 | 1 | Latest complete month minus last observation; release delays disclosed |
| BAB | BAB | 1930-12 | 2026-08 | 1149 | 1149 | 0 |  | 0 | decimal monthly return | 2026-11-12T19:16:03.697225+00:00 | https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Betting-Against-Beta-Equity-Factors-Monthly.xlsx | 0 | 2 | Latest complete month minus last observation; release delays disclosed |
| QMJ | QMJ | 1957-07 | 2026-08 | 830 | 830 | 0 |  | 0 | decimal monthly return | 2026-11-12T19:16:03.697406+00:00 | https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Quality-Minus-Junk-Factors-Monthly.xlsx | 0 | 2 | Latest complete month minus last observation; release delays disclosed |
| LIQ | LIQ | 1968-01 | 2025-12 | 761 | 696 | 65 |  | 0 | decimal monthly return | 2026-11-12T19:16:04.156776+00:00 | https://faculty.chicagobooth.edu/-/media/faculty/lubos-pastor/data/liq_data_1962_2025.txt | 0 | 10 | Annual LIQ release; lag is disclosed, not extrapolated |

Official French FF5 (2x3), RF and U.S. MOM were downloaded afresh. Monthly returns are percentage points divided by 100 only after documented missing markers are removed. AQR USA BAB/QMJ use the named factor sheet and USA geography, with numeric decimal storage independently verified from official percentage cell formats. The author-hosted LIQ input uses fourth-column traded LIQ_V, never level/innovation, and -99 is missing. The full source definitions and retrieval evidence appear in the classification/retrieval tables.

| factor | overlapping_observations | changed_values | maximum_difference |
| --- | --- | --- | --- |
| Mkt_RF | 79 | 1 | 0.0001 |
| SMB | 79 | 1 | 0.0003 |
| HML | 79 | 0 | 0.0000 |
| RMW | 79 | 1 | 0.0002 |
| CMA | 79 | 1 | 0.0007 |
| RF | 79 | 0 | 0.0000 |
| MOM | 1197 | 0 | 0.0000 |
| BAB | 1149 | 0 | 0.0000 |
| QMJ | 830 | 0 | 0.0000 |
| LIQ | 696 | 0 | 0.0000 |

Every month is compared by date key in independent_factor_monthly_comparison.csv, including coverage differences and missing observations. FF5 workbook differences predate this verification. Without the original dated source snapshot, historical revisions cannot be distinguished conclusively from spreadsheet transcription. The previous downloaded FF5 snapshot is also compared to distinguish a newly retrieved revision from a pre-existing spreadsheet difference. No newly observed update revision is inferred merely from a workbook difference. Identical MOM/BAB/QMJ observations are evidence of agreement, not evidence that the unknown historical retrieval dates can be reconstructed. LIQ still ends December 2025; no later values are filled.

## Stock price, date and share-volume comparison

| stock | months | month_end_date_mismatches | max_yahoo_nasdaq_close_difference | max_yahoo_nasdaq_volume_relative_difference | max_workbook_nasdaq_volume_relative_difference |
| --- | --- | --- | --- | --- | --- |
| AAPL | 82 | 0 | 0.0000 | 0.0035 | 0.1974 |
| MSFT | 82 | 0 | 0.0000 | 0.0019 | 0.2785 |
| NVDA | 82 | 0 | 0.0001 | 0.0025 | 0.2300 |
| AMZN | 82 | 0 | 0.0000 | 0.0033 | 0.2469 |
| JPM | 82 | 0 | 0.0000 | 0.0145 | 0.2740 |
| XOM | 82 | 0 | 0.0000 | 0.0281 | 0.2002 |
| JNJ | 82 | 0 | 0.0000 | 0.0203 | 0.2268 |
| PG | 82 | 0 | 0.0000 | 0.0134 | 0.2405 |
| KO | 82 | 0 | 0.0000 | 0.0103 | 0.2152 |
| CAT | 82 | 0 | 0.0000 | 0.0218 | 0.2185 |
| DUK | 82 | 0 | 0.0000 | 0.0103 | 0.2567 |
| NEE | 82 | 0 | 0.0000 | 0.0210 | 0.2854 |
| EMR | 82 | 0 | 0.0000 | 0.0314 | 0.2651 |
| ITW | 82 | 0 | 0.0000 | 0.0107 | 0.2868 |
| CVX | 82 | 0 | 0.0000 | 0.0273 | 0.1859 |

All daily observations and monthly endpoints are retained in independent_stock_daily_comparison.csv and independent_stock_monthly_comparison.csv. The final observed trading date is compared between providers in every month; this is an empirical session cross-check, not certification against a complete exchange-calendar archive. Price discrepancies use USD 0.02 tolerance, accommodating legacy rounding. Volume discrepancies use 0.1% tolerance and are never silently rescaled to force agreement. Nasdaq and Yahoo historical closes are empirically consistent with split normalization across the observed splits. Differing consolidated feeds, corrections and volume reporting windows are possible causes of volume differences; exact causes are unconfirmed without feed-level documentation.

The workbook final cached September 2026 month is inconsistent with completed month-end prices across the universe. It is retained raw and excluded from corrected ranking signals. It is outside the primary period. No other workbook observation is overwritten. Interior daily discrepancies are individually listed; agreement at monthly endpoints does not erase them.

## Dividends, splits and total-return calculation

Nasdaq cash amounts are compared on both explicitly identified historical-share and split-normalized bases. A historical amount is divided by the cumulative subsequent split ratio before comparing with Yahoo’s split-normalized per-share dividend. Ex-dates and amounts must match; payment dates are not used to align returns. An unavailable independent event table is recorded as unavailable, never converted to a zero-event table. All event matches and gaps are in independent_action_comparison.csv.

Five nonzero split observations match separately checked original-issuer publications. The anchor table distinguishes distribution/effective dates from first split-adjusted trading dates. It validates these observed events; it does not certify a complete absence of any other actions.

| stock | date | issuer_ratio | provider_ratio | matched | source_url | checked_date | scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | 2020-08-31 | 4 | 4.0000 | True | https://investor.apple.com/dividend-history/ | 2026-11-12 | Original issuer publication checked; does not certify absence of other actions |
| NVDA | 2021-07-20 | 4 | 4.0000 | True | https://nvidianews.nvidia.com/news/nvidia-announces-four-for-one-stock-split-pending-stockholder-approval-at-annual-meeting-set-for-june-3 | 2026-11-12 | Original issuer publication checked; first split-adjusted trading date differs from distribution date |
| NVDA | 2024-06-10 | 10 | 10.0000 | True | https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-first-quarter-fiscal-2025 | 2026-11-12 | Original issuer publication checked; distribution after close June 7 and trading June 10 |
| AMZN | 2022-06-06 | 20 | 20.0000 | True | https://d18rn0p25nwr6d.cloudfront.net/CIK-0001018724/f6c12bbc-aa86-4f1a-8d28-f790dab31a24.pdf | 2026-11-12 | Issuer-hosted original 8-K checked; first split-adjusted trading date |
| NEE | 2020-10-27 | 4 | 4.0000 | True | https://www.sec.gov/Archives/edgar/data/753308/000075330820000165/nee8-kdated09x14x2020.htm | 2026-11-12 | Original issuer SEC filing checked; distribution October 26 and trading October 27 |

The selected revised return reinvests cash dividends at the ex-date close: daily gross return `(C_t + D_t) / C_(t-1)`, compounded within each calendar month. C and D use a common split-normalized share basis, so split ratios are not multiplied a second time. January 2020 is missing because no December 2019 month-end was retrieved. The primary sample begins February 2020. The earlier adjusted-close method is preserved separately. Yahoo’s backward-adjustment convention produces daily gross return `C_t / (C_(t-1) - D_t)` and is numerically checked against Adj Close. These two reinvestment conventions differ slightly; the entire month-by-month difference is exported rather than described as a data error. Both remain provisional when independent action completeness is unavailable.

Where the independent dividend history is complete and matches all observed events (AAPL/MSFT/NVDA in this snapshot), returns are separately reconstructed from Nasdaq closes and its dividend amounts on a common split-normalized basis. Independent monthly return differences are exported in independent_total_return_comparison.csv. Other stocks have missing independent returns with an explicit unavailable-coverage status; their action data are not zero-filled.

## Unresolved concerns and research gate

| source | severity | resolved | date | detail | yahoo_close | nasdaq_close |
| --- | --- | --- | --- | --- | --- | --- |
| AAPL | major | False | 2020-07-09 | Interior daily close disagreement; source cause unconfirmed. Month-end agreement and no dividend on the date mean no endpoint-return impact. | 95.7525 | 95.6825 |
| JNJ | major | False | 2023-08-23 | Interior daily close disagreement; source cause unconfirmed. Month-end agreement and no dividend on the date mean no endpoint-return impact. | 164.5300 | 163.2000 |

Critical problems include invalid prices/volumes, duplicate/missing dates, contradictory dividend adjustments and primary month-end price/date disagreement. They stop corrected regression estimation. Missing independent corporate-action coverage and unresolved interior provider differences allow only explicitly provisional estimation and block final research conclusions. Final conclusions are not authorized merely by higher R² or by a regression passing its numerical tests.

The selected official factors and cash-reinvestment return series are stored in `data/validated/` with file hashes. This directory name denotes audited/selected inputs; source-level qualifications in provenance.json remain binding. Re-run `python main.py` offline to reproduce the checks before estimation. Use `python main.py --verify-download` to create another separately dated external-source snapshot.

## Original-source links

- [French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)
- [AQR BAB](https://www.aqr.com/Insights/Datasets/Betting-Against-Beta-Equity-Factors-Monthly) and [AQR QMJ](https://www.aqr.com/Insights/Datasets/Quality-Minus-Junk-Factors-Monthly)
- [Pástor author data](https://faculty.chicagobooth.edu/-/media/faculty/lubos-pastor/data/liq_data_1962_2025.txt)
- [Yahoo adjustment convention](https://help.yahoo.com/kb/SLN28256.html)
- [Massive adjustment and access context](https://massive.com/knowledge-base/article/is-massives-stock-data-adjusted-for-splits-or-dividends)
