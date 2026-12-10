"""
Build a hybrid Fama-French style factor-exposure workbook from the ground up.

Design:
  - Raw inputs are written as VALUES (blue) -> these are the cells the user swaps
    for real data (Ken French factors + their own stock panel).
  - Everything downstream is a live FORMULA (ranks, hand-built VOL/TURN factors,
    target excess return, LINEST exposure regression, interpretation table).

Panel: 20 stocks (STK01..STK20), 60 months (Jan-2021 .. Dec-2025).
Raw tabs use header row 1, data rows 2..61.
"""

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.comments import Comment

np.random.seed(11)  # reproducible; Aquarius approves

# ---------------------------------------------------------------- dimensions
N_STOCKS = 20
N_MONTHS = 60
dates = pd.date_range("2021-01-31", periods=N_MONTHS, freq="ME")
tickers = [f"STK{i:02d}" for i in range(1, N_STOCKS + 1)]

DATA_ROW0 = 2            # first data row on raw tabs
DATA_ROW1 = DATA_ROW0 + N_MONTHS - 1   # = 61
LAST_STOCK_COL = 1 + N_STOCKS          # col B..U  (2..21) -> 'U'
STOCK_COL0 = "B"
STOCK_COL1 = get_column_letter(LAST_STOCK_COL)   # 'U'

# ---------------------------------------------------------------- generate FF factors (decimals, monthly)
mkt_rf = np.random.normal(0.008, 0.045, N_MONTHS)
smb    = np.random.normal(0.001, 0.030, N_MONTHS)
hml    = np.random.normal(0.001, 0.030, N_MONTHS)
mom    = np.random.normal(0.003, 0.040, N_MONTHS)
rmw    = np.random.normal(0.002, 0.020, N_MONTHS)
rf     = np.clip(np.random.normal(0.0025, 0.0006, N_MONTHS), 0, None)

# ---------------------------------------------------------------- generate stock returns with REAL exposures
betas = np.random.normal(1.00, 0.30, N_STOCKS)     # market beta
s_ld  = np.random.normal(0.20, 0.40, N_STOCKS)     # SMB loading
h_ld  = np.random.normal(0.00, 0.40, N_STOCKS)     # HML loading

returns = np.zeros((N_MONTHS, N_STOCKS))
for j in range(N_STOCKS):
    idio = np.random.normal(0, 0.045, N_MONTHS)
    returns[:, j] = rf + betas[j]*mkt_rf + s_ld[j]*smb + h_ld[j]*hml + idio

# ---------------------------------------------------------------- dollar volume ($ per month) & turnover
base_vol = np.random.lognormal(mean=np.log(400e6), sigma=0.8, size=N_STOCKS)  # per-stock level
vol_noise = np.random.lognormal(mean=0, sigma=0.35, size=(N_MONTHS, N_STOCKS))
dollar_vol = base_vol[None, :] * vol_noise

base_turn = np.random.uniform(0.03, 0.28, N_STOCKS)
turn_noise = np.abs(np.random.normal(1.0, 0.30, (N_MONTHS, N_STOCKS)))
turnover = np.clip(base_turn[None, :] * turn_noise, 0.005, 1.5)

# ================================================================ workbook
wb = Workbook()

# styles
ARIAL       = "Arial"
BLUE        = Font(name=ARIAL, color="0000FF")            # hardcoded input
GREEN       = Font(name=ARIAL, color="008000")           # cross-sheet link
BLACK       = Font(name=ARIAL, color="000000")           # in-sheet formula
HDR_FONT    = Font(name=ARIAL, bold=True, color="FFFFFF")
TITLE_FONT  = Font(name=ARIAL, bold=True, size=14, color="1F3864")
SUB_FONT    = Font(name=ARIAL, bold=True, size=11, color="1F3864")
NOTE_FONT   = Font(name=ARIAL, italic=True, color="7F7F7F")
HDR_FILL    = PatternFill("solid", fgColor="1F3864")
YELLOW      = PatternFill("solid", fgColor="FFF2CC")
GREYFILL    = PatternFill("solid", fgColor="F2F2F2")
thin        = Side(style="thin", color="D9D9D9")
BORDER      = Border(left=thin, right=thin, top=thin, bottom=thin)
CTR         = Alignment(horizontal="center")

