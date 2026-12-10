"""Verify model-focused presentation and export its current visual package."""
from pathlib import Path
import zipfile,json,re,hashlib
from lxml import etree as E
import pandas as pd
import numpy as np
import pypdfium2 as pdf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import build_models_deck as build
from finalize_package import check_package,package

ROOT=build.ROOT;OUT=build.OUT;NS=build.NS
receipt=json.loads((OUT/'.build/models_build_receipt.json').read_text())
for name,digest in receipt['hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
orig=package(ROOT/'Quant Team Updates.pptx');full=package(OUT/'Quant Team Updates_Fama_French_updated.pptx');small=package(OUT/'fama_french_update.pptx')
for p,n in [(full,37),(small,2)]:
    check_package(p)
    assert len(E.fromstring(p['ppt/presentation.xml']).find('p:sldIdLst',NS))==n
assert [n for n in orig if orig[n]!=full[n]]==[n for n in orig if n in receipt['changed_parts']]
r=pd.read_csv(OUT/'charts/model_r2_heatmap_data.csv',index_col=0)
for slide in [34,35]:
    s=E.fromstring(small[f'ppt/slides/slide{slide}.xml'])
    text=' '.join(s.xpath('//a:t/text()',namespaces=NS))
    assert not any(w in text.lower()for w in ['provisional','hindsight','turnover','requires investigation'])
    assert 'Security Specific - Fama French'in text
    assert len(s.findall('.//a:tbl',NS))==1
    if slide==35:
        rows=s.findall('.//a:tbl/a:tr',NS)
        assert len(rows)==17
        for i,stock in enumerate(r.index,1):
            values=[''.join(c.xpath('.//a:t/text()',namespaces=NS))for c in rows[i].findall('a:tc',NS)]
            assert values==[stock]+[f'{v:.2f}'for v in r.loc[stock]]
    assert not any(w in text.lower()for w in ['lorem','ipsum','placeholder'])
source_pdf=pdf.PdfDocument(str(OUT/'.build/reference/Quant Team Updates.pdf'))
team_pdf=pdf.PdfDocument(str(OUT/'.build/render/Quant Team Updates_Fama_French_updated.pdf'))
standalone=pdf.PdfDocument(str(OUT/'.build/render/fama_french_update.pdf'))
assert len(team_pdf)==37 and len(standalone)==2
changed=[i+1 for i in range(37)if source_pdf[i].render(scale=.75).to_pil().tobytes()!=team_pdf[i].render(scale=.75).to_pil().tobytes()]
assert changed==[34,35],changed
for i in range(2):
    text=standalone[i].get_textpage().get_text_range()
    assert ('Model specifications'if i==0 else 'R² across')in text
    assert standalone[i].render(scale=1).to_pil().tobytes()==team_pdf[i+33].render(scale=1).to_pil().tobytes()
    standalone[i].render(scale=2.4).to_pil().save(OUT/f'previews/slide_{i+1}.png')
    standalone[i].render(scale=1.9).to_pil().save(OUT/f'.build/models_verified_revision_{i+1}.png')
notes=(OUT/'speaker_notes.md').read_text(encoding='utf-8')
scripts=[notes.split(f'## Slide {i} script\n\n')[1].split('\n## ')[0]for i in [1,2]]
words=sum(len(re.findall(r'\S+',s))for s in scripts)
assert 400<words<750,words
plt.rcParams.update({'font.family':'Arial','svg.fonttype':'none','figure.facecolor':'white'})
# Independent scientific chart exports; the slides retain fully editable native tables.
cmap=LinearSegmentedColormap.from_list('research',['#F4F7FB','#1F3A5F'])
values=np.vstack([r.to_numpy(),r.mean().to_numpy()]);labels=list(r.index)+['Mean']
fig,ax=plt.subplots(figsize=(11.5,7.0));fig.subplots_adjust(left=.09,right=.89,top=.88,bottom=.12)
im=ax.imshow(values,vmin=0,vmax=1,cmap=cmap,aspect='auto')
ax.set_xticks(np.arange(10),r.columns);ax.set_yticks(np.arange(16),labels);ax.xaxis.tick_top();ax.tick_params(length=0,pad=8,labelsize=11)
for i in range(16):
    for j in range(10):ax.text(j,i,f'{values[i,j]:.2f}',ha='center',va='center',color='#'+build.ink_for(build.blend(values[i,j])),fontsize=10,fontweight='bold'if i==15 else 'normal')
ax.axhline(14.5,color='white',lw=2)
for spine in ax.spines.values():spine.set_visible(False)
fig.colorbar(im,ax=ax,fraction=.026,pad=.03,label='R²',ticks=[0,.25,.5,.75,1])
fig.suptitle('R² across stocks and models',x=.09,ha='left',fontweight='bold',fontsize=20,color='#1F3A5F')
fig.text(.09,.05,'71 common months, Feb 2020–Dec 2025. Mean = arithmetic average of 15 separate stock regressions.',fontsize=10,color='#555555')
for ext in ['png','svg']:fig.savefig(OUT/f'charts/models_r2_heatmap.{ext}',dpi=320)
plt.close(fig)
model=pd.read_csv(OUT/'charts/model_specification_matrix.csv')
fig,ax=plt.subplots(figsize=(10,5.3));ax.axis('off')
t=ax.table(cellText=model.values,colLabels=model.columns,cellLoc='center',loc='center',colWidths=[.10,.10,.14,.14,.14,.14,.17])
t.auto_set_font_size(False);t.set_fontsize(12);t.scale(1,1.65)
for (i,j),cell in t.get_celld().items():
    cell.set_edgecolor('white')
    if i==0:cell.set_facecolor('#1F3A5F');cell.get_text().set_color('white');cell.get_text().set_weight('bold')
    else:
        value=str(model.iloc[i-1,j]);cell.set_facecolor('#DBE5F0'if value in ['●','Original','LOO']else'#F4F7FB');cell.get_text().set_color('#1F3A5F')
fig.suptitle('Ten model specifications',x=.10,ha='left',fontsize=20,fontweight='bold',color='#1F3A5F')
fig.text(.10,.05,'● included. Original VOL versus target-specific leave-one-out (LOO) VOL.',fontsize=11,color='#555555')
for ext in ['png','svg']:fig.savefig(OUT/f'charts/models_specification_matrix.{ext}',dpi=320)
plt.close(fig)
sources='''# Sources for the model-testing and R² slides

Turnover work is paused. This revision uses only existing M1–M10 common-sample results. No analysis was rerun or changed to produce the slides. No provisional notice is shown on the slides at the user's request; the current data-quality limitations remain in the speaker script and Q&A.

## Slide 1: exact model specification and testing procedure

- `config.yaml`, `models.M1` through `models.M10`, defines the factor columns. Every model includes Mkt_RF, SMB, HML, RMW and CMA. `src/regression.py`, `run_suite`, replaces VOL with the target's leave-one-out series for M10. `src/volume_factor.py` excludes the target before the lagged ranking, retaining five stocks per leg.
- M2 MOM; M3 BAB; M4 QMJ; M5 LIQ; M6 original VOL; M7 MOM/BAB/QMJ; M8 those three plus LIQ; M9 M8 plus original VOL; M10 M8 plus target-specific LOO VOL. The visible matrix and `charts/model_specification_matrix.csv` reproduce those definitions.
- `outputs/tables/regression_results.csv`, physical lines 152–301 (header is line 1), predicate `return_type=total_return, sample=common_primary`: 150 rows = 15 stocks × ten models. Each has n=71, start=2020-02 and end=2025-12. No maximum-available or legacy-price fits are mixed into the display.
- Dependent variable: monthly cash-reinvestment total return minus same-month RF. Intercept plus factor columns; OLS implemented by statsmodels. The stock return methodology and independent-action limitations remain documented in the research reports.
- `src/regression.py`, `fit_model`: conventional nested OLS F-tests and separate HAC joint Wald tests. Bartlett/Newey–West covariance with finite-sample correction and lag floor(4*(N/100)^(2/9)) = 3 for N=71. Added-factor robust joint inference uses an asymptotic chi-square reference.
- Original75 and revised75 are separately labeled individual-addition BH/BY testing families; joint/specification tests use separate families. The visual workflow does not imply one correction over every output or that F and Wald tests are interchangeable.

## Slide 2: exact R² values and averages

- `outputs/tables/primary_r2.csv`, physical lines 2–16 in displayed stock order, columns M1–M10: all 150 exact R² cells. Each cell is verified against its stock/model row in `regression_results.csv` using the primary-sample predicate above.
- Slide labels round ordinary R² to two decimals. Color uses one scale from 0 to 1; it does not encode significance. Raw values are reproduced in `charts/model_r2_heatmap_data.csv`.
- Mean row is the arithmetic mean across the 15 stock rows for each model. Exact averages are in `charts/model_r2_means.csv`. These are means of separate regression R² values, not pooled-model or portfolio R².
- R² = 1 − residual sum of squares / centered total sum of squares. Ordinary R² and adjusted R² are distinct. Adjusted R² is not displayed here; it remains in `outputs/tables/primary_adj_r2.csv`.
- Speaker's percentage figures equal these exact means ×100, rounded to one decimal:

'''
sources+=pd.DataFrame({'model':r.columns,'mean_R2':r.mean().values,'mean_percent':r.mean().values*100}).to_markdown(index=False,floatfmt='.6f')
sources+='\n\n## Input fingerprints\n\n'+ '\n'.join(f'- `{n}`: `{d}`'for n,d in receipt['hashes'].items())+'\n'
(OUT/'presentation_sources.md').write_text(sources,encoding='utf-8')
(OUT/'quality_control.md').write_text(f'''# Quality control: model specifications, workflow and R²

Two editable standalone slides and a 37-slide team copy were imported/rendered through LibreOffice. The model matrix and heatmap are native editable PowerPoint tables; workflow text/arrows are native editable objects. All 150 R² values were verified against current primary regressions. Mean values, model definitions, month range and embedded notes were checked. Slides show ordinary R², not adjusted R² or prediction results.

Only slides 34–35 differ visually from the source team deck. The other 35 slides match pixel-for-pixel at a common rendering scale; only the two slide XML and two notes parts changed. Original deck is unchanged. Packages pass ZIP/XML/internal-relationship checks. PowerPoint is unavailable locally; compatibility was checked using successful LibreOffice import/render.

Visual review corrected heatmap foreground contrast and separated the mean row. Both slides were inspected after rendering. No data-quality notices appear on the slides; caveats remain in the {words}-word script/Q&A for oral delivery. Turnover work was paused and no turnover models were added to these slides.

Current PNG/SVG chart exports use the `models_` prefix. Previous slides/charts/notes are preserved under outputs/archive/before_models_R2_slides. Research inputs and outputs remain unchanged.
''',encoding='utf-8')
(OUT/'evidence_audit.md').write_text('''# Evidence audit for revised presentation

Scope: existing M1–M10 current common-sample regressions only. Verified model definitions from config and target-specific M10 substitution from code; every R² heatmap cell matches its regression row. Identical 71 months across all 150 regressions. Mean row independently computed from 15 stock R² values, with no pooling or sample mixing. Exact sources, formulas and fingerprints are in presentation_sources.md. The user requests caveats in the spoken notes rather than on-slide notices. Turnover work is paused.
''',encoding='utf-8')
include=['fama_french_update.pptx','Quant Team Updates_Fama_French_updated.pptx','slide_content.md','speaker_notes.md','presentation_sources.md','quality_control.md','evidence_audit.md']
include += ['charts/'+n for n in ['model_r2_heatmap_data.csv','model_r2_means.csv','model_specification_matrix.csv','models_r2_heatmap.png','models_r2_heatmap.svg','models_specification_matrix.png','models_specification_matrix.svg']]
include += ['previews/slide_1.png','previews/slide_2.png']
with zipfile.ZipFile(OUT/'fama_french_presentation_package.zip','w',compression=zipfile.ZIP_DEFLATED)as z:
    for name in include:z.write(OUT/name,name)
with zipfile.ZipFile(OUT/'fama_french_presentation_package.zip')as z:assert z.testzip()is None
print(json.dumps(dict(verified_r2_cells=150,changed_team_slides=changed,script_words=words,package_files=len(include)),indent=2))
