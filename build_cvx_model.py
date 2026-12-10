"""CVX Fama-French 5-factor exposure model, current window, merged with the user's FF file."""
import csv, re, os, zipfile
from datetime import datetime
from collections import OrderedDict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

CVX_RAW = """1/1/2020 107.14
2/1/2020 93.34
3/1/2020 72.46
4/1/2020 92.00
5/1/2020 91.70
6/1/2020 89.23
7/1/2020 83.94
8/1/2020 83.93
9/1/2020 72.00
10/1/2020 69.50
11/1/2020 87.18
12/1/2020 84.45
1/1/2021 85.20
2/1/2021 100.00
3/1/2021 104.79
4/1/2021 103.07
5/1/2021 103.79
6/1/2021 104.74
7/1/2021 101.81
8/1/2021 96.77
9/1/2021 101.45
10/1/2021 114.49
11/1/2021 112.87
12/1/2021 117.35
1/1/2022 131.33
2/1/2022 144.00
3/1/2022 162.83
4/1/2022 156.67
5/1/2022 174.66
6/1/2022 144.78
7/1/2022 163.78
8/1/2022 158.06
9/1/2022 143.67
10/1/2022 180.90
11/1/2022 183.31
12/1/2022 179.49
1/1/2023 174.02
2/1/2023 160.77
3/1/2023 163.16
4/1/2023 168.58
5/1/2023 150.62
6/1/2023 157.35
7/1/2023 163.66
8/1/2023 161.10
9/1/2023 168.62
10/1/2023 145.73
11/1/2023 143.60
12/1/2023 149.16
1/1/2024 147.43
2/1/2024 152.01
3/1/2024 157.74
4/1/2024 161.27
5/1/2024 162.30
6/1/2024 156.42
7/1/2024 160.47
8/1/2024 147.95
9/1/2024 147.27
10/1/2024 148.82
11/1/2024 161.93
12/1/2024 144.84
1/1/2025 149.19
2/1/2025 158.62
3/1/2025 167.29
4/1/2025 136.06
5/1/2025 136.70
6/1/2025 143.19
7/1/2025 151.64
8/1/2025 160.60
9/1/2025 155.29
10/1/2025 157.72
11/1/2025 151.13
12/1/2025 152.41
1/1/2026 176.90
2/1/2026 186.76
3/1/2026 206.90
4/1/2026 193.31
5/1/2026 182.46
6/1/2026 165.76
7/1/2026 196.83
8/1/2026 206.14
9/1/2026 203.67"""

# ---- CVX prices -> {YYYYMM: close} ----
cvx = OrderedDict()
for ln in CVX_RAW.strip().splitlines():
    d, p = ln.split()
    dt = datetime.strptime(d, "%m/%d/%Y")
    cvx[dt.strftime("%Y%m")] = float(p)

# ---- FF factors (ensure extracted) ----
ff_csv = "/home/claude/ff/F-F_Research_Data_5_Factors_2x3.csv"
if not os.path.exists(ff_csv):
    up = "/root/.claude/uploads/e838aa57-1b5d-57cc-9d2d-5bc5b5ca1b6d/89fad069-F-F_Research_Data_5_Factors_2x3_CSV.zip"
    os.makedirs("/home/claude/ff", exist_ok=True)
    zipfile.ZipFile(up).extractall("/home/claude/ff")
ff = {}
for line in open(ff_csv):
    m = re.match(r'^\s*(\d{6}),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*)', line)
    if m:
        ff[m.group(1)] = [float(m.group(i))/100.0 for i in range(2, 8)]  # Mkt-RF,SMB,HML,RMW,CMA,RF
ff_max = max(ff.keys())

# ---- merge on overlap, compute returns ----
months = sorted(k for k in cvx if k in ff)
records = []
prev = None
for k in months:
    px = cvx[k]
    ret = None if prev is None else px/prev - 1
    mktrf, smb, hml, rmw, cma, rf = ff[k]
    records.append([datetime.strptime(k+"01", "%Y%m%d"), px, ret, mktrf, smb, hml, rmw, cma, rf])
    prev = px
records = [r for r in records if r[2] is not None]