PCT  = "0.00%"
PCT1 = "0.0%"
USD  = "$#,##0"
NUM2 = "0.00"
DATEFMT = "mmm-yyyy"

def style_header(ws, row, ncols, start=1):
    for c in range(start, start + ncols):
        cell = ws.cell(row=row, column=c)
        cell.font = HDR_FONT
        cell.fill = HDR_FILL
        cell.alignment = CTR
        cell.border = BORDER

def raw_tab(name, matrix, numfmt, note):
    """Write a Date + STK01..STK20 raw-value tab (blue inputs)."""
    ws = wb.create_sheet(name)
    ws["A1"] = "Date"
    for j, t in enumerate(tickers):
        ws.cell(row=1, column=2 + j, value=t)
    style_header(ws, 1, 1 + N_STOCKS)
    for i in range(N_MONTHS):
        r = DATA_ROW0 + i
        dcell = ws.cell(row=r, column=1, value=dates[i].to_pydatetime())
        dcell.number_format = DATEFMT
        dcell.font = BLUE
        for j in range(N_STOCKS):
            cell = ws.cell(row=r, column=2 + j, value=float(matrix[i, j]))
            cell.number_format = numfmt
            cell.font = BLUE
    ws.column_dimensions["A"].width = 11
    for j in range(N_STOCKS):
        ws.column_dimensions[get_column_letter(2 + j)].width = 11
    # note in a far column
    nc = ws.cell(row=1, column=2 + N_STOCKS + 1, value=note)
    nc.font = NOTE_FONT
    ws.freeze_panes = "B2"
    return ws

# ---------------- FF_Factors (values) ----------------
ff = wb.active
ff.title = "FF_Factors"
ff_headers = ["Date", "Mkt_RF", "SMB", "HML", "MOM", "RMW", "RF"]
for c, h in enumerate(ff_headers, start=1):
    ff.cell(row=1, column=c, value=h)
style_header(ff, 1, len(ff_headers))
ff_cols = [mkt_rf, smb, hml, mom, rmw, rf]
for i in range(N_MONTHS):
    r = DATA_ROW0 + i
    d = ff.cell(row=r, column=1, value=dates[i].to_pydatetime())
    d.number_format = DATEFMT; d.font = BLUE
    for c, arr in enumerate(ff_cols, start=2):
        cell = ff.cell(row=r, column=c, value=float(arr[i]))
        cell.number_format = PCT; cell.font = BLUE
for c in range(1, len(ff_headers) + 1):
    ff.column_dimensions[get_column_letter(c)].width = 11
ff.freeze_panes = "B2"
ff.cell(row=1, column=9,
        value="INPUT (blue). Replace with Ken French Data Library values. "
              "French publishes in PERCENT -> divide by 100 so 1.2% is stored as 0.012.").font = NOTE_FONT

# ---------------- raw stock tabs ----------------
raw_tab("Returns", returns, PCT,
        "INPUT (blue). Monthly TOTAL returns per stock, as decimals (0.012 = 1.2%).")
raw_tab("DollarVolume", dollar_vol, USD,
        "INPUT (blue). Avg monthly dollar volume ($). Sort variable for the VOL factor.")
raw_tab("Turnover", turnover, PCT1,
        "INPUT (blue). Monthly share turnover = volume / shares outstanding. Sort variable for the TURN factor.")

# ---------------- rank tabs (formulas) ----------------
def rank_tab(name, src, note):
    ws = wb.create_sheet(name)
    ws["A1"] = "Date"
    for j, t in enumerate(tickers):
        ws.cell(row=1, column=2 + j, value=t)
    style_header(ws, 1, 1 + N_STOCKS)
    for i in range(N_MONTHS):
        r = DATA_ROW0 + i
        d = ws.cell(row=r, column=1, value=f"='{src}'!A{r}")
        d.number_format = DATEFMT; d.font = GREEN
        for j in range(N_STOCKS):
            col = get_column_letter(2 + j)
            # ascending rank: smallest=1, largest=20
            f = f"=RANK('{src}'!{col}{r},'{src}'!${STOCK_COL0}{r}:${STOCK_COL1}{r},1)"
            cell = ws.cell(row=r, column=2 + j, value=f)
            cell.number_format = "0"; cell.font = BLACK
    ws.column_dimensions["A"].width = 11
    for j in range(N_STOCKS):
        ws.column_dimensions[get_column_letter(2 + j)].width = 8
    ws.cell(row=1, column=2 + N_STOCKS + 1, value=note).font = NOTE_FONT
    ws.freeze_panes = "B2"
    return ws

