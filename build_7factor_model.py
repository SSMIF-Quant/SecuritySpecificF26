"""7-factor Extended Fama-French (Garmash 2025): FF5 + VOL + TUR via 2x3 size sorts,
with the FF5 -> FF6 -> FF7 error / adjusted-R2 / alpha comparison."""
import re, os, zipfile
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

np.random.seed(3)
# real FF5
rows=[]
for line in open("/home/claude/ff/F-F_Research_Data_5_Factors_2x3.csv"):
    m=re.match(r'^\s*(\d{6}),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*)',line)
    if m: rows.append((m.group(1),[float(m.group(i))/100 for i in range(2,8)]))
rows=rows[-60:]; months=[r[0] for r in rows]
F=np.array([r[1][:5] for r in rows]); RF=np.array([r[1][5] for r in rows]); T=len(rows); N=40

# synthetic universe with latent VOL & TUR premia
Lvol=np.random.normal(0.003,0.020,T); Ltur=np.random.normal(0.002,0.018,T)
volrank=np.random.permutation(N); turrank=np.random.permutation(N)
volload=np.linspace(0.8,-0.4,N)[np.argsort(volrank)]
turload=np.linspace(-0.4,0.8,N)[np.argsort(turrank)]
bmkt=np.random.normal(1,0.15,N); bsmb=np.random.normal(0.1,0.3,N); bhml=np.random.normal(0,0.3,N)
R=np.zeros((T,N))
for j in range(N):
    R[:,j]=RF+bmkt[j]*F[:,0]+bsmb[j]*F[:,1]+bhml[j]*F[:,2]+volload[j]*Lvol+turload[j]*Ltur+np.random.normal(0,0.035,T)
mktcap=np.random.lognormal(np.log(1e10),1.0,N)
vollev=np.linspace(1,10,N)[np.argsort(volrank)]
turlev=np.linspace(1,10,N)[np.argsort(turrank)]
tgt=int(np.argmax(np.abs(volload)+np.abs(turload)))

# styles
A="Arial"; HDR=Font(name=A,bold=True,color="FFFFFF"); BLUE=Font(name=A,color="0000FF"); BLACK=Font(name=A,color="000000")
GREEN=Font(name=A,color="008000"); NOTE=Font(name=A,italic=True,color="7F7F7F"); BOLD=Font(name=A,bold=True)
TITLE=Font(name=A,bold=True,size=14,color="1F3864"); SUB=Font(name=A,bold=True,size=11,color="1F3864")
FILL=PatternFill("solid",fgColor="1F3864"); GOOD=PatternFill("solid",fgColor="E2EFDA"); CTR=Alignment(horizontal="center")
PCT="0.00%"; PCT3="0.000%"; PCT1="0.0%"; NUM2="0.00"; USD="$#,##0"
def H(ws,row,labels,start=1):
    for i,h in enumerate(labels):
        c=ws.cell(row,start+i,value=h); c.font=HDR; c.fill=FILL; c.alignment=CTR
tickers=[f"STK{i+1:02d}" for i in range(N)]
C0="B"; C1=get_column_letter(1+N)   # B .. AO
DR0=2; DR1=DR0+T-1

wb=Workbook()
# Universe_Returns
ur=wb.active; ur.title="Universe_Returns"; H(ur,1,["Month"]+tickers)
for i in range(T):
    ur.cell(DR0+i,1,value=months[i]).font=BLUE
    for j in range(N):
        c=ur.cell(DR0+i,2+j,value=round(float(R[i,j]),6)); c.number_format=PCT; c.font=BLUE
ur.freeze_panes="B2"; ur.column_dimensions["A"].width=9
ur.cell(1,N+3,value="SYNTHETIC stock returns.").font=NOTE

# Characteristics (static per stock): MktCap, VolLevel, TurLevel
ch=wb.create_sheet("Characteristics"); H(ch,1,["Metric"]+tickers)
ch.cell(2,1,value="MktCap").font=BOLD; ch.cell(3,1,value="VolLevel").font=BOLD; ch.cell(4,1,value="TurLevel").font=BOLD
for j in range(N):
    ch.cell(2,2+j,value=round(float(mktcap[j]),0)).font=BLUE; ch.cell(2,2+j).number_format=USD
    ch.cell(3,2+j,value=round(float(vollev[j]),3)).font=BLUE
    ch.cell(4,2+j,value=round(float(turlev[j]),3)).font=BLUE
