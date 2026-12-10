# Source inspection and data dictionary

Original files are preserved. Immutable copies and SHA-256 hashes are recorded in `source_manifest.json`. All dates below are monthly keys, with no positional source-row assumptions.

## Coverage of selected series

| source | field | start | end | rows | observations | missing | absent_months | duplicates | units |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FF5 | Mkt_RF | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal return |
| FF5 | SMB | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal return |
| FF5 | HML | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal return |
| FF5 | RMW | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal return |
| FF5 | CMA | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal return |
| FF5 | RF | 1963-07 | 2026-09 | 759 | 759 | 0 |  | 0 | decimal return |
| BAB | BAB | 1930-12 | 2026-08 | 1149 | 1149 | 0 |  | 0 | decimal return |
| QMJ | QMJ | 1957-07 | 2026-08 | 830 | 830 | 0 |  | 0 | decimal return |
| MOM | MOM | 1927-01 | 2026-09 | 1197 | 1197 | 0 |  | 0 | decimal return |
| LIQ | LIQ | 1968-01 | 2025-12 | 761 | 696 | 65 |  | 0 | decimal return |

## Units and transformations

- Legacy FF5, RF and auxiliary factors are already decimals. They agree with independently loaded source files as documented below.
- French CSV monthly factors are percentage points. Divide by 100 after replacing -99.99/-999; annual rows are excluded by six-digit month keys.
- AQR USA BAB/QMJ cells have `0.00%` formats and decimal numeric values. No division by 100 is applied. Blank cells remain missing.
- Liquidity uses column four, LIQ_V, in decimal units. The -99 sentinel is missing, not a return. The series matches the cached workbook decimal values.
- Workbook prices are USD/share and volumes are share counts. Approximate dollar volume is month-end close times monthly volume.
- Downloaded vendor Close, Volume and cash dividends are preserved independently from Adj Close. Main returns compound daily cash reinvestment; the former adjusted-close method remains a separate comparison.
- No factor observations are zero-filled, extrapolated, or forward-filled. Interior missing months stop HAC estimation rather than being treated as adjacent months.

## Overlap with spreadsheet factor values

| factor | overlap_n | max_absolute_difference | mean_absolute_difference | source |
| --- | --- | --- | --- | --- |
| Mkt_RF | 79 | 0.0001 | 0.0000 | official French CSV, percent divided by 100; downloaded snapshot |
| SMB | 79 | 0.0003 | 0.0000 | official French CSV, percent divided by 100; downloaded snapshot |
| HML | 79 | 0.0000 | 0.0000 | official French CSV, percent divided by 100; downloaded snapshot |
| RMW | 79 | 0.0002 | 0.0000 | official French CSV, percent divided by 100; downloaded snapshot |
| CMA | 79 | 0.0007 | 0.0000 | official French CSV, percent divided by 100; downloaded snapshot |
| RF | 79 | 0.0000 | 0.0000 | official French CSV, percent divided by 100; downloaded snapshot |
| BAB | 79 | 0.0000 | 0.0000 | AQR USA column, decimal storage verified using percentage cell format |
| QMJ | 79 | 0.0000 | 0.0000 | AQR USA column, decimal storage verified using percentage cell format |
| MOM | 79 | 0.0000 | 0.0000 | French monthly block only, percent divided by 100; -99.99/-999 missing |
| LIQ | 72 | 0.0016 | 0.0001 | Pástor–Stambaugh fourth column LIQ_V; decimal, -99 missing; data\raw\updates\liquidity.txt |

## Available sample

{
  "primary_start": "2020-02",
  "primary_end": "2025-12",
  "primary_n": 71,
  "common_start": "2020-02",
  "common_end": "2025-12",
  "common_n": 71,
  "excluded_workbook_signal_months": [
    "2026-09"
  ],
  "extension_status": "No longer complete common sample is supported by the available liquidity observations."
}

## Workbook sheets

### Fama_French.xlsx

Actual format: Office Open XML workbook.