rank_tab("VolRank", "DollarVolume",
         "Ascending rank each month: 1 = lowest $ volume, 20 = highest. Top 6 (>=15) = high, bottom 6 (<=6) = low.")
rank_tab("TurnRank", "Turnover",
         "Ascending rank each month: 1 = lowest turnover, 20 = highest. Top 6 (>=15) = high, bottom 6 (<=6) = low.")

# ---------------- Factors_Built (hand-built long-short, lagged 1 month) ----------------
fb = wb.create_sheet("Factors_Built")
for c, h in enumerate(["Date", "VOL", "TURN"], start=1):
    fb.cell(row=1, column=c, value=h)
style_header(fb, 1, 3)
HI, LO = 15, 6
for i in range(N_MONTHS):
    r = DATA_ROW0 + i
    d = fb.cell(row=r, column=1, value=f"=Returns!A{r}")
    d.number_format = DATEFMT; d.font = GREEN
    if i == 0:
        # first month: no prior-month rank -> no factor return
        for c in (2, 3):
            cell = fb.cell(row=r, column=c, value='=""')
            cell.font = BLACK; cell.number_format = PCT
        continue
    pr = r - 1  # prior month row for the sort (1-month lag, avoids look-ahead)
    ret_rng = f"Returns!${STOCK_COL0}{r}:${STOCK_COL1}{r}"
    vol_rank_rng = f"VolRank!${STOCK_COL0}{pr}:${STOCK_COL1}{pr}"
    turn_rank_rng = f"TurnRank!${STOCK_COL0}{pr}:${STOCK_COL1}{pr}"
    fvol = (f'=AVERAGEIFS({ret_rng},{vol_rank_rng},">={HI}")'
            f'-AVERAGEIFS({ret_rng},{vol_rank_rng},"<={LO}")')
    fturn = (f'=AVERAGEIFS({ret_rng},{turn_rank_rng},">={HI}")'
             f'-AVERAGEIFS({ret_rng},{turn_rank_rng},"<={LO}")')
    cv = fb.cell(row=r, column=2, value=fvol); cv.font = BLACK; cv.number_format = PCT
    ct = fb.cell(row=r, column=3, value=fturn); ct.font = BLACK; ct.number_format = PCT
for c, w in zip("ABC", (11, 11, 11)):
    fb.column_dimensions[c].width = w
fb.cell(row=1, column=5,
        value="VOL / TURN = mean return of top-6 minus mean return of bottom-6 stocks, "
              "sorted on the PRIOR month's characteristic (1-month lag). Row 2 blank by construction. "
              "Sign is a convention (high minus low) — flip if your hypothesis is the reverse.").font = NOTE_FONT
fb.freeze_panes = "B2"

# ---------------- Regression tab ----------------
rg = wb.create_sheet("Regression")
rg["A1"] = "Factor-Exposure Regression"; rg["A1"].font = TITLE_FONT
rg["A2"] = ("Target = equal-weight portfolio of STK01–STK05. y = portfolio return − RF. "
            "Regressed on 7 factors. Usable window drops month 1 (VOL/TURN need a prior-month sort).")
rg["A2"].font = NOTE_FONT

REG_HDR_ROW = 4
REG_ROW0 = 5
N_OBS = N_MONTHS - 1                       # 59 usable months
REG_ROW1 = REG_ROW0 + N_OBS - 1            # 63
reg_headers = ["Date", "Target_ExRet", "Mkt_RF", "SMB", "HML", "MOM", "RMW", "VOL", "TURN"]
for c, h in enumerate(reg_headers, start=1):
    rg.cell(row=REG_HDR_ROW, column=c, value=h)