# ---- styles ----
ARIAL="Arial"
HDR=Font(name=ARIAL,bold=True,color="FFFFFF"); BLUE=Font(name=ARIAL,color="0000FF")
BLACK=Font(name=ARIAL,color="000000"); GREEN=Font(name=ARIAL,color="008000")
NOTE=Font(name=ARIAL,italic=True,color="7F7F7F"); TITLE=Font(name=ARIAL,bold=True,size=14,color="1F3864")
SUB=Font(name=ARIAL,bold=True,size=11,color="1F3864")
FILL=PatternFill("solid",fgColor="1F3864"); thin=Side(style="thin",color="D9D9D9")
BORD=Border(left=thin,right=thin,top=thin,bottom=thin); CTR=Alignment(horizontal="center")
PCT="0.00%"; NUM2="0.00"; PCT1="0.0%"
def hd(ws,row,labels,start=1):
    for i,h in enumerate(labels):
        c=ws.cell(row=row,column=start+i,value=h); c.font=HDR; c.fill=FILL; c.alignment=CTR; c.border=BORD

wb=Workbook()
# ---- Data ----
ws=wb.active; ws.title="Data"
cols=["Month","CVX_Close","CVX_Ret","Mkt_RF","SMB","HML","RMW","CMA","RF","CVX_ExRet"]
hd(ws,1,cols); R0=2
for i,rec in enumerate(records):
    r=R0+i; dt,px,ret,mktrf,smb,hml,rmw,cma,rf=rec
    dc=ws.cell(r,1,value=dt); dc.number_format="mmm-yyyy"; dc.font=BLUE
    pc=ws.cell(r,2,value=round(px,2)); pc.number_format="$#,##0.00"; pc.font=BLUE
    if i==0:
        rc=ws.cell(r,3,value=round(ret,6)); rc.font=BLUE
    else:
        rc=ws.cell(r,3,value=f"=B{r}/B{r-1}-1"); rc.font=BLACK
    rc.number_format=PCT
    for j,val in enumerate([mktrf,smb,hml,rmw,cma,rf]):
        cc=ws.cell(r,4+j,value=round(val,6)); cc.number_format=PCT; cc.font=BLUE
    ex=ws.cell(r,10,value=f"=C{r}-I{r}"); ex.number_format=PCT; ex.font=BLACK
for i,w in enumerate([11,12,11,10,9,9,9,9,9,12]): ws.column_dimensions[get_column_letter(i+1)].width=w
ws.freeze_panes="A2"
ws.cell(1,12,value="Blue = data. Black = formula. CVX_Ret = this Close / prev Close - 1. CVX_ExRet = CVX_Ret - RF.").font=NOTE
ws.cell(2,12,value="CVX close from Excel STOCKHISTORY (real). Factors from your Ken French 5-factor file (%/100).").font=NOTE
ws.cell(3,12,value="NOTE: STOCKHISTORY close is split- but not dividend-adjusted, so this is price return; it nudges alpha down by ~CVX's dividend yield. Betas are unaffected. Use total-return prices for a final hand-in.").font=NOTE

# ---- Regression ----
rg=wb.create_sheet("Regression")
rg["A1"]="CVX — Fama-French 5-Factor Exposure Regression"; rg["A1"].font=TITLE
rg["A2"]=f"y = CVX excess return. X = Mkt-RF, SMB, HML, RMW, CMA. {len(records)} monthly obs ({records[0][0]:%b-%Y} to {records[-1][0]:%b-%Y})."; rg["A2"].font=NOTE
H=4; D0=5; NOBS=len(records); D1=D0+NOBS-1
hd(rg,H,["Month","y: CVX_ExRet","Mkt_RF","SMB","HML","RMW","CMA"])
for i in range(NOBS):
    r=D0+i; src=R0+i
    d=rg.cell(r,1,value=f"=Data!A{src}"); d.number_format="mmm-yyyy"; d.font=GREEN
    y=rg.cell(r,2,value=f"=Data!J{src}"); y.number_format=PCT; y.font=GREEN
    for j,sc in enumerate(["D","E","F","G","H"]):
        c=rg.cell(r,3+j,value=f"=Data!{sc}{src}"); c.number_format=PCT; c.font=GREEN
for i in range(7): rg.column_dimensions[get_column_letter(i+1)].width=12
X=f"C{D0}:G{D1}"; Y=f"B{D0}:B{D1}"; LC=9; LR=D0
lincols=[get_column_letter(LC+i) for i in range(6)]
rev=["CMA","RMW","HML","SMB","Mkt_RF","Intercept"]
rg.cell(LR-1,LC,value="RAW LINEST (coefficients in REVERSE order, intercept last):").font=SUB
for i,l in enumerate(rev):
    c=rg.cell(H,LC+i,value=l); c.font=Font(name=ARIAL,bold=True,size=9,color="7F7F7F"); c.alignment=CTR
