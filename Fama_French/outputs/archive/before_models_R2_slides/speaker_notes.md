# Fama–French subteam update

SSMIF Quant Team Updates, November 12, 2026. Representative of the Fama–French subteam within Security Specific.

Use the two slides in order. The script is approximately four minutes at a measured pace. Pause briefly to let the audience read the charts. The Q&A below is separate from that timing.

## Slide 1 script

I’m representing the Fama–French subteam within Security Specific. Our question is whether adding factors gives us a better explanation of individual stock returns than the standard five-factor model.

FF5 captures market exposure, size, value, profitability and investment. We added momentum to capture recent return persistence, betting against beta for the low-beta effect, and quality minus junk for broader quality characteristics. We also added the published traded liquidity factor and our own high-minus-low dollar-volume portfolio. Those are candidate sources of additional information, rather than assumed improvements.

The main implementation milestone is moving the Excel and Google Sheets work into a reproducible Python pipeline. We expanded the original Chevron analysis to 15 selected stocks across several industries. One command, python main.py, now ingests the inputs, runs the data checks and generates regressions, tables and charts.

The main comparison uses the same 71 months for every stock and model, from February 2020 through December 2025. Liquidity coverage sets that endpoint. We estimate excess returns, include an intercept, and compare each addition against FF5 on identical observations. Conventional OLS reproduces the spreadsheet, while HAC inference and false-discovery adjustments help us assess the added factors.

Across the separately labeled samples, we have 450 existing regression fits, 15 separate cached-TUR fits and 49 passing tests. That is 150 current common-sample fits, with separate legacy and maximum-available comparisons. We also reproduce the original Chevron FF5 R-squared of about 0.580. That checkpoint uses the old price-return method. Our current estimates instead compound cash dividends reinvested at the ex-date close on a split-normalized basis. That return methodology is still provisional where independent corporate-action verification is incomplete.

M9 uses original VOL; M10 uses target-specific leave-one-out VOL. TUR is another lagged high-minus-low return spread, sorted by volume over shares outstanding. Its fixed most-recent shares denominators introduce hindsight risk. Its cached results remain exploratory; original rankings and leave-one-out TUR cannot yet be verified.

## Slide 2 script

These charts show preliminary explanatory results. Gray counts stocks with higher adjusted R-squared, and blue counts additions that remain significant after HAC inference and the stated multiple-testing adjustment.

Among the published factors, BAB improves fit most consistently, for 11 of 15 stocks. In the original 75-test family, two BAB additions survive the five-percent adjusted threshold, both in utilities: Duke and NextEra. Liquidity survives for Microsoft and Caterpillar, quality for Nvidia, and momentum for none. So the improvement we saw in Chevron does not turn into broad, uniform evidence across companies.

The volume result is particularly sensitive to construction. Our original factor ranks the stocks using the previous month’s dollar volume and takes the top-five minus bottom-five return spread. A stock can therefore enter its own explanatory factor. Excluding each target stock reduces fit improvements from 13 stocks to 10. The significant count falls from 11 to four under the revised testing family, reflecting both the new construction and the rerun adjustment. We retain five stocks per leg after exclusion. BAB’s surviving count also falls from two to one, which reinforces caution with borderline results.

Better contemporaneous fit does not establish prediction. Our exploratory forecast experiment uses earlier-dated factors, and its short holdout does not provide dependable evidence of a predictive gain. It also uses revised historical vintages, so this is not a real-time backtest.

We independently checked the academic factor files and cross-checked monthly prices and volumes for all 15 stocks. But 13 stock series still need investigation, mainly because complete independent dividend and corporate-action histories are unavailable, with two unresolved daily price differences as well. The pipeline permits provisional estimates and blocks final conclusions.

Next we’ll resolve those action histories and price gaps, rerun the robustness tests, and examine whether the resulting exposure profiles can help Security Specific compare stocks. We are presenting a research update, not a model ready for live trading.

## Potential questions

**What exactly do the significance counts test?** Each stock’s extension regression tests whether the added factor coefficient is zero, conditional on FF5. The slide uses the incremental HAC Wald p-values after Benjamini–Hochberg adjustment, with q below 0.05. It is not a test that a factor earns a market-wide risk premium.

**Why do the testing families matter?** The original family contains 75 hypotheses: 15 stocks times five individual additions, including original VOL. The revised family replaces those 15 VOL hypotheses with leave-one-out VOL and reruns BH. This changes the p-value distribution and can change other adjusted results. BAB falls from two survivors to one, even though its individual regression p-values are unchanged. The 135 joint/specification tests and 150 M10 coefficient tests are separate families and are not what the charts display.