style_header(rg, REG_HDR_ROW, len(reg_headers))

for i in range(N_OBS):
    rr = REG_ROW0 + i
    raw = DATA_ROW0 + 1 + i   # skip month 1 -> raw rows 3..61
    d = rg.cell(row=rr, column=1, value=f"=FF_Factors!A{raw}")
    d.number_format = DATEFMT; d.font = GREEN
    # y = equal-weight STK01..STK05 return minus RF
    y = rg.cell(row=rr, column=2,
                value=f"=AVERAGE(Returns!B{raw}:F{raw})-FF_Factors!G{raw}")
    y.number_format = PCT; y.font = GREEN
    links = {
        3: f"=FF_Factors!B{raw}",   # Mkt_RF
        4: f"=FF_Factors!C{raw}",   # SMB
        5: f"=FF_Factors!D{raw}",   # HML
        6: f"=FF_Factors!E{raw}",   # MOM
        7: f"=FF_Factors!F{raw}",   # RMW
        8: f"=Factors_Built!B{raw}",# VOL
        9: f"=Factors_Built!C{raw}",# TURN
    }
    for c, f in links.items():
        cell = rg.cell(row=rr, column=c, value=f)
        cell.number_format = PCT; cell.font = GREEN
for c in range(1, len(reg_headers) + 1):
    rg.column_dimensions[get_column_letter(c)].width = 12

# ---- LINEST block (array formula), placed to the right at K.. ----
X_RANGE = f"C{REG_ROW0}:I{REG_ROW1}"
Y_RANGE = f"B{REG_ROW0}:B{REG_ROW1}"
LIN_R0 = REG_ROW0             # 5
LIN_C0 = 11                   # column K
lin_cols = [get_column_letter(LIN_C0 + i) for i in range(8)]   # K..R
# reversed factor order that LINEST returns:
rev_labels = ["TURN", "VOL", "RMW", "MOM", "HML", "SMB", "Mkt_RF", "Intercept"]

rg.cell(row=LIN_R0 - 1, column=LIN_C0,
        value="RAW LINEST OUTPUT  (coefficients come back in REVERSE column order):").font = SUB_FONT
for i, lab in enumerate(rev_labels):
    c = rg.cell(row=LIN_R0, column=LIN_C0 + i)  # will be overwritten by array top-left K5
# label row above (row 3) mapping columns to reversed factors
LBL_ROW = REG_HDR_ROW - 1  # row 3
for i, lab in enumerate(rev_labels):
    cell = rg.cell(row=LBL_ROW, column=LIN_C0 + i, value=lab)
    cell.font = Font(name=ARIAL, bold=True, size=9, color="7F7F7F"); cell.alignment = CTR

# array formula for LINEST occupies ONLY the two full rows (coefficients + std errors).
# Sized to 2x8: the bottom 3 rows of a stats-LINEST populate only the first 2 columns
# and return #N/A in the rest by design, so we take R²/F/etc. via scalar INDEX() below
# instead — that keeps the delivered file free of stray #N/A errors.
lin_ref = f"{lin_cols[0]}{LIN_R0}:{lin_cols[-1]}{LIN_R0+1}"
rg[f"{lin_cols[0]}{LIN_R0}"] = ArrayFormula(lin_ref, f"=LINEST({Y_RANGE},{X_RANGE},TRUE,TRUE)")
# format the 2x8 block
for rr in range(LIN_R0, LIN_R0 + 2):
    for i in range(8):
        cell = rg.cell(row=rr, column=LIN_C0 + i)
        cell.number_format = NUM2
        cell.font = BLACK
# row meanings on far right
row_meaning = ["coefficient", "std error"]
for k, m in enumerate(row_meaning):
    rg.cell(row=LIN_R0 + k, column=LIN_C0 + 8, value=m).font = NOTE_FONT

# ---- clean interpretation table below ----
IT0 = LIN_R0 + 7  # row 12
rg.cell(row=IT0 - 1, column=LIN_C0, value="EXPOSURES (un-reversed, with t-stats):").font = SUB_FONT
it_hdr = ["Factor", "Beta", "Std Error", "t-stat", "Reads as"]
for c, h in enumerate(it_hdr):
    cell = rg.cell(row=IT0, column=LIN_C0 + c, value=h)
    cell.font = HDR_FONT; cell.fill = HDR_FILL; cell.alignment = CTR; cell.border = BORDER