ref=f"{lincols[0]}{LR}:{lincols[-1]}{LR+1}"
rg[f"{lincols[0]}{LR}"]=ArrayFormula(ref,f"=LINEST({Y},{X},TRUE,TRUE)")
for rr in range(LR,LR+2):
    for i in range(6):
        cc=rg.cell(rr,LC+i); cc.number_format=NUM2; cc.font=BLACK
rg.cell(LR,LC+6,value="coefficient").font=NOTE; rg.cell(LR+1,LC+6,value="std error").font=NOTE
IT=LR+4
rg.cell(IT-1,LC,value="EXPOSURES (betas + t-stats):").font=SUB
hd(rg,IT,["Factor","Beta","Std Err","t-stat","Significant?"],start=LC)
def cl(idx,off): return f"{lincols[idx]}{LR+off}"
order=[("Alpha (monthly)",5),("Mkt_RF",4),("SMB",3),("HML",2),("RMW",1),("CMA",0)]
for k,(lab,idx) in enumerate(order):
    r=IT+1+k; rg.cell(r,LC,value=lab).font=BLACK
    b=cl(idx,0); s=cl(idx,1)
    bc=rg.cell(r,LC+1,value=f"={b}"); bc.number_format=(PCT if lab.startswith("Alpha") else NUM2); bc.font=BLACK
    sc=rg.cell(r,LC+2,value=f"={s}"); sc.number_format=(PCT if lab.startswith("Alpha") else NUM2); sc.font=BLACK
    tc=rg.cell(r,LC+3,value=f"=IFERROR({b}/{s},\"\")"); tc.number_format=NUM2; tc.font=BLACK
    rc=rg.cell(r,LC+4,value=f'=IF(ABS({b}/{s})>=2,"yes (|t|>=2)","no")'); rc.font=NOTE
FS=IT+len(order)+2
rg.cell(FS,LC,value="n (obs)").font=BLACK; rg.cell(FS,LC+1,value=f"=COUNT({Y})").font=BLACK
rg.cell(FS+1,LC,value="R²").font=BLACK
rc=rg.cell(FS+1,LC+1,value=f"=INDEX(LINEST({Y},{X},TRUE,TRUE),3,1)"); rc.number_format=PCT1; rc.font=BLACK
for i in range(7): rg.column_dimensions[get_column_letter(LC+i)].width=13
rg.freeze_panes="A5"

# ---- READ ME ----
rm=wb.create_sheet("READ ME",0)
rm.column_dimensions["A"].width=2; rm.column_dimensions["B"].width=98
def line(r,t,f=None):
    c=rm.cell(r,2,value=t); c.font=f or Font(name=ARIAL); c.alignment=Alignment(wrap_text=True,vertical="top"); return r+1
r=2
r=line(r,"CVX Fama-French 5-Factor Model",TITLE); r+=1
r=line(r,"WHAT'S HERE",SUB)
r=line(r,"Data tab: CVX monthly returns + the 5 Fama-French factors + CVX excess return. Regression tab: LINEST estimating CVX's exposure (beta) to each factor, with t-stats and R².")
r+=1
r=line(r,"THE MODEL",SUB)
r=line(r,"CVX_ExRet = alpha + b1*(Mkt-RF) + b2*SMB + b3*HML + b4*RMW + b5*CMA + error",Font(name="Consolas",bold=True))
r+=1
r=line(r,"WHAT TO LOOK FOR",SUB)
r=line(r,"CVX is an energy / value name, so unlike a tech stock expect a positive HML (value) tilt and a positive CMA (conservative-investment) tilt. |t-stat| >= 2 = the loading is statistically real. Market beta says how much it swings with the market.")
r+=1
r=line(r,"DATA",SUB)
r=line(r,"CVX close pulled live via Excel's STOCKHISTORY (real prices, 2020-2026). Factors straight from your Ken French 5-factor file, /100 to decimals. Window is capped where the factor file ends. One caveat: STOCKHISTORY close is split- but not dividend-adjusted, so returns are price-only — fine here, but use total-return prices for the graded version.")
r+=1
r=line(r,"LINEST GOTCHA",SUB)
r=line(r,"LINEST returns coefficients in REVERSE column order with the intercept last — the grey labels on the Regression tab show the reversal, and the EXPOSURES table maps each one back to the right factor.")
rm.sheet_view.showGridLines=False
wb._sheets.sort(key=lambda s:{"READ ME":0,"Data":1,"Regression":2}[s.title]); wb.active=0
wb.save("/home/claude/CVX_FamaFrench.xlsx")
print("saved | obs:",NOBS,"| window:",records[0][0].strftime("%Y-%m"),"->",records[-1][0].strftime("%Y-%m"),"| ff_max:",ff_max)
