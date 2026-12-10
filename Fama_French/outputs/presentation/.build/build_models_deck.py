"""Two editable visual slides: model matrix/test workflow and full R-squared heatmap."""
from pathlib import Path
import json,hashlib,zipfile,shutil
from copy import deepcopy
import pandas as pd
import yaml
from lxml import etree as E
import build_deck as b

ROOT=b.ROOT;OUT=b.OUT;NS=b.NS
def blend(v):
    a=(244,247,251);z=(31,58,95)
    return ''.join(f'{round(x+(y-x)*v):02X}' for x,y in zip(a,z))

def ink_for(fill):
    rgb=[int(fill[i:i+2],16)/255 for i in [0,2,4]]
    linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    lum=sum(v*w for v,w in zip(linear,[.2126,.7152,.0722]))
    return 'FFFFFF'if lum<.179 else '000000'

def table(tree,sid,name,x,y,widths,rows,heights,style):
    gd=b.frame(tree,sid,name,x,y,sum(widths),sum(heights));gd.set('uri','http://schemas.openxmlformats.org/drawingml/2006/table')
    t=b.child(gd,'a','tbl');b.child(t,'a','tblPr')
    grid=b.child(t,'a','tblGrid')
    for width in widths:b.child(grid,'a','gridCol',{'w':b.inch(width)})
    for i,row in enumerate(rows):
        tr=b.child(t,'a','tr',{'h':b.inch(heights[i])})
        for j,value in enumerate(row):
            fill,ink,bold,size=style(i,j,value)
            tc=b.child(tr,'a','tc');tx=b.child(tc,'a','txBody');b.child(tx,'a','bodyPr',{'lIns':'0','rIns':'0','tIns':'0','bIns':'0'});b.child(tx,'a','lstStyle')
            tx.append(b.paragraph(str(value),size,ink,bold,align='l' if j==0 else 'ctr'))
            cp=b.child(tc,'a','tcPr',{'marL':'40000','marR':'25000','marT':'0','marB':'0','anchor':'ctr'})
            for edge in ['lnL','lnR','lnT','lnB']:
                ln=b.child(cp,'a',edge,{'w':'5000'});b.color(ln,'FFFFFF')
            b.color(cp,fill)


