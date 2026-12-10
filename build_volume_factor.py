import re
from datetime import datetime
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

# ---- parse real data ----
stocks={}; cur=None
for ln in open("/home/claude/stocks_paste.txt"):
    s=ln.strip()
    if not s: continue
    if "\t" not in s: cur=s; stocks[cur]={'d':[],'c':[],'v':[]}; continue
    d,c,v=s.split("\t"); stocks[cur]['d'].append(d); stocks[cur]['c'].append(float(c)); stocks[cur]['v'].append(float(v))
tk=list(stocks); N=len(tk); M=len(stocks[tk[0]]['d'])
mon=[datetime.strptime(d,"%m/%d/%Y").strftime("%Y%m") for d in stocks[tk[0]]['d']]
tgt=tk.index("CVX")
# FF5
ff={}
for line in open("/home/claude/ff/F-F_Research_Data_5_Factors_2x3.csv"):
    m=re.match(r'^\s*(\d{6}),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*)',line)
    if m: ff[m.group(1)]=[float(m.group(i))/100 for i in range(2,8)]

A="Arial"; HDR=Font(name=A,bold=True,color="FFFFFF"); BLUE=Font(name=A,color="0000FF"); BLACK=Font(name=A,color="000000")
GREEN=Font(name=A,color="008000"); NOTE=Font(name=A,italic=True,color="7F7F7F"); BOLD=Font(name=A,bold=True)
TITLE=Font(name=A,bold=True,size=14,color="1F3864"); SUB=Font(name=A,bold=True,size=11,color="1F3864")
FILL=PatternFill("solid",fgColor="1F3864"); GOOD=PatternFill("solid",fgColor="E2EFDA"); CTR=Alignment(horizontal="center")
PCT="0.00%"; PCT3="0.000%"; PCT1="0.0%"; NUM2="0.00"; USD="$#,##0"; BIG="#,##0"
def H(ws,row,labels,start=1):
    for i,h in enumerate(labels):
        c=ws.cell(row,start+i,value=h); c.font=HDR; c.fill=FILL; c.alignment=CTR
C1=get_column_letter(1+N)  # last stock col
R0=2; R1=R0+M-1            # master rows 2..(M+1)

wb=Workbook()
# Prices
pw=wb.active; pw.title="Prices"; H(pw,1,["Month"]+tk)
for i in range(M):
    pw.cell(R0+i,1,value=mon[i]).font=BLUE
    for j,t in enumerate(tk):
        c=pw.cell(R0+i,2+j,value=stocks[t]['c'][i]); c.number_format="$#,##0.00"; c.font=BLUE
pw.freeze_panes="B2"; pw.column_dimensions["A"].width=8
# Volume
vw=wb.create_sheet("Volume"); H(vw,1,["Month"]+tk)
for i in range(M):
    vw.cell(R0+i,1,value=mon[i]).font=BLUE
    for j,t in enumerate(tk):
        c=vw.cell(R0+i,2+j,value=stocks[t]['v'][i]); c.number_format=BIG; c.font=BLUE
vw.freeze_panes="B2"; vw.column_dimensions["A"].width=8
# DollarVol (formula)
dv=wb.create_sheet("DollarVol"); H(dv,1,["Month"]+tk)
for i in range(M):
    r=R0+i; dv.cell(r,1,value=f"=Prices!A{r}").font=GREEN
    for j in range(N):
        col=get_column_letter(2+j)
        c=dv.cell(r,2+j,value=f"=Prices!{col}{r}*Volume!{col}{r}"); c.number_format=USD; c.font=BLACK
dv.freeze_panes="B2"; dv.column_dimensions["A"].width=8
dv.cell(1,N+3,value="Dollar volume = Close x Volume (the sort variable for the VOL factor).").font=NOTE
# Returns (formula) rows 3..R1
rw=wb.create_sheet("Returns"); H(rw,1,["Month"]+tk)
for i in range(1,M):
    r=R0+i; rw.cell(r,1,value=f"=Prices!A{r}").font=GREEN
    for j in range(N):
        col=get_column_letter(2+j)
        c=rw.cell(r,2+j,value=f"=Prices!{col}{r}/Prices!{col}{r-1}-1"); c.number_format=PCT; c.font=BLACK
rw.freeze_panes="B2"; rw.column_dimensions["A"].width=8
# VolRank (formula: rank by that month's dollar volume, 1=lowest)
vr=wb.create_sheet("VolRank"); H(vr,1,["Month"]+tk)
for i in range(M):
    r=R0+i; vr.cell(r,1,value=f"=DollarVol!A{r}").font=GREEN
    for j in range(N):
        col=get_column_letter(2+j)
        c=vr.cell(r,2+j,value=f"=RANK(DollarVol!{col}{r},DollarVol!$B{r}:${C1}{r},1)"); c.number_format="0"; c.font=BLACK
