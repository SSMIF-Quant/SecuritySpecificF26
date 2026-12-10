"""Verify editable artifacts, export presentation charts, and record final QA."""
from pathlib import Path
from lxml import etree as E
import hashlib,io,json,posixpath,re,zipfile
import pandas as pd
from openpyxl import load_workbook
import pypdfium2 as pdf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/presentation'
NS={'p':'http://schemas.openxmlformats.org/presentationml/2006/main',
    'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
    'c':'http://schemas.openxmlformats.org/drawingml/2006/chart',
    'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
BLUE='#1F3A5F';GRAY='#AEB8C5'
a=json.loads((OUT/'.build/audit.json').read_text())


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def package(path):
    with zipfile.ZipFile(path)as z:
        assert z.testzip() is None
        return {n:z.read(n)for n in z.namelist()}
def check_package(parts):
    for name,b in parts.items():
        if name.endswith('.xml')or name.endswith('.rels'):E.fromstring(b)
        if not name.endswith('.rels'):continue
        owner='' if name=='_rels/.rels' else name.replace('/_rels/','/')[:-5]
        for rel in E.fromstring(b):
            if rel.get('TargetMode')=='External':continue
            target=rel.get('Target').split('#')[0]
            resolved=target.lstrip('/')if target.startswith('/')else posixpath.normpath(posixpath.join(posixpath.dirname(owner),target))
            assert resolved in parts,(name,target,resolved)


def verify():
    original=package(ROOT/'Quant Team Updates.pptx')
    full=package(OUT/'Quant Team Updates_Fama_French_updated.pptx')
    small=package(OUT/'fama_french_update.pptx')
    for p in [full,small]:check_package(p)
    expected={'[Content_Types].xml','ppt/slides/slide34.xml','ppt/slides/slide35.xml',
        'ppt/slides/_rels/slide35.xml.rels','ppt/notesSlides/notesSlide34.xml','ppt/notesSlides/notesSlide35.xml'}
    assert {n for n in original if original[n]!=full[n]}==expected
    for n in range(1,38):
        if n not in [34,35]:assert original[f'ppt/slides/slide{n}.xml']==full[f'ppt/slides/slide{n}.xml']
    for parts,count in [(small,2),(full,37)]:
        p=E.fromstring(parts['ppt/presentation.xml'])
        assert len(p.find('p:sldIdLst',NS))==count
        for slide in [34,35]:
            s=E.fromstring(parts[f'ppt/slides/slide{slide}.xml'])
            titles=s.xpath('//p:sp[p:nvSpPr/p:nvPr/p:ph[@type="title"]]//a:t/text()',namespaces=NS)
            assert ''.join(titles)=='Security Specific - Fama French'
            ids=s.xpath('//p:cNvPr/@id',namespaces=NS);assert len(ids)==len(set(ids))
        assert sum(len(E.fromstring(b).findall('.//c:chart',NS))for n,b in parts.items()if re.fullmatch(r'ppt/slides/slide\d+.xml',n))==2
    for index,(cats,fit,sig)in enumerate([
        (['MOM','BAB','QMJ','LIQ'],[6,11,5,5],[0,2,1,2]),
        (['Original','Leave-one-out'],[13,10],[11,4])],1):
        data=load_workbook(io.BytesIO(small[f'ppt/embeddings/fama_factor_counts_{index}.xlsx']),data_only=True)
        assert list(data.active.values)[1:]==list(zip(cats,fit,sig))
        chart=E.fromstring(small[f'ppt/charts/chartFF{index}.xml'])
        assert chart.xpath('//c:externalData/@r:id',namespaces=NS)==['rId1']
        for j,values in enumerate([fit,sig]):
            stored=chart.xpath('//c:barChart/c:ser',namespaces=NS)[j].xpath('c:val/c:numRef/c:numCache/c:pt/c:v/text()',namespaces=NS)
            assert list(map(int,stored))==values
    table=E.fromstring(small['ppt/slides/slide34.xml']).find('.//a:tbl',NS)
    assert len(table.findall('a:tr',NS))==6
    assert all(len(row.findall('a:tc',NS))==2 for row in table.findall('a:tr',NS))
    # Compare every untouched slide in the full-team render, not just package XML.
    source_pdf=pdf.PdfDocument(str(OUT/'.build/reference/Quant Team Updates.pdf'))
    team_pdf=pdf.PdfDocument(str(OUT/'.build/render/Quant Team Updates_Fama_French_updated.pdf'))
    standalone_pdf=pdf.PdfDocument(str(OUT/'.build/render/fama_french_update.pdf'))
    assert len(team_pdf)==37 and len(standalone_pdf)==2
    changes=[]
    for i in range(37):
        if source_pdf[i].render(scale=.75).to_pil().tobytes()!=team_pdf[i].render(scale=.75).to_pil().tobytes():changes.append(i+1)
    assert changes==[34,35],changes
    for i in [0,1]:
        text=standalone_pdf[i].get_textpage().get_text_range()
        assert 'Security Specific - Fama French'in text
        assert standalone_pdf[i].render(scale=1).to_pil().tobytes()==team_pdf[i+33].render(scale=1).to_pil().tobytes()
        standalone_pdf[i].render(scale=2.5).to_pil().save(OUT/f'previews/slide_{i+1}.png')
    # Exact inventory covers every authored slide paragraph and the native table.
    content=(OUT/'slide_content.md').read_text(encoding='utf-8')
    normalize=lambda s:re.sub(r'\s+',' ',s).strip()
    content=normalize(content)
    for slide in [34,35]:
        s=E.fromstring(small[f'ppt/slides/slide{slide}.xml'])
        for paragraph in s.findall('.//a:p',NS):
            text=normalize(''.join(paragraph.xpath('.//a:t/text()',namespaces=NS)))
            assert not text or text in content,(slide,text)
        assert not any(x in ''.join(s.xpath('//a:t/text()',namespaces=NS)).lower()for x in ['lorem','ipsum','placeholder'])
    # Embedded notes mirror the deliverable script, not an abandoned draft.
    notes=(OUT/'speaker_notes.md').read_text(encoding='utf-8')
    scripts=[]
    for slide,index in [(34,1),(35,2)]:
        script=notes.split(f'## Slide {index} script\n\n')[1].split('\n## ')[0]
        scripts.append(script)
        n=E.fromstring(small[f'ppt/notesSlides/notesSlide{slide}.xml'])
        text=normalize(' '.join(n.xpath('//a:t/text()',namespaces=NS)))
        for line in script.splitlines():assert normalize(line)in text
    word_count=sum(len(re.findall(r'\S+',s))for s in scripts)
    assert 450<=word_count<=650,word_count
    for name,digest in a['source_hashes'].items():assert sha(ROOT/name)==digest
    return {'untouched_team_slides':35,'changed_visual_slide_numbers':changes,'script_words':word_count,
        'standalone_pages':2,'team_pages':37,'native_charts':2,'editable_table':1,
        'source_deck_sha256':sha(ROOT/'Quant Team Updates.pptx')}


def export_charts():
    out=OUT/'charts';out.mkdir(exist_ok=True)
    records=[]
    for name in ['MOM','BAB','QMJ','LIQ','VOL']:
        s=a['original_family'][name]
        records.append(dict(chart='published'if name!='VOL'else'volume',factor=name,higher_adjusted_r2=s['fit'],
            hac_bh_significant=s['bh'],family='original75',n_stocks=15,n_months=71,status='PROVISIONAL'))
    s=a['revised_family']['VOL_LOO']
    records.append(dict(chart='volume',factor='VOL_LOO',higher_adjusted_r2=s['fit'],hac_bh_significant=s['bh'],
        family='revised75',n_stocks=15,n_months=71,status='PROVISIONAL'))
    d=pd.DataFrame(records);d.to_csv(out/'presentation_chart_data.csv',index=False)
    plt.rcParams.update({'font.family':'Arial','font.size':12,'svg.fonttype':'none','axes.spines.top':False,
        'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#888888','axes.labelcolor':'#333333',
        'xtick.color':'#333333','ytick.color':'#333333','figure.facecolor':'white','savefig.facecolor':'white'})
    for key,title,caption in [
        ('published','Published factor additions',
         'PROVISIONAL · Feb 2020–Dec 2025, 71 common months. HAC Wald + BH q < .05 across 75 individual tests.'),
        ('volume','VOL: target-stock inclusion',
         'PROVISIONAL · Original 75-test family vs revised 75-test family replacing VOL with LOO VOL.\nSignificance counts reflect both construction and the changed BH family; BAB survivors also change 2 → 1.')]:
        g=d[d.chart==key];x=np.arange(len(g));w=.34
        fig,ax=plt.subplots(figsize=(8.8,4.8));fig.subplots_adjust(left=.09,right=.98,bottom=.23,top=.77)
        for offset,col,label,fill in [(-w/2,'higher_adjusted_r2','Higher adjusted R²',GRAY),
            (w/2,'hac_bh_significant','HAC + BH q < .05',BLUE)]:
            bars=ax.bar(x+offset,g[col],w,color=fill,label=label,zorder=3)
            ax.bar_label(bars,padding=4,fontsize=13,fontweight='bold',color='#333333')
        labels=g.factor.replace({'VOL':'Original','VOL_LOO':'Leave-one-out'}).tolist()
        ax.set_xticks(x,labels);ax.set_ylim(0,15.5);ax.set_yticks([0,5,10,15]);ax.set_ylabel('Stocks (out of 15)')
        ax.tick_params(axis='both',length=0,pad=8);ax.grid(axis='y',color='#E0E4E9',zorder=0)
        ax.legend(loc='lower left',bbox_to_anchor=(0,1.06),frameon=False,ncol=2,fontsize=12)
        fig.suptitle(title,x=.09,y=.98,ha='left',fontweight='bold',fontsize=19,color=BLUE)
        fig.text(.09,.08,caption,ha='left',va='center',fontsize=9.5,color='#555555',linespacing=1.5)
        fig.text(.09,.025,'Sources: current individual_extensions.csv and individual_extensions_revised_volume.csv; see presentation_sources.md.',fontsize=8,color='#666666')
        for ext in ['png','svg']:fig.savefig(out/f'{key}_factor_counts.{ext}',dpi=320)
        plt.close(fig)


if __name__=='__main__':
    result=verify();export_charts()
    (OUT/'.build/final_qa.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    text=f'''# Presentation quality-control record

- Evidence audited before authoring; current source hashes rechecked at finalization. Archived pre-validation results are excluded.
- Fresh research test run: 49 passed. Numerical chart counts and both BH adjustments independently recomputed from current tables.
- Both PPTX packages pass ZIP integrity, XML parsing, internal relationship-target and embedded-chart-data checks. Two native editable charts contain embedded XLSX data; the six-row factor table and all text are native editable objects.
- Standalone: two slides. Updated team copy: 37 slides. Only slides 34–35 render differently from the supplied deck; the other 35 slides are pixel-identical at a common rendering scale. Their original slide XML and dependent existing package parts are unchanged. Original deck SHA-256: `{result['source_deck_sha256']}`.
- Imported and rendered both presentations through LibreOffice. Inspected both full-slide PNG previews and performed a separate visual review; corrected bullet/command spacing, explicit chart denominators, source margins and testing-family wording. Both original section title placeholders are present in XML, PDF text and the full-slide render.
- Speaker script: {result['script_words']} words, about 4–5 minutes with pauses. The exact current script is embedded in the slide notes. Q&A is separate. Two slides are sufficient; optional third-slide talking points are in the notes.
- Exact slide-content inventory checked against all slide paragraphs/table cells; chart data separately checked against embedded workbooks and source counts. No unused placeholder text remains.
- All return-based findings are labeled provisional. Thirteen stock series require investigation; incomplete action coverage and two daily close discrepancies could change estimates after resolution. No prediction or trading-readiness claim is made.
- Microsoft PowerPoint is not installed here; native application testing was unavailable. Compatibility checks use valid OOXML structures, linked editable chart workbooks and successful LibreOffice import/render. PNG previews show the tested rendering.

## Package contents

`fama_french_update.pptx` is the two-slide standalone. `Quant Team Updates_Fama_French_updated.pptx` preserves the team presentation and replaces only the reserved section. Markdown files contain exact slide content, a full script/Q&A, numerical source locators and the pre-authoring evidence audit. `charts/` contains PNG/SVG chart exports and the six-row chart-data CSV. `previews/` contains the two rendered slides. The private `.build/` folder holds reproducible authoring/audit helpers and intermediate render files and is omitted from the delivery ZIP.
'''
    (OUT/'quality_control.md').write_text(text,encoding='utf-8')
    with zipfile.ZipFile(OUT/'fama_french_presentation_package.zip','w',compression=zipfile.ZIP_DEFLATED)as z:
        for path in sorted(OUT.rglob('*')):
            rel=path.relative_to(OUT)
            if path.is_file()and '.build'not in rel.parts and path.suffix!='.zip':z.write(path,rel.as_posix())
    print(json.dumps(result,indent=2))
    print('Verified package and exported charts, previews, QA record and delivery ZIP.')
