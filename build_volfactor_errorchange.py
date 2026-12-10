"""
Volume factor + error-change demonstration.
- Real Fama-French 5 factors (from the user's Ken French file).
- Synthetic 20-stock universe: returns driven by FF loadings + a latent LIQUIDITY
  factor that low-volume stocks load on (an illiquidity premium), plus noise.
- Build VOL factor = low-volume minus high-volume tercile return (lagged sort).
- Target = a low-volume stock. Regress base (5 FF factors) vs augmented (+VOL),
  and measure the change in the error term (residual std error), R2 and alpha.
"""
import re, os, zipfile
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

np.random.seed(7)

# ---- real FF factors ----
ff_csv="/home/claude/ff/F-F_Research_Data_5_Factors_2x3.csv"
if not os.path.exists(ff_csv):
    zipfile.ZipFile("/root/.claude/uploads/e838aa57-1b5d-57cc-9d2d-5bc5b5ca1b6d/89fad069-F-F_Research_Data_5_Factors_2x3_CSV.zip").extractall("/home/claude/ff")
rows=[]
for line in open(ff_csv):
    m=re.match(r'^\s*(\d{6}),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*)',line)
    if m: rows.append((m.group(1),[float(m.group(i))/100 for i in range(2,8)]))
rows=rows[-60:]                      # last 60 months
months=[r[0] for r in rows]
F=np.array([r[1][:5] for r in rows]) # MktRF,SMB,HML,RMW,CMA
RF=np.array([r[1][5] for r in rows])
T=len(rows); N=20

# ---- latent liquidity factor + stock params ----
L = np.random.normal(0.004, 0.022, T)          # liquidity premium factor (monthly)
# per-stock dollar-volume LEVEL (low index = low volume). Rank fixed for clarity.
vol_level = np.sort(np.random.lognormal(np.log(3e8), 0.9, N))   # ascending
liq_load = np.linspace(0.9, -0.4, N)           # low-volume stocks load + on L
bmkt = np.random.normal(1.0,0.15,N); bsmb=np.random.normal(0.2,0.3,N)
bhml = np.random.normal(0.0,0.3,N); brmw=np.random.normal(0.1,0.2,N); bcma=np.random.normal(0.0,0.2,N)

R=np.zeros((T,N)); DV=np.zeros((T,N))
for j in range(N):
    idio=np.random.normal(0,0.04,T)
    R[:,j]=RF + bmkt[j]*F[:,0]+bsmb[j]*F[:,1]+bhml[j]*F[:,2]+brmw[j]*F[:,3]+bcma[j]*F[:,4] + liq_load[j]*L + idio
    DV[:,j]=vol_level[j]*np.random.lognormal(0,0.3,T)

# ---- VOL factor: low-vol tercile minus high-vol tercile, sorted on PRIOR month volume ----
LO=7; HI=14  # ranks 1..20 ascending; low-vol = ranks<=7, high-vol = ranks>=14
VOL=np.full(T,np.nan)
for t in range(1,T):
    ranks=DV[t-1].argsort().argsort()+1        # 1=lowest volume
    lo=R[t][ranks<=LO].mean(); hi=R[t][ranks>=HI].mean()
    VOL[t]=lo-hi                                # liquidity premium: low minus high

# ---- target = lowest-volume stock (STK01), regress base vs augmented ----
tgt=0
ex=R[1:,tgt]-RF[1:]
Xb=np.column_stack([np.ones(T-1),F[1:]])
Xa=np.column_stack([np.ones(T-1),F[1:],VOL[1:]])
def fit(X,y):
    b,_,_,_=np.linalg.lstsq(X,y,rcond=None); r=y-X@b
    k=X.shape[1]; sey=np.sqrt(r@r/(T-1-k)); r2=1-(r@r)/(((y-y.mean())**2).sum())
    se=np.sqrt(np.diag((r@r/(T-1-k))*np.linalg.inv(X.T@X)))
    return b,sey,r2,se
bb,seyb,r2b,seb=fit(Xb,ex); ba,seya,r2a,sea=fit(Xa,ex)
print(f"BASE (5F):  alpha {bb[0]*100:+.3f}% (t{bb[0]/seb[0]:+.2f})  R2 {r2b*100:.1f}%  resid-SE {seyb*100:.3f}%")
print(f"AUG (+VOL): alpha {ba[0]*100:+.3f}% (t{ba[0]/sea[0]:+.2f})  R2 {r2a*100:.1f}%  resid-SE {seya*100:.3f}%  VOL beta {ba[-1]:+.2f}(t{ba[-1]/sea[-1]:+.2f})")
print(f"CHANGE: resid-SE {(seya-seyb)*100:+.3f}%  R2 {(r2a-r2b)*100:+.1f}pp  |alpha| {(abs(ba[0])-abs(bb[0]))*100:+.3f}%")

