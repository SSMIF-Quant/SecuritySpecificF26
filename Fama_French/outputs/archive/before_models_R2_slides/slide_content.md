# Exact slide content

Two slides, no cover. The standalone deck uses the same 16:9 canvas and Arial typography as the reserved section of `Quant Team Updates.pptx`. The team-copy deliverable replaces only slides 34–35 and preserves the other 35 slides.

## Slide 1 / team slide 34

**Title:** Security Specific - Fama French

**Subtitle:** Research expansion and Python implementation

**Research question:** Do additional equity factors explain stock returns beyond FF5?

**Baseline:** FF5: market, size, value, profitability and investment

**Editable factor table:**

| Addition | Candidate information |
| --- | --- |
| MOM | Recent return persistence |
| BAB | Low-beta effect |
| QMJ | Broader quality characteristics |
| LIQ | Published liquidity-risk return spread |
| VOL | Custom dollar-volume return spread |

**Implementation block:**

Reproducible Python pipeline

- CVX expanded to 15 selected stocks
- 10 models on identical 71 months
- Automated checks, fits and charts
- `python main.py`

**Replication checkpoint:**

Original CVX FF5 reproduced

N = 71, R² = 0.579757

Adjusted R² = 0.547431

Legacy price returns, not the current cash-reinvestment estimate

**Method line:** M9: original VOL; M10: leave-one-out VOL. Monthly excess returns; OLS/HAC/FDR.

**Footnote:** Feb 2020–Dec 2025. Current cash-reinvestment returns remain provisional. Cached TUR uses fixed recent shares: hindsight risk; original inputs and rankings remain unverified.

## Slide 2 / team slide 35

**Title:** Security Specific - Fama French

**Subtitle:** Preliminary cross-stock findings

**Chart 1 title:** Published factors (stocks out of 15)

**Chart 2 title:** VOL variants (stocks out of 15)

Both charts are editable native PowerPoint charts with embedded data workbooks. Values are numbers of stocks, out of 15. Exact legend text: gray = “Higher adjusted R²”; navy = “HAC + BH q < .05”. Both vertical axes have ticks 0, 5, 10, 15; categories and value labels are listed below.

| Chart | Category | Higher adjusted R² | HAC + BH |
| --- | --- | ---: | ---: |
| Published additions | MOM | 6 | 0 |
| Published additions | BAB | 11 | 2 |
| Published additions | QMJ | 5 | 1 |
| Published additions | LIQ | 5 | 2 |
| Volume comparison | Original | 13 | 11 |
| Volume comparison | Leave-one-out | 10 | 4 |

**Interpretation:** BAB most often improves published-factor fit. Forecasting evidence remains weak.

**Validation notice:** PROVISIONAL: 13 stock series still require investigation. Final conclusions are blocked.

**Next steps:** Next: recover TUR shares snapshot, test as-of shares and exclusions, and resolve stock-action gaps.

**Method footnote:** BH q < .05 across 75 tests. LOO VOL replaces 15 hypotheses in a revised 75-test family; BAB survivors: 2 → 1.

**Source footnote:** Sources: current extension and revised-volume tables. Same 71 months, Feb 2020–Dec 2025. Selected stocks, not the market.

## Numerical scope

All return-based charts and interpretations use the current provisional cash-reinvestment analysis. The old CVX checkpoint is the sole historical price-return statistic shown. The two testing families are intentionally distinguished. No archived pre-validation estimate is used as a current finding.