# mapping factor -> (coef cell, se cell) using known reversed layout
# columns K..R = indices 0..7 -> K=TURN..R=Intercept
def lincell(idx, row_off):
    return f"{lin_cols[idx]}{LIN_R0 + row_off}"

it_rows = [
    ("Alpha (monthly)", 7),
    ("Mkt_RF", 6),
    ("SMB", 5),
    ("HML", 4),
    ("MOM", 3),
    ("RMW", 2),
    ("VOL", 1),
    ("TURN", 0),
]
for k, (label, idx) in enumerate(it_rows):
    r = IT0 + 1 + k
    rg.cell(row=r, column=LIN_C0 + 0, value=label).font = BLACK
    beta_c = lincell(idx, 0)
    se_c = lincell(idx, 1)
    b = rg.cell(row=r, column=LIN_C0 + 1, value=f"={beta_c}")
    b.number_format = (PCT if label.startswith("Alpha") else NUM2); b.font = BLACK
    s = rg.cell(row=r, column=LIN_C0 + 2, value=f"={se_c}")
    s.number_format = (PCT if label.startswith("Alpha") else NUM2); s.font = BLACK
    t = rg.cell(row=r, column=LIN_C0 + 3, value=f"=IFERROR({beta_c}/{se_c},\"\")")
    t.number_format = NUM2; t.font = BLACK
    rd = rg.cell(row=r, column=LIN_C0 + 4,
                 value=f'=IF({beta_c}="","",IF(ABS({beta_c}/{se_c})>=2,"significant (|t|>=2)","not significant"))')
    rd.font = NOTE_FONT

# ---- fit stats ----
FS0 = IT0 + len(it_rows) + 2
rg.cell(row=FS0, column=LIN_C0, value="n (obs)").font = BLACK
rg.cell(row=FS0, column=LIN_C0 + 1, value=f"=COUNT({Y_RANGE})").font = BLACK
rg.cell(row=FS0 + 1, column=LIN_C0, value="k (factors)").font = BLACK
rg.cell(row=FS0 + 1, column=LIN_C0 + 1, value=7).font = BLUE
# R² pulled as a scalar (row 3, col 1 of the full stats-LINEST) so no #N/A cells exist
rsq_c = f"{get_column_letter(LIN_C0+1)}{FS0+2}"   # the R² value cell itself
rg.cell(row=FS0 + 2, column=LIN_C0, value="R²").font = BLACK
cell = rg.cell(row=FS0 + 2, column=LIN_C0 + 1,
               value=f"=INDEX(LINEST({Y_RANGE},{X_RANGE},TRUE,TRUE),3,1)")
cell.number_format = PCT1; cell.font = BLACK
rg.cell(row=FS0 + 3, column=LIN_C0, value="Adjusted R²").font = BLACK
adj = rg.cell(row=FS0 + 3, column=LIN_C0 + 1,
              value=f"=1-(1-{rsq_c})*({get_column_letter(LIN_C0+1)}{FS0}-1)/"
                    f"({get_column_letter(LIN_C0+1)}{FS0}-{get_column_letter(LIN_C0+1)}{FS0+1}-1)")
adj.number_format = PCT1; adj.font = BLACK

for c in range(LIN_C0, LIN_C0 + 9):
    rg.column_dimensions[get_column_letter(c)].width = 13
rg.freeze_panes = "A5"

# ---------------- README ----------------
rd = wb.create_sheet("README", 0)
rd.column_dimensions["A"].width = 2
rd.column_dimensions["B"].width = 100
def line(r, text, font=None):
    c = rd.cell(row=r, column=2, value=text)
    c.font = font or Font(name=ARIAL)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    return r + 1

r = 2
r = line(r, "Fama-French–Style Factor Exposure Model (Hybrid Build)", TITLE_FONT); r += 1
r = line(r, "WHAT THIS IS", SUB_FONT)
r = line(r, "A 7-factor exposure model built from the ground up in Excel. Classic factors "
            "(Mkt-RF, SMB, HML, MOM, RMW) are downloaded; the two novel factors (VOL = dollar-volume, "
            "TURN = share-turnover) are constructed by hand from a stock panel. A target portfolio's "
            "excess return is regressed on all seven to estimate its exposures (betas).")