vr.freeze_panes="B2"; vr.column_dimensions["A"].width=8
vr.cell(1,N+3,value="Rank 1..15 by dollar volume each month (1=lowest, 15=highest).").font=NOTE
# VOL_Factor (formula): top5 minus bottom5, sorted on PRIOR month rank
vf=wb.create_sheet("VOL_Factor"); H(vf,1,["Month","VOL"])
HI=N-4; LO=5   # 15 stocks: high = rank>=11 (top5), low = rank<=5 (bottom5)
for i in range(1,M):
    r=R0+i; ret=f"Returns!$B{r}:${C1}{r}"; rk=f"VolRank!$B{r-1}:${C1}{r-1}"
    vf.cell(r,1,value=f"=Returns!A{r}").font=GREEN
    c=vf.cell(r,2,value=f'=AVERAGEIFS({ret},{rk},">={HI}")-AVERAGEIFS({ret},{rk},"<={LO}")'); c.number_format=PCT; c.font=BLACK
vf.freeze_panes="B2"; vf.column_dimensions["A"].width=8
vf.cell(1,4,value="VOL = avg return of the 5 highest-dollar-volume stocks minus the 5 lowest, sorted on the PRIOR month (1-mo lag).").font=NOTE
# Factors (real FF5) on master rows where available
fc=wb.create_sheet("Factors"); H(fc,1,["Month","Mkt_RF","SMB","HML","RMW","CMA","RF"])
for i in range(M):
    r=R0+i; fc.cell(r,1,value=mon[i]).font=BLUE
    if mon[i] in ff:
        for j,v in enumerate(ff[mon[i]]):
            c=fc.cell(r,2+j,value=round(v,6)); c.number_format=PCT; c.font=BLUE
fc.freeze_panes="B2"; fc.column_dimensions["A"].width=8
fc.cell(1,9,value="REAL Fama-French 5 factors. Blank after Jul-2026 (file ends there).").font=NOTE

# ---- Regression (CVX): FF5 vs FF6(+VOL) ----
rg=wb.create_sheet("Regression")
rg["A1"]="CVX — does the Volume factor add anything beyond FF5?"; rg["A1"].font=TITLE
# usable rows: i where i>=1 (has return) and FF present
use=[i for i in range(1,M) if mon[i] in ff]
rg["A2"]=f"Real data. Target = CVX. FF5 vs FF6 (+VOL). {len(use)} months ({mon[use[0]]}..{mon[use[-1]]})."; rg["A2"].font=NOTE
H(rg,4,["Month","y: CVX_ExRet","Mkt_RF","SMB","HML","RMW","CMA","VOL"])
d0=5; NOBS=len(use); d1=d0+NOBS-1
tcol=get_column_letter(2+tgt)
for k,i in enumerate(use):
    r=d0+k; mr=R0+i
    rg.cell(r,1,value=f"=Factors!A{mr}").font=GREEN
    rg.cell(r,2,value=f"=Returns!{tcol}{mr}-Factors!G{mr}").number_format=PCT
    for j,fcol in enumerate(["B","C","D","E","F"]):
        rg.cell(r,3+j,value=f"=Factors!{fcol}{mr}").number_format=PCT
    rg.cell(r,8,value=f"=VOL_Factor!B{mr}").number_format=PCT
for i in range(8): rg.column_dimensions[get_column_letter(1+i)].width=11
Y=f"B{d0}:B{d1}"; X5=f"C{d0}:G{d1}"; X6=f"C{d0}:H{d1}"
def spill(ar,ac,nr,nc,formula):
    ref=f"{get_column_letter(ac)}{ar}:{get_column_letter(ac+nc-1)}{ar+nr-1}"
    rg[f"{get_column_letter(ac)}{ar}"]=ArrayFormula(ref,formula)
    for rr in range(ar,ar+nr):
        for cc in range(ac,ac+nc): rg.cell(rr,cc).font=BLACK
KC=11
rg.cell(4,KC,value="LINEST scratch").font=NOTE
spill(5,KC,2,6,f"=LINEST({Y},{X5},TRUE,TRUE)")   # FF5 coef/SE K5:P6 (intercept P5)
spill(8,KC,2,7,f"=LINEST({Y},{X6},TRUE,TRUE)")   # FF6 coef/SE K8:Q9 (intercept Q8; VOL=K8)
spill(12,KC,5,2,f"=LINEST({Y},{X5},TRUE,TRUE)")  # FF5 stats K12:L16 (R2=K14,SEy=L14)
spill(12,KC+3,5,2,f"=LINEST({Y},{X6},TRUE,TRUE)")# FF6 stats N12:O16 (R2=N14,SEy=O14)
a5,a5s="P5","P6"; a6,a6s="Q8","Q9"; r5,s5="K14","L14"; r6,s6="N14","O14"; vol6="K8"; vol6s="K9"
t0=d1+3
rg.cell(t0-1,1,value="RESULT (does VOL improve the fit for CVX?)").font=SUB
for i,h in enumerate(["Metric","FF5","FF6 (+VOL)","Change"]):
    c=rg.cell(t0,1+i,value=h); c.font=HDR; c.fill=FILL; c.alignment=CTR