- **Dashboard**: dimensions [None, None], 15 nonempty rows, 0 dated rows (None to None), 2 formulas, 0 cached error cells.
  Header labels: 1: Model, 2: Adjusted R², 3: Incremental F-test p-value, 4: Significant?.
- **Regression ResultsCorr Matrix**: dimensions [None, None], 81 nonempty rows, 0 dated rows (None to None), 323 formulas, 0 cached error cells.
  Header labels: 1: Model, 2: N, 3: R², 4: Adjusted R², 5: Monthly Alpha, 6: Alpha p-value, 7: Predictor Columns, 8: ΔR² vs FF5, 9: Incremental F-test p-value, 10: Significant?.
  Header labels: 1: Model, 2: Factor, 3: Beta, 4: Standard Error, 5: t-statistic, 6: p-value, 7: Significant?.
- **Factor Data**: dimensions [None, None], 80 nonempty rows, 79 dated rows (2020-01 to 2026-07), 79 formulas, 0 cached error cells.
  Header labels: 1: Month, 2: Mkt_RF, 3: SMB, 4: HML, 5: RMW, 6: CMA, 7: RF, 8: QMJ, 9: MOM, 10: BAB, 11: LIQ, 12: VOL_Custom.
- **Regression Data**: dimensions [None, None], 80 nonempty rows, 78 dated rows (2020-02 to 2026-07), 1092 formulas, 0 cached error cells.
  Header labels: 1: Month, 2: CVX, 3: AAPL, 4: MSFT, 5: Mkt_RF, 6: SMB, 7: HML, 8: RMW, 9: CMA, 10: VOL, 11: QMJ, 12: MOM, 13: BAB, 14: LIQ, 15: TUR.
- **Stock Data**: dimensions [None, None], 83 nonempty rows, 81 dated rows (2020-01 to 2026-09), 2510 formulas, 0 cached error cells.
  Header labels: 1: Month, 2: AAPL, 3: MSFT, 4: NVDA, 5: AMZN, 6: JPM, 7: XOM, 8: JNJ, 9: PG, 10: KO, 11: CAT, 12: DUK, 13: NEE, 14: EMR, 15: ITW, 16: CVX, 17: AAPL, 18: MSFT, 19: NVDA, 20: AMZN, 21: JPM, 22: XOM, 23: JNJ, 24: PG, 25: KO, 26: CAT, 27: DUK, 28: NEE, 29: EMR, 30: ITW, 31: CVX, 32: AAPL, 33: MSFT, 34: NVDA, 35: AMZN, 36: JPM, 37: XOM, 38: JNJ, 39: PG, 40: KO, 41: CAT, 42: DUK, 43: NEE, 44: EMR, 45: ITW, 46: CVX, 47: AAPL, 48: MSFT, 49: NVDA, 50: AMZN, 51: JPM, 52: XOM, 53: JNJ, 54: PG, 55: KO, 56: CAT, 57: DUK, 58: NEE, 59: EMR, 60: ITW, 61: CVX, 62: VOL.
- **Stock Returns**: dimensions [None, None], 82 nonempty rows, 80 dated rows (2020-02 to 2026-09), 1280 formulas, 0 cached error cells.
  Header labels: 1: Month, 2: AAPL, 3: MSFT, 4: NVDA, 5: AMZN, 6: JPM, 7: XOM, 8: JNJ, 9: PG, 10: KO, 11: CAT, 12: DUK, 13: NEE, 14: EMR, 15: ITW, 16: CVX.
- **Exposures**: dimensions [None, None], 6 nonempty rows, 0 dated rows (None to None), 1 formulas, 0 cached error cells.
- **READ ME**: dimensions [None, None], 35 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.

### Betting Against Beta Equity Factors Monthly.xlsx

Actual format: Office Open XML workbook.