def main():
    archive=ROOT/'outputs/archive/before_models_R2_slides'
    if not archive.exists():shutil.copytree(OUT,archive,ignore=shutil.ignore_patterns('.build'))
    config=yaml.safe_load((ROOT/'config.yaml').read_text())
    r2=pd.read_csv(ROOT/'outputs/tables/primary_r2.csv',index_col=0)
    results=pd.read_csv(ROOT/'outputs/tables/regression_results.csv')
    current=results[(results.return_type=='total_return')&(results['sample']=='common_primary')]
    assert len(current)==150 and current.n.eq(71).all()
    assert current.start.eq('2020-02').all() and current.end.eq('2025-12').all()
    for stock in r2.index:
        for model in r2.columns:
            assert abs(current.loc[(current.stock==stock)&(current.model==model),'r2'].iloc[0]-r2.loc[stock,model])<1e-10
    r2.to_csv(OUT/'charts/model_r2_heatmap_data.csv')
    means=r2.mean();means.rename('mean_stock_r2').to_csv(OUT/'charts/model_r2_means.csv')
    models=[['Model','FF5','MOM','BAB','QMJ','LIQ','VOL']]
    for model,cols in config['models'].items():
        models.append([model,'●']+['●' if factor in cols else '—' for factor in ['MOM','BAB','QMJ','LIQ']]+[
            'LOO' if model=='M10' else ('Original' if 'VOL'in cols else '—')])
    pd.DataFrame(models[1:],columns=models[0]).to_csv(OUT/'charts/model_specification_matrix.csv',index=False)
    with zipfile.ZipFile(ROOT/'Quant Team Updates.pptx')as z:original={n:z.read(n)for n in z.namelist()}
    package=deepcopy(original)
    for number in [34,35]:
        path=f'ppt/slides/slide{number}.xml';s=E.fromstring(package[path]);tree=s.find('p:cSld/p:spTree',NS)
        for sp in list(tree):
            if sp.tag=='{'+NS['p']+'}sp':
                ph=sp.find('p:nvSpPr/p:nvPr/p:ph',NS)
                if ph is None or ph.get('type')!='title':tree.remove(sp)
        if number==34:
            b.textbox(tree,701,'Topic',.45,1.12,9.1,.32,'Model specifications and test design',18,b.BLUE,True)
            def style(i,j,v):
                if i==0:return b.BLUE,'FFFFFF',True,10.3
                if j==0:return 'EDF1F6',b.BLUE,True,11
                if v=='●':return ('1F3A5F','FFFFFF',False,10.5) if j==1 else ('DBE5F0',b.BLUE,False,10.5)
                if v in ['Original','LOO']:return 'DBE5F0',b.BLUE,True,9.8
                return 'FFFFFF','B6BEC8',False,10
            table(tree,710,'Editable model specification matrix',.45,2.04,[.62,.68,.9,.9,.9,.9,1.02],models,[.30]+[.265]*10,style)
            b.textbox(tree,711,'Matrix key',.45,5.04,5.92,.20,'● included   |   LOO = target stock excluded before portfolio ranking',9.2,b.MUTED)
            b.textbox(tree,712,'Workflow heading',6.70,1.63,2.85,.27,'How each model was tested',14,b.INK,True)
            steps=[('1  Align the data','71 months × 15 stocks'),('2  Fit OLS with an intercept','Stock total return minus RF'),
                   ('3  Compare explanatory fit','R² and adjusted R² versus FF5'),('4  Test added-factor significance','Nested F; HAC Wald; BH/BY')]
            for i,(title,detail)in enumerate(steps):
                y=2.04+i*.79
                b.textbox(tree,720+i*3,'Workflow stage',6.70,y,2.85,.22,title,11.4,b.BLUE,True)
                b.textbox(tree,721+i*3,'Workflow detail',6.70,y+.27,2.85,.20,detail,10.6)
                if i<3:b.textbox(tree,722+i*3,'Workflow arrow',7.97,y+.52,.25,.20,'↓',12,b.MUTED)
            b.textbox(tree,740,'Baseline definition',.45,5.37,9.1,.16,'FF5 = market, size, value, profitability and investment. Same dates for every model: Feb 2020–Dec 2025.',8.3,b.MUTED)
        else:
            b.textbox(tree,801,'Topic',.45,1.12,9.1,.32,'R² across stocks and models',18,b.BLUE,True)
            b.textbox(tree,802,'Heatmap key',.45,1.63,9.1,.22,'Darker cells = more return variation explained in sample. Values are R², from 0 to 1.',11.2)
            rows=[['Stock']+list(r2.columns)]+[[stock]+[f'{v:.2f}'for v in r2.loc[stock]]for stock in r2.index]
            rows.append(['Mean']+[f'{v:.2f}'for v in means])
            def style(i,j,v):
                if i==0:return b.BLUE,'FFFFFF',True,10.1
                if j==0:return 'EDF1F6',b.BLUE,True,10.0
                if i==len(rows)-1:return 'EDF1F6',b.BLUE,True,10.0
                raw=means.iloc[j-1]if i==len(rows)-1 else r2.iloc[i-1,j-1]
                fill=blend(raw)
                return fill,ink_for(fill),False,10.0
            table(tree,810,'Editable R-squared heatmap',.45,1.98,[.80]+[.83]*10,rows,[.25]+[.192]*15+[.25],style)
            b.textbox(tree,820,'Source note',.45,5.37,9.1,.16,'Source: current total-return/common-sample regressions, N = 71 per cell. Mean = equally weighted average across 15 stock regressions.',8.1,b.MUTED)
        package[path]=b.xml(s)
    script=(OUT/'speaker_notes.md').read_text(encoding='utf-8')
    for slide,index in [(34,1),(35,2)]:
        body=script.split(f'## Slide {index} script\n\n')[1].split('\n## ')[0]
        package[f'ppt/notesSlides/notesSlide{slide}.xml']=b.notes_with_script(package[f'ppt/notesSlides/notesSlide{slide}.xml'],body+'\nSources: config.yaml; src/regression.py; src/volume_factor.py; outputs/tables/primary_r2.csv; presentation_sources.md.')
    full=OUT/'Quant Team Updates_Fama_French_updated.pptx';b.save(package,full)
    changed={n for n in original if original[n]!=package[n]}
    assert changed=={'ppt/slides/slide34.xml','ppt/slides/slide35.xml','ppt/notesSlides/notesSlide34.xml','ppt/notesSlides/notesSlide35.xml'}
    small=deepcopy(package);p=E.fromstring(small['ppt/presentation.xml']);lst=p.find('p:sldIdLst',NS)
    ids={lst[i].get('{'+NS['r']+'}id')for i in [33,34]}
    for x in list(lst):
        if x.get('{'+NS['r']+'}id')not in ids:lst.remove(x)
    ext=p.find('p:extLst',NS)
    if ext is not None:p.remove(ext)
    small['ppt/presentation.xml']=b.xml(p);rels=E.fromstring(small['ppt/_rels/presentation.xml.rels'])
    for x in list(rels):
        if x.get('Type').endswith('/slide')and x.get('Id')not in ids:rels.remove(x)
    small['ppt/_rels/presentation.xml.rels']=b.xml(rels)
    if 'docProps/app.xml'in small:
        app=E.fromstring(small['docProps/app.xml'])
        for x in app.iter():
            if E.QName(x).localname in ['Slides','Notes']:x.text='2'
        for x in list(app):
            if E.QName(x).localname in ['HeadingPairs','TitlesOfParts']:app.remove(x)
        small['docProps/app.xml']=b.xml(app)
    small=b.prune(small);b.save(small,OUT/'fama_french_update.pptx')
    lines=['# Exact slide content','','## Slide 1 / team slide 34','']
    for slide in [34,35]:
        if slide==35:lines+=['','## Slide 2 / team slide 35','']
        s=E.fromstring(package[f'ppt/slides/slide{slide}.xml'])
        for sp in s.findall('.//p:sp',NS):
            texts=[''.join(x.xpath('.//a:t/text()',namespaces=NS))for x in sp.findall('.//a:p',NS)]
            lines.extend(t for t in texts if t)
        lines+=['',pd.DataFrame(models[1:],columns=models[0]).to_markdown(index=False)if slide==34 else pd.DataFrame(rows[1:],columns=rows[0]).to_markdown(index=False),'']
    (OUT/'slide_content.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    hashes={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()for name in ['outputs/tables/primary_r2.csv','outputs/tables/regression_results.csv','config.yaml','Quant Team Updates.pptx']}
    (OUT/'.build/models_build_receipt.json').write_text(json.dumps(dict(changed_parts=sorted(changed),means=means.to_dict(),hashes=hashes),indent=2),encoding='utf-8')
    print('Created two editable visual slides; R² cells verified against all 150 current common-sample regressions.')

if __name__=='__main__':main()