def adj(r2,k): return f"1-(1-{r2})*({NOBS}-1)/({NOBS}-{k}-1)"
rg.cell(t0+1,1,value="Adjusted R²").font=BOLD
rg.cell(t0+1,2,value="="+adj(r5,5)).number_format=PCT1
rg.cell(t0+1,3,value="="+adj(r6,6)).number_format=PCT1
rg.cell(t0+1,4,value=f"=C{t0+1}-B{t0+1}").number_format=PCT1; rg.cell(t0+1,4).fill=GOOD
rg.cell(t0+2,1,value="R²").font=BOLD
rg.cell(t0+2,2,value=f"={r5}").number_format=PCT1; rg.cell(t0+2,3,value=f"={r6}").number_format=PCT1; rg.cell(t0+2,4,value=f"=C{t0+2}-B{t0+2}").number_format=PCT1
rg.cell(t0+3,1,value="Error term (resid. std err)").font=BOLD
rg.cell(t0+3,2,value=f"={s5}").number_format=PCT3; rg.cell(t0+3,3,value=f"={s6}").number_format=PCT3; rg.cell(t0+3,4,value=f"=C{t0+3}-B{t0+3}").number_format=PCT3; rg.cell(t0+3,4).fill=GOOD
rg.cell(t0+4,1,value="Alpha (monthly)").font=BOLD
rg.cell(t0+4,2,value=f"={a5}").number_format=PCT3; rg.cell(t0+4,3,value=f"={a6}").number_format=PCT3
rg.cell(t0+5,1,value="Alpha t-stat").font=BOLD
rg.cell(t0+5,2,value=f"={a5}/{a5s}").number_format=NUM2; rg.cell(t0+5,3,value=f"={a6}/{a6s}").number_format=NUM2
rg.cell(t0+6,1,value="VOL beta (t-stat)").font=BOLD
rg.cell(t0+6,3,value=f"={vol6}").number_format=NUM2; rg.cell(t0+6,4,value=f"={vol6}/{vol6s}").number_format=NUM2
for col,w in zip("ABCD",[26,14,14,12]): rg.column_dimensions[col].width=w
rg.cell(t0+8,1,value="If Adjusted R2 barely moves and VOL's t-stat is small, the volume factor adds nothing for CVX beyond FF5 — a real (null) finding.").font=NOTE

# ---- Charts tab (native, live Excel charts) ----
from openpyxl.chart import BarChart, LineChart, ScatterChart, Reference, Series
ch=wb.create_sheet("Charts")
ch["A1"]="CVX — Factor Model Charts"; ch["A1"].font=TITLE
# FF5 betas, from Regression FF5 coef spill (K5:P6; reverse order CMA,RMW,HML,SMB,Mkt,intercept)
for c,h in enumerate(["Factor","Beta","t-stat"],1):
    cc=ch.cell(3,c,value=h); cc.font=HDR; cc.fill=FILL; cc.alignment=CTR
for i,(nm,col) in enumerate([("Mkt-RF","O"),("SMB","N"),("HML","M"),("RMW","L"),("CMA","K")]):
    r=4+i
    ch.cell(r,1,value=nm).font=BOLD
    ch.cell(r,2,value=f"=Regression!{col}5").number_format=NUM2
    ch.cell(r,3,value=f"=Regression!{col}5/Regression!{col}6").number_format=NUM2
# cumulative growth of $1 (excess returns): CVX=Reg B, Market=Reg C(Mkt_RF), VOL=Reg H
for c,h in enumerate(["Month","CVX","Market","VOL factor"],5):
    cc=ch.cell(3,c,value=h); cc.font=HDR; cc.fill=FILL; cc.alignment=CTR
ch.cell(4,5,value="Start")
for c in (6,7,8): ch.cell(4,c,value=1.0).number_format=NUM2
# actual vs fitted (excess %)
ch.cell(3,10,value="Actual").font=HDR; ch.cell(3,10).fill=FILL
ch.cell(3,11,value="Fitted").font=HDR; ch.cell(3,11).fill=FILL
for k in range(NOBS):
    r=5+k; rr=d0+k   # Regression data row (d0..d1)
    ch.cell(r,5,value=f"=Regression!A{rr}").number_format="mmm-yyyy"
    ch.cell(r,6,value=f"=F{r-1}*(1+Regression!B{rr})").number_format=NUM2
    ch.cell(r,7,value=f"=G{r-1}*(1+Regression!C{rr})").number_format=NUM2
    ch.cell(r,8,value=f"=H{r-1}*(1+Regression!H{rr})").number_format=NUM2
    ch.cell(r,10,value=f"=Regression!B{rr}").number_format=PCT
    ch.cell(r,11,value=(f"=Regression!$P$5+Regression!C{rr}*Regression!$O$5+Regression!D{rr}*Regression!$N$5"
                        f"+Regression!E{rr}*Regression!$M$5+Regression!F{rr}*Regression!$L$5+Regression!G{rr}*Regression!$K$5")).number_format=PCT
