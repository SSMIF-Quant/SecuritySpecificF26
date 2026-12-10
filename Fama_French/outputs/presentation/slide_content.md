# Exact slide content

## Slide 1 / team slide 34

Security Specific - Fama French
Model specifications and test design
● included   |   LOO = target stock excluded before portfolio ranking
How each model was tested
1  Align the data
71 months × 15 stocks
↓
2  Fit OLS with an intercept
Stock total return minus RF
↓
3  Compare explanatory fit
R² and adjusted R² versus FF5
↓
4  Test added-factor significance
Nested F; HAC Wald; BH/BY
FF5 = market, size, value, profitability and investment. Same dates for every model: Feb 2020–Dec 2025.

| Model   | FF5   | MOM   | BAB   | QMJ   | LIQ   | VOL      |
|:--------|:------|:------|:------|:------|:------|:---------|
| M1      | ●     | —     | —     | —     | —     | —        |
| M2      | ●     | ●     | —     | —     | —     | —        |
| M3      | ●     | —     | ●     | —     | —     | —        |
| M4      | ●     | —     | —     | ●     | —     | —        |
| M5      | ●     | —     | —     | —     | ●     | —        |
| M6      | ●     | —     | —     | —     | —     | Original |
| M7      | ●     | ●     | ●     | ●     | —     | —        |
| M8      | ●     | ●     | ●     | ●     | ●     | —        |
| M9      | ●     | ●     | ●     | ●     | ●     | Original |
| M10     | ●     | ●     | ●     | ●     | ●     | LOO      |


## Slide 2 / team slide 35

Security Specific - Fama French
R² across stocks and models
Darker cells = more return variation explained in sample. Values are R², from 0 to 1.
Source: current total-return/common-sample regressions, N = 71 per cell. Mean = equally weighted average across 15 stock regressions.

| Stock   |   M1 |   M2 |   M3 |   M4 |   M5 |   M6 |   M7 |   M8 |   M9 |   M10 |
|:--------|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|------:|
| AAPL    | 0.59 | 0.59 | 0.61 | 0.59 | 0.59 | 0.64 | 0.62 | 0.62 | 0.68 |  0.63 |
| MSFT    | 0.72 | 0.72 | 0.72 | 0.72 | 0.74 | 0.74 | 0.72 | 0.74 | 0.77 |  0.75 |
| NVDA    | 0.54 | 0.54 | 0.56 | 0.6  | 0.55 | 0.66 | 0.61 | 0.61 | 0.71 |  0.61 |
| AMZN    | 0.66 | 0.68 | 0.68 | 0.67 | 0.67 | 0.74 | 0.69 | 0.69 | 0.76 |  0.7  |
| JPM     | 0.78 | 0.79 | 0.79 | 0.79 | 0.79 | 0.78 | 0.81 | 0.81 | 0.81 |  0.81 |
| XOM     | 0.54 | 0.56 | 0.54 | 0.54 | 0.54 | 0.55 | 0.56 | 0.56 | 0.57 |  0.57 |
| JNJ     | 0.35 | 0.36 | 0.37 | 0.37 | 0.36 | 0.43 | 0.39 | 0.41 | 0.46 |  0.46 |
| PG      | 0.52 | 0.53 | 0.53 | 0.55 | 0.52 | 0.58 | 0.55 | 0.55 | 0.59 |  0.59 |
| KO      | 0.46 | 0.47 | 0.48 | 0.49 | 0.47 | 0.57 | 0.52 | 0.53 | 0.62 |  0.62 |
| CAT     | 0.47 | 0.48 | 0.49 | 0.47 | 0.61 | 0.57 | 0.52 | 0.65 | 0.71 |  0.67 |
| DUK     | 0.29 | 0.29 | 0.34 | 0.3  | 0.3  | 0.57 | 0.35 | 0.36 | 0.63 |  0.52 |
| NEE     | 0.19 | 0.25 | 0.27 | 0.19 | 0.2  | 0.35 | 0.29 | 0.31 | 0.43 |  0.34 |
| EMR     | 0.64 | 0.65 | 0.65 | 0.65 | 0.64 | 0.7  | 0.67 | 0.67 | 0.72 |  0.68 |
| ITW     | 0.76 | 0.76 | 0.76 | 0.77 | 0.76 | 0.79 | 0.78 | 0.78 | 0.8  |  0.79 |
| CVX     | 0.59 | 0.61 | 0.61 | 0.59 | 0.59 | 0.59 | 0.62 | 0.62 | 0.62 |  0.62 |
| Mean    | 0.54 | 0.55 | 0.56 | 0.55 | 0.56 | 0.62 | 0.58 | 0.59 | 0.66 |  0.62 |