**How robust are these to dependence and small samples?** HAC uses Bartlett weights, a small-sample correction and three lags at 71 observations. The joint incremental test uses an asymptotic chi-square reference. BH has dependence assumptions; the exported BY adjustment is more conservative. BAB has one survivor under BY in the original family. Seventy-one months and many candidate factors limit power and stability.

**Does adding regressors automatically improve R-squared?** Ordinary R-squared cannot decrease in a nested fit. Adjusted R-squared penalizes additional parameters, which is why the charts use it for the fit comparison. Even higher adjusted R-squared can reflect overfitting. We also examine robust incremental tests, rolling stability and a separate exploratory forecast experiment.

**What happened to the volume factor?** It is a trading-activity spread, not the published liquidity-risk factor. Leave-one-out removes direct contemporaneous self-inclusion, but cannot remove shared sector exposure, concentration, endogeneity or survivorship bias. Four revised-family survivors are JNJ, PG, KO and DUK. That is provisional association, not a verified liquidity premium.

**What do you mean by total returns?** The current calculation compounds daily `(Close + cash dividend) / previous Close`, with the dividend reinvested at the ex-date close. Price and dividend use a common split-normalized basis, so we do not apply split ratios twice. We preserve the earlier backward-adjusted-close method separately. Complete independent action coverage is still missing for most names; we do not treat a plausible adjusted price as proof of a complete return history.

**Why not use CRSP or Massive?** No CRSP/WRDS connection or Massive/Polygon credentials were available. We documented that limitation and did not imply access. Nasdaq supplied independent prices and volumes for all names, but its dividend endpoint does not supply complete histories for the NYSE stocks. AAPL, MSFT and NVDA each have 27 independently matched observed dividend events, and five observed splits match checked issuer publications. AAPL still requires investigation because of its daily close disagreement.

**How weak are the forecast results?** Only one of 150 short stock/model comparisons has positive out-of-sample R-squared against the expanding historical mean. Each has 21 forecast months, April 2024–December 2025, with 48 initial training observations and factors dated two months earlier. Some extensions beat the lagged-FF5 model, but almost all still lose to the mean benchmark. The comparisons are dependent, and the publication-delay buffer and revised vintages limit real-time interpretation.

**Does QMJ duplicate RMW?** There is substantial overlap: QMJ–RMW correlation is about 0.695, and FF5 explains about 79.7% of QMJ’s sample variation. That does not prove redundancy for every stock; Nvidia’s individual QMJ addition survives the original HAC/BH adjustment. We will examine conditional exposures and stability before interpreting it economically.

**How could Security Specific use this?** A validated model could help describe why a stock behaves differently from peers and identify shared exposures. We have not established a stock-selection rule, expected alpha, or economic profitability after costs. Any investment application needs validated returns, stronger robustness and a suitable out-of-sample design.

## Optional third slide

No third slide is necessary for this update. If the team gives us more than five minutes or wants a focused validation discussion, add a follow-up titled “Data validation and next steps.” Cover: academic-source checks complete; 15 external price histories checked; 13 stock series need investigation; resolve complete action coverage and the two daily discrepancies; rerun and review exposures. Keep it a discussion appendix rather than inserting a third slide into the current two reserved slots.

## Speaker emphasis

- Say “preliminary” or “provisional” when discussing return-based estimates.
- Say “stocks with higher adjusted R-squared,” not “stocks that benefit from the strategy.”
- Say “the original 75-test family” when quoting BAB’s two survivors.
- Treat the historical CVX result as replication evidence, not the current total-return estimate.
- Do not describe the selected 15 stocks as a representative sample of the U.S. market.


## Feature-parity audit qualification

The original 450 fits exclude TUR; 15 additional cached-TUR exploratory fits are separately labeled. TUR15 and combined90 sensitivity are new test families, not replacements for original75/revised75. All 49 tests pass. Current primary model results and significance tables are unchanged.

The user confirms TUR uses the 15-stock universe, previous-month turnover ranks, equal-weight top five minus bottom five this-month returns, and a fixed most-recent yfinance shares-outstanding value for each stock. Negative TUR values are portfolio losses, not evidence of turnover growth. The previous CVX-growth interpretation and diagnostic are superseded.

With cached TUR, 10/15 stocks improve adjusted R² and nine survive HAC/BH in TUR15 and combined90. Original published-factor/VOL survivor counts are unchanged in combined90. Do not lead with these TUR counts as validated discoveries: the shares snapshot may postdate formation months, introducing hindsight, and the target can enter its own factor. The stock-return inputs remain provisional. Raw snapshot values/date and memberships are unavailable, so construction replication and LOO TUR cannot be computed. Historical-as-of shares would define a different robustness version. Do not replace the original snapshot with today's values.

The historical CVX refit still has N=71, R²=.635212637 and adjusted R²=.601013822, differing slightly from stored values. Numerical OLS replication is distinct from validating inputs or economic meaning. No final trading or predictive conclusion is justified.