# ================= workbook =================
A="Arial"
HDR=Font(name=A,bold=True,color="FFFFFF"); BLUE=Font(name=A,color="0000FF"); BLACK=Font(name=A,color="000000")
GREEN=Font(name=A,color="008000"); NOTE=Font(name=A,italic=True,color="7F7F7F")
TITLE=Font(name=A,bold=True,size=14,color="1F3864"); SUB=Font(name=A,bold=True,size=11,color="1F3864"); BOLD=Font(name=A,bold=True)
FILL=PatternFill("solid",fgColor="1F3864"); GOOD=PatternFill("solid",fgColor="E2EFDA")
thin=Side(style="thin",color="D9D9D9"); BORD=Border(left=thin,right=thin,top=thin,bottom=thin); CTR=Alignment(horizontal="center")
PCT="0.00%"; PCT3="0.000%"; PCT1="0.0%"; NUM2="0.00"; USD="$#,##0"
def H(ws,row,labels,start=1):
    for i,h in enumerate(labels):
        c=ws.cell(row,start+i,value=h); c.font=HDR; c.fill=FILL; c.alignment=CTR; c.border=BORD
tickers=[f"STK{i+1:02d}" for i in range(N)]
DR0=2; DR1=DR0+T-1  # data rows for T months on raw tabs

wb=Workbook()

# Universe_Returns
ur=wb.active; ur.title="Universe_Returns"
H(ur,1,["Month"]+tickers)
for i in range(T):
    r=DR0+i; ur.cell(r,1,value=months[i]).font=BLUE
    for j in range(N):
        c=ur.cell(r,2+j,value=round(float(R[i,j]),6)); c.number_format=PCT; c.font=BLUE
ur.freeze_panes="B2"; ur.column_dimensions["A"].width=9
ur.cell(1,N+3,value="SYNTHETIC stock returns (blue). Swap for real monthly returns of your universe.").font=NOTE

# Universe_Volume
uv=wb.create_sheet("Universe_Volume")
H(uv,1,["Month"]+tickers)
for i in range(T):
    r=DR0+i; uv.cell(r,1,value=months[i]).font=BLUE
    for j in range(N):
        c=uv.cell(r,2+j,value=round(float(DV[i,j]),0)); c.number_format=USD; c.font=BLUE
uv.freeze_panes="B2"; uv.column_dimensions["A"].width=9
uv.cell(1,N+3,value="SYNTHETIC dollar volume (blue). Swap for real: STOCKHISTORY(...,0,1,5) gives a Volume column; x price = dollar volume.").font=NOTE

# Factors (real FF)
fc=wb.create_sheet("Factors")
H(fc,1,["Month","Mkt_RF","SMB","HML","RMW","CMA","RF"])
for i in range(T):
    r=DR0+i; fc.cell(r,1,value=months[i]).font=BLUE
    for j,v in enumerate(list(F[i])+[RF[i]]):
        c=fc.cell(r,2+j,value=round(float(v),6)); c.number_format=PCT; c.font=BLUE
fc.freeze_panes="B2"; fc.column_dimensions["A"].width=9
fc.cell(1,9,value="REAL Fama-French 5 factors (your Ken French file), last 60 months.").font=NOTE

# VolRank (formulas: ascending rank on volume, 1=lowest)
vr=wb.create_sheet("VolRank")
H(vr,1,["Month"]+tickers)
for i in range(T):
    r=DR0+i; vr.cell(r,1,value=f"=Universe_Volume!A{r}").font=GREEN
    for j in range(N):
        col=get_column_letter(2+j)
        c=vr.cell(r,2+j,value=f"=RANK(Universe_Volume!{col}{r},Universe_Volume!$B{r}:$U{r},1)")
        c.number_format="0"; c.font=BLACK
vr.freeze_panes="B2"; vr.column_dimensions["A"].width=9
vr.cell(1,N+3,value="Rank each month 1..20 by dollar volume (1=lowest).").font=NOTE

# VOL_Factor (formula: low-tercile minus high-tercile, sorted on PRIOR month)
vf=wb.create_sheet("VOL_Factor")
H(vf,1,["Month","VOL"])
for i in range(T):
    r=DR0+i
    vf.cell(r,1,value=f"=Universe_Returns!A{r}").font=GREEN
    if i==0:
        vf.cell(r,2,value='=""').font=BLACK
    else:
        ret=f"Universe_Returns!$B{r}:$U{r}"; rk=f"VolRank!$B{r-1}:$U{r-1}"
        f=f'=AVERAGEIFS({ret},{rk},"<={LO}")-AVERAGEIFS({ret},{rk},">={HI}")'
        c=vf.cell(r,2,value=f); c.number_format=PCT; c.font=BLACK
