# SSMIF Fall 2026 — Concentrated Sector Momentum

**Author:** Wesley Chen  
**Research version:** v0.3  
**Research question:** Does a concentrated long-only semiconductor momentum portfolio contain return information beyond sector exposure, conventional momentum and the Fama-French factors?

## Files

Run the notebook from the repository root. The datasets belong in `data/` and the handover in `docs/`.

| File | Purpose |
| --- | --- |
| `SSMIF_v0.3_rerun.ipynb` | Portable research notebook with saved results |
| `data/ohlcv_daily.csv` | Daily price data; the notebook uses adjusted closes for 19 semiconductor stocks, SPY and SMH |
| `data/F-F_Research_Data_5_Factors_2x3.csv` | Monthly Fama-French five factors and risk-free rate |
| `data/F-F_Momentum_Factor.csv` | Monthly conventional momentum factor |
| [Research handover](docs/SSMIF_Fall_2026_Research_Handover.docx) | Semester progress, findings, limitations and proposed continuation projects |
| `requirements.txt` | Pinned Python package versions |
| `README.md` | This guide |

The factor datasets are from Kenneth French's Data Library (https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). Preserve the supplied CSV snapshots for exact historical replication. The original price vendor and download procedure are not established by this guide.

## Repository access and data rights

Keep the repository private initially. The CSV snapshots are not cleared for redistribution; confirm provider terms and SSMIF permission before sharing. Private access does not override licensing. CSV files are ignored by Git by default; browser uploads bypass this safeguard. Authorized collaborators should obtain the exact snapshots separately and place them under `data/`. See [data instructions](data/README.md). No open-source license is granted by this package.

## Environment and installation

Reference environment: Python 3.13.5. Run the following commands from the repository root. A virtual environment is recommended.

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Then install dependencies and register the kernel:

```bash
python -m pip install -r requirements.txt
python -m ipykernel install --user --name ssmif-v03 --display-name "Python (SSMIF v0.3)"
python -m notebook
```

If your system uses `python3` instead of `python`, substitute that command when creating the environment.

## Reproduce the research

1. Open `SSMIF_v0.3_rerun.ipynb` in Jupyter Notebook.
2. Select the `Python (SSMIF v0.3)` kernel.
3. Restart the kernel and run all cells in order.
4. Review the regenerated tables, charts and final Findings section. Compare numeric results at their displayed precision with the original saved outputs.

Alternatively, execute a separate copy from the command line (without overwriting the reference notebook):

```bash
python -m nbconvert --to notebook --execute --ExecutePreprocessor.kernel_name=ssmif-v03 --ExecutePreprocessor.timeout=600 --output SSMIF_v0.3_reproduced.ipynb SSMIF_v0.3_rerun.ipynb
```

All three CSV paths are relative to the repository root, under `data/`. No API keys or live data downloads are needed. If a file is not found, check the working directory and exact filenames. Small numerical differences can occur across operating systems or numerical libraries.

## Research workflow

- Construct monthly momentum signals (12-1, 6-1 and 3-1), skipping the latest month, and hold the top five names over the following month.
- Compare equal, rank and inverse-volatility weights against SPY and SMH.
- Estimate Fama-French five-factor regressions with SMH excess returns (Model 1), then add the momentum factor (Model 2).
- Test compounded sector-excess momentum, residual momentum, NVDA exclusion and historical subperiods.
- Test long-only mean-variance and Black-Litterman allocations within the selected basket.
- Estimate turnover and net alpha under 5, 10 and 25 basis-point one-way trading costs.

## Reference results

Holding months: February 2011–September 2026; factor regressions end in August 2026. Residual momentum and Black-Litterman have shorter samples because of their lookback requirements.

| Model 2 monthly alpha, rank weight | 12-1 | 6-1 | 3-1 |
| --- | ---: | ---: | ---: |
| Gross | 0.81% | 0.90% | 0.91% |
| Net, 10 bp one-way costs | 0.76% | 0.83% | 0.80% |

The full-sample rank-weight results are positive and conventionally statistically significant, but recent-period alpha (2020–2026) is not statistically established. Residual momentum is weaker. See the notebook for matched-sample optimizer comparisons and detailed robustness results.

## Continuation and limitations

See the handover document for proposed Spring 2027 research. Priorities include alpha decay, cross-sector generalization, signal enhancement, constrained portfolio optimization and walk-forward validation. Treat these as proposals, not completed work. Computational reproducibility does not establish out-of-sample validity. The fixed stock universe, multiple model comparisons and concentration risk warrant further investigation.

Keep the v0.3 notebook and source CSVs unchanged as a reference. Save future experiments under new versioned filenames and document changes to data, assumptions, parameters and results.

## GitHub workflow

Preserve the baseline on `main`, tag it `v0.3`, and use separate branches and pull requests for future experiments. Suggested branches: `research/alpha-decay`, `research/multi-sector`, `research/optimization`, `research/walk-forward`. Document changes to data, assumptions and results.
