# Figure guide

**PROVISIONAL:** Independent corporate-action verification is incomplete for most stocks. Final conclusions are blocked by the data-quality gate. All figures use monthly cash-dividend reinvestment returns and the identical 71-month February 2020–December 2025 sample, except the forecast figure, which clearly labels its 21-month evaluation period. PNG files are exported at 320 DPI. SVG files preserve vector shapes and editable text.

| Figure | Purpose |
| --- | --- |
| `model_comparison` | Adjusted R² and within-stock model ranking |
| `incremental_r2` | Unadjusted ΔR² versus matched-sample FF5 |
| `incremental_evidence` | Individual Δ adjusted R² and 75-test HAC BH q-values |
| `cross_stock_summary` | Frequency of improvement and OLS/HAC/FDR significance counts |
| `factor_structure` | Factor correlations and VIF in the complete original-VOL design |
| `factor_exposures` | M10 beta heatmap and conditional HAC coefficient significance |
| `coefficient_intervals` | M10 additional-factor coefficients and pointwise 95% HAC intervals |
| `volume_robustness` | Original versus leave-one-out volume construction |
| `cvx_diagnostics` | CVX actual/fitted returns, residuals and residual autocorrelation |
| `rolling_exposures` | CVX 48-month rolling M10 betas and HAC intervals |
| `model_stability` | All-stock expanding M10 fit and residual Ljung–Box results |
| `industry_comparison` | Descriptive industry mean fit improvements, with group sizes |
| `exploratory_forecasts` | Expanding, lagged-factor forecast evaluation against historical mean/FF5 |

Models: M1 = FF5; M2 = +MOM; M3 = +BAB; M4 = +QMJ; M5 = +LIQ; M6 = +original VOL; M7 = +MOM/BAB/QMJ; M8 = M7+LIQ; M9 = M8+original VOL; M10 = M8+target-specific leave-one-out VOL. All include an intercept. M9 and M10 contain ten factors.

Significance of a beta within M10 differs from the test of adding that factor individually to FF5. Unadjusted coefficient p-values are labeled accordingly. Original VOL can mechanically include the target; use the robustness figure and revised-volume 75-test table when interpreting it. See the research report and CSV tables for exact values and methodological limitations.