last=4+NOBS
# bar: betas
bar=BarChart(); bar.type="bar"; bar.title="CVX factor exposures (betas)"; bar.height=7; bar.width=13
bar.add_data(Reference(ch,min_col=2,min_row=3,max_row=8),titles_from_data=True)
bar.set_categories(Reference(ch,min_col=1,min_row=4,max_row=8)); bar.legend=None
ch.add_chart(bar,"M3")
# line: cumulative growth
ln=LineChart(); ln.title="Growth of $1 — cumulative excess return"; ln.height=7.5; ln.width=15
ln.add_data(Reference(ch,min_col=6,max_col=8,min_row=3,max_row=last),titles_from_data=True)
ln.set_categories(Reference(ch,min_col=5,min_row=4,max_row=last)); ln.y_axis.title="Value of $1"
ch.add_chart(ln,"M18")
# scatter: actual vs fitted
sc=ScatterChart(); sc.title="Actual vs. fitted excess return"; sc.height=7.5; sc.width=11
sc.x_axis.title="Fitted"; sc.y_axis.title="Actual"
xs=Reference(ch,min_col=11,min_row=5,max_row=last); ys=Reference(ch,min_col=10,min_row=5,max_row=last)
s=Series(ys,xs,title="months"); s.marker.symbol="circle"; s.marker.size=5; s.graphicalProperties.line.noFill=True
sc.series.append(s); sc.legend=None
ch.add_chart(sc,"M34")
for col,w in zip("ABCDEFGHIJK",[9,8,8,3,10,8,8,9,3,9,9]): ch.column_dimensions[col].width=w

# READ ME
rm=wb.create_sheet("READ ME",0); rm.column_dimensions["A"].width=2; rm.column_dimensions["B"].width=100
def L(r,t,f=None):
    c=rm.cell(r,2,value=t); c.font=f or Font(name=A); c.alignment=Alignment(wrap_text=True,vertical="top"); return r+1
r=2; r=L(r,"CVX + Real Volume Factor",TITLE); r+=1
r=L(r,"WHAT THIS IS",SUB)
r=L(r,"REAL data: 15 stocks (AAPL, MSFT, NVDA, AMZN, JPM, XOM, JNJ, PG, KO, CAT, DUK, NEE, EMR, ITW, CVX), monthly 2020-2026. A volume factor is built from the 15-stock universe, then added to the real Fama-French 5 factors to see if it explains Chevron's returns any better.")
r+=1
r=L(r,"TABS",SUB)
for t,d in [("Prices / Volume","Real monthly close and share volume (STOCKHISTORY)."),
    ("DollarVol","Close x Volume (the sort variable)."),
    ("Returns","Monthly returns (formula)."),
    ("VolRank","Ranks the 15 stocks by dollar volume each month."),
    ("VOL_Factor","Top-5 minus bottom-5 dollar-volume return, sorted on the prior month."),
    ("Factors","Real Fama-French 5 factors."),
    ("Regression","CVX excess return on FF5 vs FF5+VOL, with the result table.")]:
    c=rm.cell(r,2,value=f"- {t}: {d}"); c.font=Font(name=A); c.alignment=Alignment(wrap_text=True,vertical="top"); r+=1
r+=1
r=L(r,"WHAT IT FOUND",SUB)
r=L(r,"For CVX over this window, the volume factor does NOT improve the fit — adjusted R2 barely moves and VOL's loading is not significant. That is a legitimate empirical result: this volume factor carries no extra information for Chevron beyond the 5 Fama-French factors. (A size-neutral 2x3 sort and a bigger universe could change this; note also this is a plain high-minus-low volume sort, not size-controlled, because market cap needs shares outstanding.)")
r+=1
r=L(r,"COLOR KEY",SUB); r=L(r,"Blue = data. Black = formula. Green = link. Green fill = the key result cells.")
rm.sheet_view.showGridLines=False

order={"READ ME":0,"Prices":1,"Volume":2,"DollarVol":3,"Returns":4,"VolRank":5,"VOL_Factor":6,"Factors":7,"Regression":8}
wb._sheets.sort(key=lambda s:order[s.title]); wb.active=0
wb.save("/home/claude/CVX_Real_VolumeFactor.xlsx")
print("saved | target CVX | obs",NOBS)
