# Sources for the model-testing and R² slides

Turnover work is paused. This revision uses only existing M1–M10 common-sample results. No analysis was rerun or changed to produce the slides. No provisional notice is shown on the slides at the user's request; the current data-quality limitations remain in the speaker script and Q&A.

## Slide 1: exact model specification and testing procedure

- `config.yaml`, `models.M1` through `models.M10`, defines the factor columns. Every model includes Mkt_RF, SMB, HML, RMW and CMA. `src/regression.py`, `run_suite`, replaces VOL with the target's leave-one-out series for M10. `src/volume_factor.py` excludes the target before the lagged ranking, retaining five stocks per leg.
- M2 MOM; M3 BAB; M4 QMJ; M5 LIQ; M6 original VOL; M7 MOM/BAB/QMJ; M8 those three plus LIQ; M9 M8 plus original VOL; M10 M8 plus target-specific LOO VOL. The visible matrix and `charts/model_specification_matrix.csv` reproduce those definitions.
- `outputs/tables/regression_results.csv`, physical lines 152–301 (header is line 1), predicate `return_type=total_return, sample=common_primary`: 150 rows = 15 stocks × ten models. Each has n=71, start=2020-02 and end=2025-12. No maximum-available or legacy-price fits are mixed into the display.
- Dependent variable: monthly cash-reinvestment total return minus same-month RF. Intercept plus factor columns; OLS implemented by statsmodels. The stock return methodology and independent-action limitations remain documented in the research reports.
- `src/regression.py`, `fit_model`: conventional nested OLS F-tests and separate HAC joint Wald tests. Bartlett/Newey–West covariance with finite-sample correction and lag floor(4*(N/100)^(2/9)) = 3 for N=71. Added-factor robust joint inference uses an asymptotic chi-square reference.
- Original75 and revised75 are separately labeled individual-addition BH/BY testing families; joint/specification tests use separate families. The visual workflow does not imply one correction over every output or that F and Wald tests are interchangeable.

## Slide 2: exact R² values and averages

- `outputs/tables/primary_r2.csv`, physical lines 2–16 in displayed stock order, columns M1–M10: all 150 exact R² cells. Each cell is verified against its stock/model row in `regression_results.csv` using the primary-sample predicate above.
- Slide labels round ordinary R² to two decimals. Color uses one scale from 0 to 1; it does not encode significance. Raw values are reproduced in `charts/model_r2_heatmap_data.csv`.
- Mean row is the arithmetic mean across the 15 stock rows for each model. Exact averages are in `charts/model_r2_means.csv`. These are means of separate regression R² values, not pooled-model or portfolio R².
- R² = 1 − residual sum of squares / centered total sum of squares. Ordinary R² and adjusted R² are distinct. Adjusted R² is not displayed here; it remains in `outputs/tables/primary_adj_r2.csv`.
- Speaker's percentage figures equal these exact means ×100, rounded to one decimal:

| model   |   mean_R2 |   mean_percent |
|:--------|----------:|---------------:|
| M1      |  0.540557 |      54.055716 |
| M2      |  0.551656 |      55.165605 |
| M3      |  0.559766 |      55.976622 |
| M4      |  0.551879 |      55.187931 |
| M5      |  0.555662 |      55.566197 |
| M6      |  0.617188 |      61.718846 |
| M7      |  0.579173 |      57.917299 |
| M8      |  0.594375 |      59.437530 |
| M9      |  0.658809 |      65.880915 |
| M10     |  0.622343 |      62.234340 |

## Input fingerprints

- `outputs/tables/primary_r2.csv`: `b74f84d703285d8fd76bf9feb882f6ed276f38c21036cea2671e6004aa4a19fe`
- `outputs/tables/regression_results.csv`: `920ff1d1276180d6585a92cede7b46339a93ba72062d9f8e5a04826ff4efb073`
- `config.yaml`: `0e9599aeeb1db81a241ee188ff182777b0d7ab509daa01abf52f9c29e0baf5b5`
- `Quant Team Updates.pptx`: `8559421d8d2c513755950d4c6bfc1f4263a9926715ac30f46de5c50d05d1bbea`
