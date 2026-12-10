# SSMIF — Extended Fama-French Factor Model

Security-specific factor research for the SSMIF Multi-Factor Security-Specific
Strategies team. The project builds the Fama-French 5-factor (FF5) model from
scratch and tests whether additional researched factors add genuine explanatory
power for an individual security (test case: CVX).

## Headline result

Of every factor tested — momentum, betting-against-beta, quality, liquidity, and
two custom trading-activity factors — a custom **turnover** factor was the only
one to significantly improve the model:

| Model      | Adj. R² | Incremental F p-value | Significant? |
|------------|---------|-----------------------|--------------|
| FF5        | 0.547   | —                     | —            |
| FF5 + TUR  | 0.601   | 0.003                 | **Yes**      |

Turnover coefficient: β = 0.50, t = 3.12. Raw dollar-volume (VOL) failed
(t = 0.35) because it mostly proxies firm size, which SMB already captures;
dividing volume by shares outstanding isolates a genuine trading-intensity /
liquidity signal.

## Scripts

| File | Purpose |
|------|---------|
| `build_turnover_factor.py` | **Full pipeline** — pulls data, builds the TUR factor (split-adjusted), runs FF5 vs FF5+TUR, reports R²/adj-R²/F-test/t-stats, saves `TUR_factor.csv`. |
| `shares_outstanding.py` | Pulls shares outstanding (yfinance) — input for turnover. |
| `build_ff_workbook.py` | Builds the base FF factor-exposure Excel workbook (LINEST regressions, ranks, hand-built factors). |
| `build_cvx_model.py` | CVX-specific FF5 model workbook. |
| `build_volume_factor.py` | Builds the dollar-volume (VOL) factor and regression. |
| `build_volfactor_errorchange.py` | Volume-factor incremental / error-change test. |
| `build_7factor_model.py` | Extended 7-factor model workbook. |

## Data sources

- **FF5 & Momentum** — Kenneth French Data Library
- **BAB & QMJ** — AQR Data Library
- **Liquidity** — Pástor–Stambaugh
- **Prices & volume** — Excel `STOCKHISTORY`
- **Shares outstanding** — Yahoo Finance via `yfinance`

## Method notes

- **Factor construction:** monthly long/short — rank the 15-stock universe by the
  *prior* month's characteristic (1-month lag, no look-ahead), long the top 5,
  short the bottom 5, factor return = long avg − short avg.
- **Split fix:** split-adjusted volume divided by point-in-time share counts
  inflated turnover for NVDA/AMZN up to ~25×. Using one fixed (most recent) share
  count per stock puts numerator and denominator on the same basis.
- **Evaluation:** adjusted R² + incremental F-test (5% threshold) + coefficient
  t-stats, plus a factor correlation matrix for collinearity.

## Usage

```bash
pip install pandas numpy scipy yfinance pandas_datareader
python build_turnover_factor.py        # runs the full pipeline, prints results
```

## Limitations / next steps

Single security, 71-month sample (an unusual COVID + energy regime), thin
15-stock universe, in-sample only. Next: generalize across the universe and
out-of-sample, backtest the factor, and open a balance-sheet factor thread
(Beneish M-score, "Lazy Prices" filing-text changes).