r += 1
r = line(r, "MODEL", SUB_FONT)
r = line(r, "R_i − Rf = α + β1·(Mkt−Rf) + β2·SMB + β3·HML + β4·MOM + β5·RMW + β6·VOL + β7·TURN + ε",
         Font(name="Consolas", bold=True))
r += 1
r = line(r, "⚠  THE DATA IN THIS FILE IS SYNTHETIC (randomly generated) so every formula computes "
            "end-to-end. It is NOT real market data. Replace the blue input cells to make it real.",
         Font(name=ARIAL, bold=True, color="C00000"))
r += 1
r = line(r, "TABS (left → right = data flow)", SUB_FONT)
for t, desc in [
    ("FF_Factors", "INPUT. Monthly Mkt_RF, SMB, HML, MOM, RMW, RF. Paste from Ken French Data Library "
                   "(mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). MOM is the "
                   "'Momentum Factor' file; RMW is from the 5-factor file. French is in %, so ÷100."),
    ("Returns", "INPUT. Monthly total return per stock (decimals)."),
    ("DollarVolume", "INPUT. Avg monthly $ volume per stock — the sort variable for the VOL factor."),
    ("Turnover", "INPUT. Monthly share turnover (volume ÷ shares outstanding) — sort variable for TURN."),
    ("VolRank / TurnRank", "FORMULAS. Each month ranks the 20 stocks 1..20 on the sort variable."),
    ("Factors_Built", "FORMULAS. VOL & TURN = top-6 minus bottom-6 average return, sorted on the PRIOR "
                      "month's characteristic (1-month lag → no look-ahead)."),
    ("Regression", "FORMULAS. Assembles y and the 7 X-columns, runs LINEST, and reports betas, t-stats, R²."),
]:
    c = rd.cell(row=r, column=2)
    c.value = f"• {t} — {desc}"
    c.font = Font(name=ARIAL); c.alignment = Alignment(wrap_text=True, vertical="top")
    r += 1
r += 1
r = line(r, "COLOR KEY", SUB_FONT)
r = line(r, "Blue text = hardcoded input you replace.   Green text = link pulling from another tab.   "
            "Black text = calculation.   Yellow = fill-in / assumption.")
r += 1
r = line(r, "HOW TO MAKE IT REAL", SUB_FONT)
for step in [
    "1. Paste Ken French factors over FF_Factors (÷100 to get decimals). Match the dates.",
    "2. Paste your own stocks over Returns / DollarVolume / Turnover (keep header row 1, 20 columns, "
    "or extend the grid and stretch the rank formulas + change the >=15 / <=6 thresholds to top/bottom 30%).",
    "3. Point the target on the Regression tab at whatever you want to explain "
    "(change the AVERAGE(Returns!B:F) portfolio, or link a single stock / fund return).",
    "4. Read the EXPOSURES table: |t-stat| ≥ 2 ≈ a real loading; a big α with |t|≥2 is unexplained return.",
]:
    r = line(r, step)
r += 1
r = line(r, "GOTCHA WORTH LEARNING", SUB_FONT)
r = line(r, "LINEST returns coefficients in REVERSE order of the X columns, with the intercept LAST. "
            "The grey labels above the raw LINEST block show that reversal; the EXPOSURES table below it "
            "maps each coefficient back to the right factor. That reversal trips up almost everyone the first time.")
rd.sheet_view.showGridLines = False

# ---------------- order & save ----------------
order = ["README", "FF_Factors", "Returns", "DollarVolume", "Turnover",
         "VolRank", "TurnRank", "Factors_Built", "Regression"]
wb._sheets.sort(key=lambda s: order.index(s.title))
wb.active = 0

OUT = "FamaFrench_FactorModel.xlsx"
wb.save(OUT)
print("saved", OUT)
print("obs:", N_OBS, "| X:", X_RANGE, "| Y:", Y_RANGE, "| LINEST at", lin_ref)
