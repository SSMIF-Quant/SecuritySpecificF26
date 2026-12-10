# Model testing and R² presentation

Two slides for the Security Specific Fama–French section. Approximately 3–5 minutes including pauses. Data limitations are retained here for oral delivery, as requested; no provisional-data notice appears on the slides. Turnover work is paused and is outside this revision.

## Slide 1 script

Our research asks whether additional equity factors explain individual stock returns beyond the Fama–French five-factor model. This slide shows exactly what we tested and how the comparison works.

Read the matrix from left to right. Every row includes FF5: market exposure, size, value, profitability and investment. The filled circles show the additional factors in each specification. M1 is the baseline. M2 through M6 add one factor at a time: momentum, betting against beta, quality minus junk, traded liquidity, and our custom dollar-volume portfolio. These single additions let us isolate each factor's incremental contribution to fit.

M7 combines momentum, BAB and QMJ. M8 also includes liquidity. M9 adds original VOL, giving the full ten-factor specification. M10 keeps the same published factors but replaces original VOL with a separate leave-one-out version for each target stock. That distinction matters because a stock can otherwise enter its own explanatory portfolio. Exclusion happens before the lagged portfolio ranking.

The workflow on the right starts with one identical sample: 71 monthly observations from February 2020 through December 2025 for all 15 stocks. We regress each stock's total return minus the risk-free rate on the selected factors and an intercept. That gives 150 primary stock-model regressions.

We then compare R-squared and adjusted R-squared against FF5. A separate step asks whether the added factors are statistically significant: conventional nested F-tests, HAC robust Wald tests and multiple-testing adjustments. So the model-fit comparison and the significance test answer different questions. The next slide focuses specifically on ordinary R-squared.

## Slide 2 script

Each cell here is the R-squared from one stock-model regression. Stocks are the rows, and M1 through M10 are the specifications we just saw. Darker cells mean more of the monthly excess-return variation is explained in sample. Every cell uses the same dates, which makes the comparison consistent.

Start with M1, the FF5 baseline, and move across a stock's row to see what the extensions add. The bottom row is the equally weighted average of the 15 separate stock R-squared values. It is not the R-squared of a pooled regression or a portfolio.

Across these selected stocks, mean R-squared is about 54.1 percent for FF5. The single-factor additions bring it to about 55 to 56 percent for the published extensions, while original VOL brings the mean to about 61.7 percent. Combining the published extensions in M8 produces about 59.4 percent.

M9 has the highest mean here, about 65.9 percent. Replacing its original VOL factor with leave-one-out VOL in M10 reduces the mean to about 62.2 percent. Both use ten factors; the difference comes from the construction of VOL, not a different number of regressors. This is why the robustness comparison matters alongside the headline fit.

There are two qualifications I want to state aloud. First, ordinary R-squared cannot decrease when we add regressors to a nested OLS model on the same observations. Higher R-squared therefore does not, by itself, establish a useful factor. We also examine adjusted R-squared, robust significance and model stability. It does not establish predictive ability either; these are contemporaneous explanatory regressions.

Second, the current stock-return inputs still have unresolved independent corporate-action validation. These results remain provisional, and the 15 selected companies are not a representative sample of the whole market. Our next step is to resolve those input gaps and assess which incremental exposures remain robust before applying them to Security Specific stock analysis.

## Brief Q&A

**Why use the same dates?** Different observations can change R² independently of the factor choice. Every displayed regression uses the common 71-month sample.

**Is this ordinary or adjusted R²?** The heatmap shows ordinary R². Adjusted R² penalizes added parameters and is exported separately in `outputs/tables/primary_adj_r2.csv`.

**What does the mean row mean?** The arithmetic average of the 15 stock-level R² values. Each company has equal weight. It is not a pooled model and has no inferential confidence interval here.

**How do M9 and M10 differ?** Both have FF5 plus MOM, BAB, QMJ, LIQ and VOL. M9 uses the original 15-stock VOL portfolio; M10 excludes the target stock and retains five stocks in each leg of the remaining 14. These two VOL constructions are not nested regressors, so their R² values need not be ordered.

**How is significance assessed?** Conventional nested F-tests are separate from HAC Wald tests. At 71 months, Bartlett/Newey–West HAC uses three lags and a finite-sample correction. Incremental robust tests use an asymptotic chi-square reference. BH/BY families are explicitly labeled; original75 and revised75 each contain 15 stocks × five individual additions. Joint/specification tests use a separate family.

**Why does original VOL produce such high fit?** It can contain the target stock's contemporaneous return. Leave-one-out removes that direct mechanical exposure, but concentration, common exposures and selection still require caution.

**Can we use this to predict returns?** This chart does not test prediction. The separate exploratory forecast exercise has not established dependable predictive improvement.

**Which data limitations should I mention?** Thirteen stock series still require investigation, mainly independent action coverage, plus retained daily price discrepancies. Current total-return estimates remain provisional. State this orally; the slide deliberately omits the notice at your request.