ch.column_dimensions["A"].width=10
ch.cell(6,1,value="SYNTHETIC. Size sort on MktCap; VOL sort on VolLevel; TUR sort on TurLevel.").font=NOTE

# Labels (formulas): Size S/B, VolTerc H/N/L, TurTerc H/N/L  (2x3 breakpoints: median size, 30/70 characteristic)
lb=wb.create_sheet("Labels"); H(lb,1,["Metric"]+tickers)
lb.cell(2,1,value="Size").font=BOLD; lb.cell(3,1,value="VolTerc").font=BOLD; lb.cell(4,1,value="TurTerc").font=BOLD
for j in range(N):
    col=get_column_letter(2+j)
    lb.cell(2,2+j,value=f'=IF(Characteristics!{col}2<=MEDIAN(Characteristics!$B2:${C1}2),"S","B")').font=BLACK
    lb.cell(3,2+j,value=f'=IF(Characteristics!{col}3>=PERCENTILE(Characteristics!$B3:${C1}3,0.7),"H",IF(Characteristics!{col}3<=PERCENTILE(Characteristics!$B3:${C1}3,0.3),"L","N"))').font=BLACK
    lb.cell(4,2+j,value=f'=IF(Characteristics!{col}4>=PERCENTILE(Characteristics!$B4:${C1}4,0.7),"H",IF(Characteristics!{col}4<=PERCENTILE(Characteristics!$B4:${C1}4,0.3),"L","N"))').font=BLACK
lb.column_dimensions["A"].width=10
lb.cell(6,1,value="2x3 groups: Size (median split) x characteristic (top 30%=H, bottom 30%=L).").font=NOTE

# Factors (real FF5)
fc=wb.create_sheet("Factors"); H(fc,1,["Month","Mkt_RF","SMB","HML","RMW","CMA","RF"])
for i in range(T):
    fc.cell(DR0+i,1,value=months[i]).font=BLUE
    for j,v in enumerate(list(F[i])+[RF[i]]):
        c=fc.cell(DR0+i,2+j,value=round(float(v),6)); c.number_format=PCT; c.font=BLUE
fc.freeze_panes="B2"; fc.column_dimensions["A"].width=9
fc.cell(1,9,value="REAL Fama-French 5 factors.").font=NOTE

# Factors_Built: VOL & TUR = size-neutral high-minus-low (2x3), guarded
fb=wb.create_sheet("Factors_Built"); H(fb,1,["Month","VOL","TUR"])
size=f"Labels!$B$2:${C1}$2"; volt=f"Labels!$B$3:${C1}$3"; turt=f"Labels!$B$4:${C1}$4"
for i in range(T):
    r=DR0+i; ret=f"Universe_Returns!$B{r}:${C1}{r}"
    fb.cell(r,1,value=f"=Universe_Returns!A{r}").font=GREEN
    vol=(f'=IFERROR(0.5*(AVERAGEIFS({ret},{size},"S",{volt},"H")+AVERAGEIFS({ret},{size},"B",{volt},"H"))'
         f'-0.5*(AVERAGEIFS({ret},{size},"S",{volt},"L")+AVERAGEIFS({ret},{size},"B",{volt},"L")),'
         f'AVERAGEIFS({ret},{volt},"H")-AVERAGEIFS({ret},{volt},"L"))')
    tur=(f'=IFERROR(0.5*(AVERAGEIFS({ret},{size},"S",{turt},"H")+AVERAGEIFS({ret},{size},"B",{turt},"H"))'
         f'-0.5*(AVERAGEIFS({ret},{size},"S",{turt},"L")+AVERAGEIFS({ret},{size},"B",{turt},"L")),'
         f'AVERAGEIFS({ret},{turt},"H")-AVERAGEIFS({ret},{turt},"L"))')
    fb.cell(r,2,value=vol).number_format=PCT; fb.cell(r,3,value=tur).number_format=PCT
fb.freeze_panes="B2"; fb.column_dimensions["A"].width=9
fb.cell(1,5,value="VOL/TUR = 1/2(SmallHigh+BigHigh) - 1/2(SmallLow+BigLow): size-neutral high-minus-low, per the paper's 2x3 sort.").font=NOTE