- **BAB Factors**: dimensions [4930, 31], 1162 nonempty rows, 1149 dated rows (1930-12 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **Definition**: dimensions [53, 2], 6 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.
- **Data Sources**: dimensions [56, 11], 37 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.
  Header labels: 2: Data Type, 4: Universe, 6: Date Range, 9: Source.
- **--> Additional Global Factors**: dimensions [None, None], 0 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.
- **MKT**: dimensions [1888, 31], 1209 nonempty rows, 1202 dated rows (1926-07 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **SMB**: dimensions [1888, 31], 1210 nonempty rows, 1202 dated rows (1926-07 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **HML FF**: dimensions [1888, 31], 1210 nonempty rows, 1202 dated rows (1926-07 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **HML Devil**: dimensions [1888, 31], 1215 nonempty rows, 1202 dated rows (1926-07 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **UMD**: dimensions [1888, 31], 1204 nonempty rows, 1196 dated rows (1927-01 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **ME(t-1)**: dimensions [1222, 31], 1210 nonempty rows, 1203 dated rows (1926-07 to 2026-09), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: HKG, 3: DEU, 4: ITA, 5: GBR, 6: USA, 7: FRA, 8: PRT, 9: DNK, 10: NOR, 11: FIN, 12: CAN, 13: JPN, 14: BEL, 15: SWE, 16: ISR, 17: GRC, 18: NZL, 19: AUT, 20: ESP, 21: NLD, 22: AUS, 23: IRL, 24: SGP, 25: CHE, 26: Global Ex USA, 27: Global, 28: Europe, 29: North America, 30: Pacific.
- **RF**: dimensions [1849, 30], 1209 nonempty rows, 1203 dated rows (1926-07 to 2026-09), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: Risk Free Rate.
- **Sources and Definitions**: dimensions [95, 19], 5 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.
- **Disclosures**: dimensions [2, 2], 1 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.

### Quality Minus Junk Factors Monthly.xlsx

Actual format: Office Open XML workbook.

- **QMJ Factors**: dimensions [1888, 31], 1111 nonempty rows, 830 dated rows (1957-07 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **Definition**: dimensions [48, 2], 5 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.
- **Data Sources**: dimensions [58, 11], 37 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.
  Header labels: 2: Data Type, 4: Universe, 6: Date Range, 9: Source.
- **--> Additional Global Factors**: dimensions [None, None], 0 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.
- **MKT**: dimensions [1888, 31], 1209 nonempty rows, 1202 dated rows (1926-07 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **SMB**: dimensions [1888, 31], 1210 nonempty rows, 1202 dated rows (1926-07 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **HML FF**: dimensions [1888, 31], 1210 nonempty rows, 1202 dated rows (1926-07 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **HML Devil**: dimensions [1888, 31], 1215 nonempty rows, 1202 dated rows (1926-07 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **UMD**: dimensions [1888, 31], 1204 nonempty rows, 1196 dated rows (1927-01 to 2026-08), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: AUS, 3: AUT, 4: BEL, 5: CAN, 6: CHE, 7: DEU, 8: DNK, 9: ESP, 10: FIN, 11: FRA, 12: GBR, 13: GRC, 14: HKG, 15: IRL, 16: ISR, 17: ITA, 18: JPN, 19: NLD, 20: NOR, 21: NZL, 22: PRT, 23: SGP, 24: SWE, 25: USA, 26: Global, 27: Global Ex USA, 28: Europe, 29: North America, 30: Pacific.
- **ME(t-1)**: dimensions [1988, 31], 1210 nonempty rows, 1203 dated rows (1926-07 to 2026-09), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: HKG, 3: DEU, 4: ITA, 5: GBR, 6: USA, 7: FRA, 8: PRT, 9: DNK, 10: NOR, 11: FIN, 12: CAN, 13: JPN, 14: BEL, 15: SWE, 16: ISR, 17: GRC, 18: NZL, 19: AUT, 20: ESP, 21: NLD, 22: AUS, 23: IRL, 24: SGP, 25: CHE, 26: Global Ex USA, 27: Global, 28: Europe, 29: North America, 30: Pacific.
- **RF**: dimensions [1849, 30], 1209 nonempty rows, 1203 dated rows (1926-07 to 2026-09), 0 formulas, 0 cached error cells.
  Header labels: 1: DATE, 2: Risk Free Rate.
- **Sources and Definitions**: dimensions [95, 19], 5 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.
- **Disclosures**: dimensions [2, 2], 1 nonempty rows, 0 dated rows (None to None), 0 formulas, 0 cached error cells.

### F-F_Momentum_Factor.csv

Actual format: CSV with preamble and annual block.

```text
This file was created using the 202609 CRSP database.  It
contains a momentum factor, constructed from six value-weight portfolios formed
using independent sorts on size and prior return of NYSE, AMEX, and NASDAQ stocks
Mom    is the average of the returns on two (big and small) high prior return portfolios
minus the average of the returns on two low prior return portfolios.  The portfolios
are constructed monthly.  Big means a firm is above the median market cap on the NYSE
at the end of the previous month; small firms are below the median NYSE market cap.
Prior return is measured from month -12 to - 2.  Firms in the low prior return
portfolio are below the 30th NYSE percentile.  Those in the high portfolio are above
the 70th NYSE percentile.

Missing data are indicated by -99.99 or -999.

,Mom

Annual Factors:
January-December 
,Mom
```

### liq_data_1962_2025.txt

Actual format: whitespace TXT with % comments.

```text
% LIQUIDITY FACTORS OF PASTOR AND STAMBAUGH (JPE 2003) UPDATED THROUGH DEC 2025
% Column 1: Month
% Column 2: Levels of aggregated liquidity (Figure 1 in the paper)
% Column 3: Innovations in aggregated liquidity (non-traded liquidity factor; equation(8); the main series)
% Column 4: Traded liquidity factor (LIQ_V, 10-1 portfolio return)
% Note: The traded factor is the value-weighted return on the 10-1 portfolio from a sort on historical
% liquidity betas. This procedure is simpler than sorting on predicted betas (as in the original study)
% and through 2025 it is similarly successful at creating a spread in post-ranking betas. The traded
% factor has a positive and significant alpha through 2025, consistent with liquidity risk being priced.
%
% Month	Agg Liq.	Innov Liq (eq8)	Traded Liq (LIQ_V)
```

Full formula examples, error locations and sheet inventories are in `source_inventory.json`. The legacy Exposures sheet contains a cached #ERROR! and is not used as a source of regression results. Missing January VOL and unavailable later LIQ cells are expected. Existing source defects were preserved.

## STOCKHISTORY assessment

The cached workbook contains imported prices and formulas for price ratios, dollar volume and lagged ranks. It has no surviving STOCKHISTORY call or dividend/corporate-action ledger establishing a total-return convention. Microsoft documents Close as the last trading-day close and provides no adjusted-close property in STOCKHISTORY. Therefore the workbook alone cannot certify dividend or split adjustment. The separate comparison table tests its monthly closes and returns against vendor split-normalized Close and dividend-adjusted Adj Close. Absence of a split discontinuity and close agreement support, but do not guarantee, split normalization. The original series is always labeled price returns.

The workbook-vendor monthly audit flags 2026-09: every stock close differs by more than USD 0.02 from its final vendor month-end close. This is consistent with an incomplete or stale cached month, but its cause cannot be proved. Those monthly dollar-volume signals are excluded from corrected portfolio formation while the original observations and exact legacy replication are retained. No primary-period month is affected. Share-volume differences also occur between providers, and close rounding affects precision. See workbook_market_monthly_audit.csv for all dates and stocks.

Yahoo adjusted closes account for splits and dividends according to its published methodology. Their ratios are preserved as the prior vendor total-return proxy. Revised main returns use cash dividends reinvested at each ex-date close, compounded monthly on a common split-normalized basis. Neither is a certified CRSP total-return field. CRSP or another licensed institutional total-return source is preferred for submission-grade replication, especially around spin-offs (including JNJ/Kenvue), special distributions, revisions, and other complex corporate actions.
