# Presentation evidence audit

Audit completed before slide authoring. Only the current outputs were used for empirical claims. The historical CVX checkpoint is explicitly labeled a price-return replication.

- Regressions: 450 = 150 current common-sample + 150 legacy price common-sample + 150 maximum-available. The current primary analysis has 15 stocks × 10 specifications and 71 identical months, February 2020–December 2025.
- Tests: 49 passed in a fresh run; full output in the private build directory.
- CVX legacy checkpoint: N=71, R²=0.579757141, adjusted R²=0.547430767. This is not the current cash-reinvestment FF5 estimate.

## Current individual-addition family

| Factor | Higher adjusted R² | HAC + BH q < .05 | Surviving stocks |
| --- | ---: | ---: | --- |
| MOM | 6/15 | 0/15 | none |
| BAB | 11/15 | 2/15 | DUK, NEE |
| QMJ | 5/15 | 1/15 | NVDA |
| LIQ | 5/15 | 2/15 | MSFT, CAT |
| VOL | 13/15 | 11/15 | AAPL, NVDA, AMZN, JNJ, PG, KO, CAT, DUK, NEE, EMR, ITW |

## Material qualifications

- All current return-based estimates are provisional. Main returns now compound daily cash-dividend reinvestment on a split-normalized share basis and subtract same-month RF. Full independent action completeness is unavailable for most companies.
- Original-family BH correction includes 75 p-values: 15 stocks × five individual additions, including original VOL. It does not cover every number in the project.
- The revised 75-test family replaces original VOL with target-specific leave-one-out VOL. LOO VOL improves adjusted R² for 10/15 and survives BH for 4/15 (JNJ, PG, KO, DUK). BAB then has one survivor, NEE, rather than two. The presentation must disclose the change in family.
- Significance threshold is 5%. HAC uses Bartlett Newey–West covariance, small-sample correction, three lags at N=71, and an asymptotic Wald chi-square incremental test. Ordinary nested OLS F tests are distinct. BY sensitivity is more conservative.
- The forecast experiment has 21 evaluation months, April 2024–December 2025, with 48 initial training observations and two-month-lagged factors. Only 1/150 stock/model comparisons beats the expanding historical mean. Revised vintages and assumed publication delay preclude a real-time prediction claim.
- Thirteen stock input series require investigation. Two observed daily closing-price disagreements and incomplete independent dividend histories remain. Zero critical month-end contradictions does not mean fully validated total returns.
- Headline counts remain unchanged from the previous summary despite the small estimate changes after cash-reinvestment methodology. Archived pre-validation results are not presented as current evidence.

## Slide decision

Use the two reserved slides. Keep the existing section title and 16:9 Arial/white template. Slide 1 covers the question, factors and implementation. Slide 2 uses two editable count charts, with a visible provisional notice and next steps. No third slide is necessary for the 3–5-minute update. An optional validation expansion is outlined in speaker_notes.md.