# Regression
rg=wb.create_sheet("Regression")
rg["A1"]="7-Factor Extended Fama-French — FF5 vs FF6 vs FF7"; rg["A1"].font=TITLE
rg["A2"]=f"Target = {tickers[tgt]}. Add VOL then TUR and watch adjusted R2 rise, the error term shrink, and alpha move toward zero (the paper's test)."
rg["A2"].font=NOTE
H(rg,4,["Month","y: ExRet","Mkt_RF","SMB","HML","RMW","CMA","VOL","TUR"])
d0=5; NOBS=T; d1=d0+NOBS-1
for i in range(NOBS):
    r=d0+i; src=DR0+i; tcol=get_column_letter(2+tgt)
    rg.cell(r,1,value=f"=Factors!A{src}").font=GREEN
    rg.cell(r,2,value=f"=Universe_Returns!{tcol}{src}-Factors!G{src}").number_format=PCT
    for j,fcol in enumerate(["B","C","D","E","F"]):
        rg.cell(r,3+j,value=f"=Factors!{fcol}{src}").number_format=PCT
    rg.cell(r,8,value=f"=Factors_Built!B{src}").number_format=PCT
    rg.cell(r,9,value=f"=Factors_Built!C{src}").number_format=PCT
for i in range(9): rg.column_dimensions[get_column_letter(1+i)].width=10

Y=f"B{d0}:B{d1}"; X5=f"C{d0}:G{d1}"; X6=f"C{d0}:H{d1}"; X7=f"C{d0}:I{d1}"
def spill(ar,ac,nr,nc,formula):
    ref=f"{get_column_letter(ac)}{ar}:{get_column_letter(ac+nc-1)}{ar+nr-1}"
    rg[f"{get_column_letter(ac)}{ar}"]=ArrayFormula(ref,formula)
    for rr in range(ar,ar+nr):
        for cc in range(ac,ac+nc): rg.cell(rr,cc).font=BLACK
KC=11
rg.cell(4,KC,value="LINEST scratch").font=NOTE
spill(5,KC,2,6,f"=LINEST({Y},{X5},TRUE,TRUE)")   # FF5 coef/SE  K5:P6 (intercept P5)
spill(8,KC,2,7,f"=LINEST({Y},{X6},TRUE,TRUE)")   # FF6 coef/SE  K8:Q9 (intercept Q8; VOL=K8)
spill(11,KC,2,8,f"=LINEST({Y},{X7},TRUE,TRUE)")  # FF7 coef/SE  K11:R12 (intercept R11; TUR=K11; VOL=L11)
spill(15,KC,5,2,f"=LINEST({Y},{X5},TRUE,TRUE)")  # FF5 stats K15:L19 (R2=K17,SEy=L17)
spill(15,KC+3,5,2,f"=LINEST({Y},{X6},TRUE,TRUE)")# FF6 stats N15:O19 (R2=N17,SEy=O17)
spill(15,KC+6,5,2,f"=LINEST({Y},{X7},TRUE,TRUE)")# FF7 stats Q15:R19 (R2=Q17,SEy=R17)
a5,a5s="P5","P6"; a6,a6s="Q8","Q9"; a7,a7s="R11","R12"
r5,s5="K17","L17"; r6,s6="N17","O17"; r7,s7="Q17","R17"
vol6="K8"; vol7="L11"; tur7="K11"

t0=d1+3
rg.cell(t0-1,1,value="MODEL COMPARISON (does adding VOL then TUR improve the fit?)").font=SUB
for i,h in enumerate(["Metric","FF5","FF6 (+VOL)","FF7 (+VOL+TUR)"]):
    c=rg.cell(t0,1+i,value=h); c.font=HDR; c.fill=FILL; c.alignment=CTR
def adj(r2,k): return f"1-(1-{r2})*({NOBS}-1)/({NOBS}-{k}-1)"
def line3(label,b,c,d,fmt,r):
    rg.cell(r,1,value=label).font=BOLD
    for col,f in zip((2,3,4),(b,c,d)):
        if f is not None: rg.cell(r,col,value="="+f).number_format=fmt