vf.freeze_panes="B2"; vf.column_dimensions["A"].width=9
vf.cell(1,4,value="VOL = avg return of 7 lowest-volume stocks minus 7 highest, sorted on PRIOR month (1-mo lag). Low-minus-high = liquidity premium.").font=NOTE

# Regression: base vs augmented, error change
rg=wb.create_sheet("Regression")
rg["A1"]="Adding the Volume Factor — Error Change"; rg["A1"].font=TITLE
rg["A2"]=f"Target = {tickers[tgt]} (a low-volume stock). Base = 5 Fama-French factors. Augmented = + VOL. Window drops month 1 (VOL needs a prior-month sort)."
rg["A2"].font=NOTE
# assemble y and X columns (rows 5..)
H=lambda ws,row,labels,start=1: [ (ws.cell(row,start+i,value=h), setattr(ws.cell(row,start+i),'font',HDR), setattr(ws.cell(row,start+i),'fill',FILL), setattr(ws.cell(row,start+i),'alignment',CTR)) for i,h in enumerate(labels)]
hdr_row=4; d0=5; NOBS=T-1; d1=d0+NOBS-1
labels=["Month","y: ExRet","Mkt_RF","SMB","HML","RMW","CMA","VOL"]
for i,h in enumerate(labels):
    c=rg.cell(hdr_row,1+i,value=h); c.font=HDR; c.fill=FILL; c.alignment=CTR
for i in range(NOBS):
    r=d0+i; src=DR0+1+i  # months 2..T
    rg.cell(r,1,value=f"=Factors!A{src}").font=GREEN
    tcol=get_column_letter(2+tgt)
    y=rg.cell(r,2,value=f"=Universe_Returns!{tcol}{src}-Factors!G{src}"); y.number_format=PCT; y.font=GREEN
    for j,fcol in enumerate(["B","C","D","E","F"]):
        rg.cell(r,3+j,value=f"=Factors!{fcol}{src}").number_format=PCT
    rg.cell(r,8,value=f"=VOL_Factor!B{src}").number_format=PCT
for i in range(8): rg.column_dimensions[get_column_letter(1+i)].width=11

# --- Spill LINEST into blocks (reliable), then reference cells (no INDEX-over-LINEST) ---
Y=f"B{d0}:B{d1}"; Xb=f"C{d0}:G{d1}"; Xa=f"C{d0}:H{d1}"
# scratch blocks live off to the right (cols J+). Coef+SE = 2-row spill (no #N/A);
# R2/SEy = 5x2 spill (cols 1-2 always populated, so also no #N/A).
def spill(anchor_row, anchor_col, nrows, ncols, formula):
    ref=f"{get_column_letter(anchor_col)}{anchor_row}:{get_column_letter(anchor_col+ncols-1)}{anchor_row+nrows-1}"
    rg[f"{get_column_letter(anchor_col)}{anchor_row}"]=ArrayFormula(ref,formula)
    for rr in range(anchor_row,anchor_row+nrows):
        for cc in range(anchor_col,anchor_col+ncols):
            rg.cell(rr,cc).font=BLACK
JC=10  # column J
rg.cell(4,JC,value="LINEST scratch (coef/SE 2-row spills; R²+SEy 5x2 spills)").font=NOTE
# base: 5 X -> 6 cols ; aug: 6 X -> 7 cols
spill(5,JC,2,6,f"=LINEST({Y},{Xb},TRUE,TRUE)")     # base coef+SE  J5:O6 (intercept col O)
spill(8,JC,2,7,f"=LINEST({Y},{Xa},TRUE,TRUE)")     # aug  coef+SE  J8:P9 (intercept col P; VOL coef col J)
spill(12,JC,5,2,f"=LINEST({Y},{Xb},TRUE,TRUE)")    # base R²/SEy   J12:K16 (R²=J14, SEy=K14)
spill(12,JC+3,5,2,f"=LINEST({Y},{Xa},TRUE,TRUE)")  # aug  R²/SEy   M12:N16 (R²=M14, SEy=N14)
# cell anchors
b_alpha,b_alphaSE="O5","O6"; a_alpha,a_alphaSE="P8","P9"
b_R2,b_SEy="J14","K14"; a_R2,a_SEy="M14","N14"
a_VOL,a_VOLse="J8","J9"   # VOL is last X col -> reversed -> first coef col of aug block

tab0=d1+3   # place the table BELOW the regression data block (data occupies rows 5..d1)
rg.cell(tab0-1,1,value="ERROR CHANGE (does VOL shrink the residual?)").font=SUB
for i,h in enumerate(["Metric","Base (5 factors)","Augmented (+VOL)","Change"]):
    c=rg.cell(tab0,1+i,value=h); c.font=HDR; c.fill=FILL; c.alignment=CTR