rg.cell(t0+1,1,value="Adjusted R²").font=BOLD
rg.cell(t0+1,2,value="="+adj(r5,5)).number_format=PCT1
rg.cell(t0+1,3,value="="+adj(r6,6)).number_format=PCT1
rg.cell(t0+1,4,value="="+adj(r7,7)).number_format=PCT1
for cc in (2,3,4): rg.cell(t0+1,cc).fill=GOOD
line3("R²", r5, r6, r7, PCT1, t0+2)
rg.cell(t0+3,1,value="Error term (resid. std err)").font=BOLD
rg.cell(t0+3,2,value=f"={s5}").number_format=PCT3; rg.cell(t0+3,3,value=f"={s6}").number_format=PCT3; rg.cell(t0+3,4,value=f"={s7}").number_format=PCT3
for cc in (2,3,4): rg.cell(t0+3,cc).fill=GOOD
line3("Alpha (monthly)", a5, a6, a7, PCT3, t0+4)
rg.cell(t0+5,1,value="Alpha t-stat").font=BOLD
rg.cell(t0+5,2,value=f"={a5}/{a5s}").number_format=NUM2
rg.cell(t0+5,3,value=f"={a6}/{a6s}").number_format=NUM2
rg.cell(t0+5,4,value=f"={a7}/{a7s}").number_format=NUM2
rg.cell(t0+6,1,value="VOL beta").font=BOLD
rg.cell(t0+6,3,value=f"={vol6}").number_format=NUM2; rg.cell(t0+6,4,value=f"={vol7}").number_format=NUM2
rg.cell(t0+7,1,value="TUR beta").font=BOLD
rg.cell(t0+7,4,value=f"={tur7}").number_format=NUM2
for col,w in zip("ABCD",[26,14,14,16]): rg.column_dimensions[col].width=w
rg.cell(t0+9,1,value="Paper's finding: adjusted R2 rises, the error term (residual std err) falls, and alpha shrinks toward zero as VOL and TUR are added.").font=NOTE

# READ ME
rm=wb.create_sheet("READ ME",0)
rm.column_dimensions["A"].width=2; rm.column_dimensions["B"].width=100
def L(r,t,f=None):
    c=rm.cell(r,2,value=t); c.font=f or Font(name=A); c.alignment=Alignment(wrap_text=True,vertical="top"); return r+1
r=2; r=L(r,"7-Factor Extended Fama-French (VOL + TUR)",TITLE); r+=1
r=L(r,"WHAT THIS IS",SUB)
r=L(r,"Implements Garmash (2025): add a Volume (VOL) and Turnover (TUR) factor to the 5 Fama-French factors, each built by a 2x3 size sort, then test whether the extended model explains a stock's returns better (higher adjusted R2, smaller error term, alpha closer to zero).")
r+=1
r=L(r,"TABS",SUB)
for t,d in [("Universe_Returns","40 stocks' monthly returns (SYNTHETIC)."),
    ("Characteristics","Each stock's MktCap, VolLevel, TurLevel (SYNTHETIC) — the sort variables."),
    ("Labels","2x3 groups (formulas): Size S/B by median cap; H/N/L by 30/70 breakpoints on volume and turnover."),
    ("Factors","REAL Fama-French 5 factors."),
    ("Factors_Built","VOL & TUR = 1/2(SmallHigh+BigHigh) - 1/2(SmallLow+BigLow): size-neutral high-minus-low, the paper's construction."),
    ("Regression","Target regressed on FF5 vs FF6(+VOL) vs FF7(+VOL+TUR); the comparison table shows adjusted R2, error term, and alpha at each step.")]:
    c=rm.cell(r,2,value=f"- {t}: {d}"); c.font=Font(name=A); c.alignment=Alignment(wrap_text=True,vertical="top"); r+=1
r+=1
r=L(r,"IMPORTANT — SYNTHETIC UNIVERSE",SUB)
r=L(r,"Stock returns and characteristics are simulated (with real VOL/TUR premia built in) so the method runs end-to-end and the improvement is visible, matching the paper. On REAL data the gain may be smaller. To run it on real Chevron you need a UNIVERSE (~40-90 stocks) with, per stock: monthly return, market cap (size sort), dollar volume (VOL sort), and turnover = volume / shares outstanding (TUR sort). STOCKHISTORY gives return + volume; shares outstanding for turnover needs a separate source. Then CVX is just the regression target. The FF5 factors are already real.",Font(name=A,color="C00000"))
r+=1
r=L(r,"COLOR KEY",SUB); r=L(r,"Blue = data. Black = formula. Green = link. Green fill = the key comparison cells.")
rm.sheet_view.showGridLines=False

order={"READ ME":0,"Universe_Returns":1,"Characteristics":2,"Labels":3,"Factors":4,"Factors_Built":5,"Regression":6}
wb._sheets.sort(key=lambda s:order[s.title]); wb.active=0
wb.save("/home/claude/Extended_7Factor_Model.xlsx")
print("saved, target",tickers[tgt])