def erow(label, bcell, acell, fmt, r, change=True):
    rg.cell(r,1,value=label).font=BOLD
    rg.cell(r,2,value=f"={bcell}").number_format=fmt
    rg.cell(r,3,value=f"={acell}").number_format=fmt
    if change: rg.cell(r,4,value=f"=C{r}-B{r}").number_format=fmt
erow("Error term (resid. std err)", b_SEy, a_SEy, PCT3, tab0+1); rg.cell(tab0+1,4).fill=GOOD
erow("R²", b_R2, a_R2, PCT1, tab0+2); rg.cell(tab0+2,4).fill=GOOD
erow("Alpha (monthly)", b_alpha, a_alpha, PCT3, tab0+3)
rg.cell(tab0+4,1,value="Alpha t-stat").font=BOLD
rg.cell(tab0+4,2,value=f"={b_alpha}/{b_alphaSE}").number_format=NUM2
rg.cell(tab0+4,3,value=f"={a_alpha}/{a_alphaSE}").number_format=NUM2
rg.cell(tab0+5,1,value="VOL beta (augmented)").font=BOLD
rg.cell(tab0+5,3,value=f"={a_VOL}").number_format=NUM2
rg.cell(tab0+6,1,value="VOL beta t-stat").font=BOLD
rg.cell(tab0+6,3,value=f"={a_VOL}/{a_VOLse}").number_format=NUM2
for col,w in zip("ABCD",[26,17,17,12]): rg.column_dimensions[col].width=w
rg.cell(tab0+8,1,value="Read: a negative 'Error term' change plus a significant VOL beta (|t|>=2) means the volume factor explained variation the 5 factors missed.").font=NOTE

# READ ME
rm=wb.create_sheet("READ ME",0)
rm.column_dimensions["A"].width=2; rm.column_dimensions["B"].width=100
def line(r,t,f=None):
    c=rm.cell(r,2,value=t); c.font=f or Font(name=A); c.alignment=Alignment(wrap_text=True,vertical="top"); return r+1
r=2; r=line(r,"Volume Factor — Construction & Error Change",TITLE); r+=1
r=line(r,"WHAT THIS DOES",SUB)
r=line(r,"Builds a VOLUME factor from a stock universe (long low-volume, short high-volume = the liquidity premium), adds it on top of the 5 Fama-French factors, and measures whether it shrinks the regression's error term for a target stock.")
r+=1
r=line(r,"TABS",SUB)
for t,d in [("Universe_Returns","20 stocks' monthly returns (SYNTHETIC)."),
    ("Universe_Volume","20 stocks' monthly dollar volume (SYNTHETIC) — the sort variable."),
    ("Factors","REAL Fama-French 5 factors + RF (your Ken French file)."),
    ("VolRank","Ranks the 20 stocks 1..20 by volume each month (formulas)."),
    ("VOL_Factor","VOL = avg return of the 7 lowest-volume stocks minus the 7 highest, sorted on the PRIOR month (1-mo lag). This long-short return IS the factor."),
    ("Regression","Target's excess return regressed on 5 factors (Base) vs 5 + VOL (Augmented); the ERROR CHANGE table compares them.")]:
    c=rm.cell(r,2,value=f"- {t}: {d}"); c.font=Font(name=A); c.alignment=Alignment(wrap_text=True,vertical="top"); r+=1
r+=1
r=line(r,"THE ERROR-CHANGE IDEA",SUB)
r=line(r,"Run the base 5-factor regression and note the error term (residual standard error) and alpha. Add the VOL factor and re-run. If VOL captures real variation, the error term falls, R2 rises, and alpha shrinks toward zero. That delta is the answer to 'how does the researched factor affect the error term.'")
r+=1
r=line(r,"IMPORTANT — SYNTHETIC DATA",SUB)
r=line(r,"Stock returns and volume here are simulated (with a real liquidity premium built in) so the method runs end-to-end and the error visibly drops. On REAL data the effect may be smaller or absent — that's the empirical question. To make it real: replace Universe_Returns and Universe_Volume with your own universe (dollar volume = STOCKHISTORY(...,0,1,5)'s Volume column x price). The factors are already real.",Font(name=A,color="C00000"))
r+=1
r=line(r,"COLOR KEY",SUB); r=line(r,"Blue = data. Black = formula. Green = link. Green fill = the key error-change cells.")
rm.sheet_view.showGridLines=False

order={"READ ME":0,"Universe_Returns":1,"Universe_Volume":2,"Factors":3,"VolRank":4,"VOL_Factor":5,"Regression":6}
wb._sheets.sort(key=lambda s:order[s.title]); wb.active=0
wb.save("/home/claude/Volume_Factor_ErrorChange.xlsx")
print("saved")
