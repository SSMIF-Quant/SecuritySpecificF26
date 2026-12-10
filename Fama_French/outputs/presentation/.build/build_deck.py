"""Template-preserving OOXML authoring with native editable charts and tables.

The bundled artifact authoring package is unavailable in this Windows runtime.
Use the existing template's package, masters/layouts and title placeholders.
Only the two reserved slides, their notes and newly added chart parts change.
"""
from pathlib import Path
from copy import deepcopy
import io,json,posixpath,zipfile,hashlib,re
from lxml import etree as E
from openpyxl import Workbook

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/presentation'
BUILD=OUT/'.build'
NS={'p':'http://schemas.openxmlformats.org/presentationml/2006/main',
    'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
    'c':'http://schemas.openxmlformats.org/drawingml/2006/chart',
    'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'rel':'http://schemas.openxmlformats.org/package/2006/relationships',
    'ct':'http://schemas.openxmlformats.org/package/2006/content-types'}
EMU=914400
BLUE='1F3A5F';INK='111111';GRAY='AEB8C5';TEXT='333333';MUTED='666666';CAUTION='8B3E11'


def el(prefix,name,attrib=None,text=None):
    e=E.Element('{'+NS[prefix]+'}'+name,attrib or {})
    if text is not None:e.text=str(text)
    return e
def child(parent,prefix,name,attrib=None,text=None):
    e=el(prefix,name,attrib,text);parent.append(e);return e
def xml(e):return E.tostring(e,xml_declaration=True,encoding='UTF-8',standalone=True)
def inch(x):return str(round(x*EMU))
def color(parent,value):child(child(parent,'a','solidFill'),'a','srgbClr',{'val':value})


def paragraph(text,size=13,color_value=TEXT,bold=False,bullet=False,align='l',space_after=0):
    p=el('a','p');pr=child(p,'a','pPr',{'algn':align,'marL':'171450' if bullet else '0','indent':'-142875' if bullet else '0'})
    child(child(pr,'a','lnSpc'),'a','spcPct',{'val':'112000'})
    child(child(pr,'a','spcAft'),'a','spcPts',{'val':str(round(space_after*100))})
    child(pr,'a','buChar',{'char':'•'}) if bullet else child(pr,'a','buNone')
    r=child(p,'a','r');rp=child(r,'a','rPr',{'lang':'en-US','sz':str(round(size*100)),'b':'1' if bold else '0'})
    color(rp,color_value);child(rp,'a','latin',{'typeface':'Arial'});child(r,'a','t',text=text)
    child(p,'a','endParaRPr',{'lang':'en-US','sz':str(round(size*100))})
    return p


def textbox(tree,sid,name,x,y,w,h,text,size=13,color_value=TEXT,bold=False,bullet=False,space_after=0):
    sp=child(tree,'p','sp');nv=child(sp,'p','nvSpPr');child(nv,'p','cNvPr',{'id':str(sid),'name':name})
    child(nv,'p','cNvSpPr',{'txBox':'1'});child(nv,'p','nvPr')
    pr=child(sp,'p','spPr');xf=child(pr,'a','xfrm');child(xf,'a','off',{'x':inch(x),'y':inch(y)});child(xf,'a','ext',{'cx':inch(w),'cy':inch(h)})
    child(child(pr,'a','prstGeom',{'prst':'rect'}),'a','avLst');child(pr,'a','noFill');child(child(pr,'a','ln'),'a','noFill')
    tx=child(sp,'p','txBody');child(child(tx,'a','bodyPr',{'wrap':'square','lIns':'0','rIns':'0','tIns':'0','bIns':'0','anchor':'t'}),'a','noAutofit');child(tx,'a','lstStyle')
    for line in text.split('\n'):tx.append(paragraph(line,size,color_value,bold,bullet,space_after=space_after))
    return sp


def frame(tree,sid,name,x,y,w,h):
    gf=child(tree,'p','graphicFrame');nv=child(gf,'p','nvGraphicFramePr');child(nv,'p','cNvPr',{'id':str(sid),'name':name});child(nv,'p','cNvGraphicFramePr');child(nv,'p','nvPr')
    xf=child(gf,'p','xfrm');child(xf,'a','off',{'x':inch(x),'y':inch(y)});child(xf,'a','ext',{'cx':inch(w),'cy':inch(h)})
    return child(child(gf,'a','graphic'),'a','graphicData')


def factor_table(tree):
    gd=frame(tree,511,'Factor definitions',.45,2.57,5.48,1.95);gd.set('uri','http://schemas.openxmlformats.org/drawingml/2006/table')
    table=child(gd,'a','tbl');child(table,'a','tblPr',{'firstRow':'1','bandRow':'0'})
    grid=child(table,'a','tblGrid');child(grid,'a','gridCol',{'w':inch(.83)});child(grid,'a','gridCol',{'w':inch(4.65)})
    rows=[('Addition','Candidate information'),('MOM','Recent return persistence'),('BAB','Low-beta effect'),
          ('QMJ','Broader quality characteristics'),('LIQ','Published liquidity-risk return spread'),('VOL','Custom dollar-volume return spread')]
    for i,values in enumerate(rows):
        row=child(table,'a','tr',{'h':inch(.325)})
        for j,value in enumerate(values):
            tc=child(row,'a','tc');tx=child(tc,'a','txBody');child(tx,'a','bodyPr',{'lIns':'0','rIns':'0','tIns':'0','bIns':'0'});child(tx,'a','lstStyle')
            tx.append(paragraph(value,12.3,BLUE if j==0 else TEXT,i==0 or j==0))
            cp=child(tc,'a','tcPr',{'marL':'68580','marR':'34290','marT':'40000','marB':'0','anchor':'ctr'})
            for edge in ['lnL','lnR','lnT','lnB']:
                ln=child(cp,'a',edge,{'w':'6350'});child(ln,'a','noFill')
            color(cp,'F0F2F5' if i==0 else 'FFFFFF')
    return rows


def txpr(size=11,bold=False):
    tx=el('c','txPr');child(tx,'a','bodyPr');child(tx,'a','lstStyle')
    p=child(tx,'a','p');pr=child(p,'a','pPr');rp=child(pr,'a','defRPr',{'sz':str(round(size*100)),'b':'1' if bold else '0'})
    color(rp,TEXT);child(rp,'a','latin',{'typeface':'Arial'});child(p,'a','endParaRPr',{'lang':'en-US'})
    return tx


def string_ref(parent,formula,values):
    ref=child(parent,'c','strRef');child(ref,'c','f',text=formula);cache=child(ref,'c','strCache');child(cache,'c','ptCount',{'val':str(len(values))})
    for i,value in enumerate(values):child(child(cache,'c','pt',{'idx':str(i)}),'c','v',text=value)
def number_ref(parent,formula,values):
    ref=child(parent,'c','numRef');child(ref,'c','f',text=formula);cache=child(ref,'c','numCache');child(cache,'c','formatCode',text='0');child(cache,'c','ptCount',{'val':str(len(values))})
    for i,value in enumerate(values):child(child(cache,'c','pt',{'idx':str(i)}),'c','v',text=value)


def chart(categories,fit,significant,index):
    root=el('c','chartSpace');child(root,'c','date1904',{'val':'0'});child(root,'c','lang',{'val':'en-US'});child(root,'c','roundedCorners',{'val':'0'})
    c=child(root,'c','chart');child(c,'c','autoTitleDeleted',{'val':'1'});plot=child(c,'c','plotArea');child(plot,'c','layout')
    bars=child(plot,'c','barChart');child(bars,'c','barDir',{'val':'col'});child(bars,'c','grouping',{'val':'clustered'});child(bars,'c','varyColors',{'val':'0'})
    names=['Higher adjusted R²','HAC + BH q < .05'];series=[fit,significant]
    for i,(name,values,fill) in enumerate(zip(names,series,[GRAY,BLUE])):
        ser=child(bars,'c','ser');child(ser,'c','idx',{'val':str(i)});child(ser,'c','order',{'val':str(i)})
        string_ref(child(ser,'c','tx'),f'Counts!${chr(66+i)}$1',[name])
        sp=child(ser,'c','spPr');color(sp,fill);child(child(sp,'a','ln'),'a','noFill');child(ser,'c','invertIfNegative',{'val':'0'})
        string_ref(child(ser,'c','cat'),f'Counts!$A$2:$A${len(categories)+1}',categories)
        number_ref(child(ser,'c','val'),f'Counts!${chr(66+i)}$2:${chr(66+i)}${len(categories)+1}',values)
    labels=child(bars,'c','dLbls');labels.append(txpr(11,True));child(labels,'c','dLblPos',{'val':'outEnd'})
    for key,value in [('showLegendKey','0'),('showVal','1'),('showCatName','0'),('showSerName','0'),('showPercent','0'),('showBubbleSize','0')]:child(labels,'c',key,{'val':value})
    child(bars,'c','gapWidth',{'val':'85'});child(bars,'c','overlap',{'val':'0'});ax1,ax2=str(900000+index*2),str(900001+index*2)
    child(bars,'c','axId',{'val':ax1});child(bars,'c','axId',{'val':ax2})
    cat=child(plot,'c','catAx');child(cat,'c','axId',{'val':ax1});child(child(cat,'c','scaling'),'c','orientation',{'val':'minMax'});child(cat,'c','delete',{'val':'0'});child(cat,'c','axPos',{'val':'b'})
    child(cat,'c','numFmt',{'formatCode':'General','sourceLinked':'0'});child(cat,'c','majorTickMark',{'val':'none'});child(cat,'c','minorTickMark',{'val':'none'});child(cat,'c','tickLblPos',{'val':'nextTo'})
    cat.append(txpr(11.3));child(cat,'c','crossAx',{'val':ax2});child(cat,'c','crosses',{'val':'autoZero'});child(cat,'c','auto',{'val':'1'});child(cat,'c','lblAlgn',{'val':'ctr'});child(cat,'c','lblOffset',{'val':'100'})
    val=child(plot,'c','valAx');child(val,'c','axId',{'val':ax2});scale=child(val,'c','scaling');child(scale,'c','orientation',{'val':'minMax'});child(scale,'c','max',{'val':'15'});child(scale,'c','min',{'val':'0'})
    child(val,'c','delete',{'val':'0'});child(val,'c','axPos',{'val':'l'})
    grid=child(val,'c','majorGridlines');ln=child(child(grid,'c','spPr'),'a','ln',{'w':'6350'});color(ln,'E0E4E9')
    child(val,'c','numFmt',{'formatCode':'0','sourceLinked':'0'});child(val,'c','majorTickMark',{'val':'none'});child(val,'c','minorTickMark',{'val':'none'});child(val,'c','tickLblPos',{'val':'nextTo'})
    val.append(txpr(10.5));child(val,'c','crossAx',{'val':ax1});child(val,'c','crosses',{'val':'autoZero'});child(val,'c','crossBetween',{'val':'between'});child(val,'c','majorUnit',{'val':'5'})
    legend=child(c,'c','legend');child(legend,'c','legendPos',{'val':'t'});child(legend,'c','layout');child(legend,'c','overlay',{'val':'0'});legend.append(txpr(9.6))
    child(c,'c','plotVisOnly',{'val':'1'});child(c,'c','dispBlanksAs',{'val':'gap'});child(c,'c','showDLblsOverMax',{'val':'0'})
    sp=child(root,'c','spPr');color(sp,'FFFFFF');child(child(sp,'a','ln'),'a','noFill');root.append(txpr(11))
    ext=child(root,'c','externalData',{'{'+NS['r']+'}id':'rId1'});child(ext,'c','autoUpdate',{'val':'0'})
    wb=Workbook();ws=wb.active;ws.title='Counts';ws.append(['Factor']+names)
    for row in zip(categories,fit,significant):ws.append(list(row))
    wb.properties.title='Current provisional factor extension counts';wb.properties.subject='75-test families; see presentation_sources.md';wb.properties.creator='SSMIF Fama-French subteam'
    buffer=io.BytesIO();wb.save(buffer)
    return xml(root),buffer.getvalue()


def notes_with_script(original,script):
    n=E.fromstring(original)
    matches=n.xpath('//p:sp[p:nvSpPr/p:nvPr/p:ph[@type="body"]]/p:txBody',namespaces=NS)
    tx=matches[0] if matches else None
    if tx is None:
        for sp in n.findall('.//p:sp',NS):
            ph=sp.find('p:nvSpPr/p:nvPr/p:ph',NS)
            if ph is not None and ph.get('type')=='body':tx=sp.find('p:txBody',NS);break
    for p in list(tx):
        if p.tag=='{'+NS['a']+'}p':tx.remove(p)
    for line in script.split('\n'):
        if line.strip():tx.append(paragraph(line,12))
    return xml(n)


def rel_target(owner,target):
    return target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join(posixpath.dirname(owner),target))


def main():
    audit=json.loads((BUILD/'audit.json').read_text())
    for name,digest in audit['source_hashes'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,f'Input changed after audit: {name}'
    source=ROOT/'Quant Team Updates.pptx'
    with zipfile.ZipFile(source)as z:package={i.filename:z.read(i.filename)for i in z.infolist()}
    original_package=deepcopy(package)
    for slide in [34,35]:
        p=f'ppt/slides/slide{slide}.xml';root=E.fromstring(package[p]);tree=root.find('p:cSld/p:spTree',NS)
        for sp in list(tree):
            if sp.tag=='{'+NS['p']+'}sp':
                ph=sp.find('p:nvSpPr/p:nvPr/p:ph',NS)
                if ph is None or ph.get('type')!='title':tree.remove(sp)
        if slide==34:
            textbox(tree,501,'Section topic',.45,1.12,9.05,.32,'Research expansion and Python implementation',18,BLUE,True)
            textbox(tree,502,'Research question',.45,1.60,5.5,.52,'Do additional equity factors explain stock returns beyond FF5?',14.4,INK,True)
            textbox(tree,503,'FF5 definition',.45,2.19,5.5,.28,'FF5: market, size, value, profitability and investment',12.6)
            factor_table(tree)
            textbox(tree,512,'Implementation heading',6.24,1.60,3.3,.31,'Reproducible Python pipeline',14.4,INK,True)
            textbox(tree,513,'Implementation details',6.24,2.02,3.3,1.19,
                'CVX expanded to 15 selected stocks\n10 models on identical 71 months\nAutomated checks, fits and charts',12.8,bullet=True,space_after=7)
            textbox(tree,514,'Run command',6.24,3.08,3.3,.29,'python main.py',13.2,BLUE,True)
            textbox(tree,515,'Replication heading',6.24,3.81,3.3,.28,'Original CVX FF5 reproduced',13.1,INK,True)
            textbox(tree,516,'Replication statistics',6.24,4.16,3.3,.47,'N = 71, R² = 0.579757\nAdjusted R² = 0.547431',12.0)
            textbox(tree,517,'Replication scope',6.24,4.67,3.3,.29,'Legacy price returns, not the current\ncash-reinvestment estimate',9.3,MUTED)
            textbox(tree,518,'Estimation method',.45,4.94,9.1,.22,'M9: original VOL; M10: leave-one-out VOL. Monthly excess returns; OLS/HAC/FDR.',11.2)
            textbox(tree,519,'Source note',.45,5.20,9.1,.24,'Feb 2020–Dec 2025. Current cash-reinvestment returns remain provisional.\nCached TUR uses fixed recent shares: hindsight risk; original inputs and rankings remain unverified.',8.4,MUTED)
        else:
            textbox(tree,601,'Section topic',.45,1.12,9.05,.32,'Preliminary cross-stock findings',18,BLUE,True)
            textbox(tree,602,'Published chart title',.45,1.63,5.2,.26,'Published factors (stocks out of 15)',14.4,INK,True)
            textbox(tree,603,'Volume chart title',5.98,1.63,3.6,.26,'VOL variants (stocks out of 15)',14.4,INK,True)
            for index,(x,w,categories,fit,sig) in enumerate([
                (.40,5.28,['MOM','BAB','QMJ','LIQ'],[6,11,5,5],[0,2,1,2]),
                (5.94,3.66,['Original','Leave-one-out'],[13,10],[11,4])],1):
                gd=frame(tree,610+index,f'Editable factor-count chart {index}',x,1.96,w,2.29)
                gd.set('uri',NS['c']);child(gd,'c','chart',{'{'+NS['r']+'}id':f'rIdFFChart{index}'})
                chartxml,workbook=chart(categories,fit,sig,index)
                package[f'ppt/charts/chartFF{index}.xml']=chartxml
                package[f'ppt/embeddings/fama_factor_counts_{index}.xlsx']=workbook
                r=el('rel','Relationships');child(r,'rel','Relationship',{'Id':'rId1','Type':NS['r']+'/package','Target':f'../embeddings/fama_factor_counts_{index}.xlsx'})
                package[f'ppt/charts/_rels/chartFF{index}.xml.rels']=xml(r)
            textbox(tree,620,'Interpretation',.45,4.31,9.1,.23,'BAB most often improves published-factor fit. Forecasting evidence remains weak.',12.0,INK)
            textbox(tree,621,'Provisional status',.45,4.64,9.1,.23,'PROVISIONAL: 13 stock series still require investigation. Final conclusions are blocked.',11.5,CAUTION,True)
            textbox(tree,622,'Next steps',.45,4.94,9.1,.23,'Next: recover TUR shares snapshot, test as-of shares and exclusions, and resolve stock-action gaps.',11.2)
            textbox(tree,623,'Testing families',.45,5.20,9.1,.18,'BH q < .05 across 75 tests. LOO VOL replaces 15 hypotheses in a revised 75-test family; BAB survivors: 2 → 1.',8.3,MUTED)
            textbox(tree,624,'Data and sample',.45,5.36,9.1,.16,'Sources: current extension and revised-volume tables. Same 71 months, Feb 2020–Dec 2025. Selected stocks, not the market.',8.1,MUTED)
            rpath=f'ppt/slides/_rels/slide{slide}.xml.rels';rels=E.fromstring(package[rpath])
            for index in [1,2]:child(rels,'rel','Relationship',{'Id':f'rIdFFChart{index}','Type':NS['r']+'/chart','Target':f'../charts/chartFF{index}.xml'})
            package[rpath]=xml(rels)
        package[p]=xml(root)
    script=(OUT/'speaker_notes.md').read_text(encoding='utf-8')
    sources=(OUT/'presentation_sources.md').read_text(encoding='utf-8')
    for slide,index in [(34,1),(35,2)]:
        body=script.split(f'## Slide {index} script\n\n')[1].split('\n## ')[0]
        source_note=('\n\nEvidence and methodology sources:\n'
            'outputs/tables/cvx_legacy_replication.csv, model M1 (legacy price-return checkpoint).\n'
            'outputs/tables/regression_results.csv, current total_return/common_primary (150 rows).\n'
            'outputs/tables/individual_extensions.csv (75 original-family tests).\n'
            'outputs/tables/individual_extensions_revised_volume.csv (75 revised-family tests).\n'
            'outputs/reports/data_quality_gate.json, final_conclusions_permitted=false.\n'
            'Full numerical row locators, formulas and snapshot hashes: presentation_sources.md.\n'
            'Factor definitions: Kenneth French Data Library, https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html; '
            'AQR BAB/QMJ official dataset definitions; Pastor-Stambaugh LIQ_V preamble.\n')
        path=f'ppt/notesSlides/notesSlide{slide}.xml';package[path]=notes_with_script(package[path],body+source_note)
    types=E.fromstring(package['[Content_Types].xml'])
    for index in [1,2]:child(types,'ct','Override',{'PartName':f'/ppt/charts/chartFF{index}.xml','ContentType':'application/vnd.openxmlformats-officedocument.drawingml.chart+xml'})
    if not any(e.get('Extension')=='xlsx' for e in types):child(types,'ct','Default',{'Extension':'xlsx','ContentType':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'})
    package['[Content_Types].xml']=xml(types)
    full=OUT/'Quant Team Updates_Fama_French_updated.pptx'
    save(package,full)
    expected={'[Content_Types].xml','ppt/slides/slide34.xml','ppt/slides/slide35.xml',
        'ppt/slides/_rels/slide35.xml.rels','ppt/notesSlides/notesSlide34.xml','ppt/notesSlides/notesSlide35.xml'}
    changed=[p for p,b in original_package.items()if package[p]!=b]
    assert set(changed)==expected,changed
    # Standalone: select only the reserved slides, then follow the actual relationship graph.
    standalone=deepcopy(package);pres=E.fromstring(standalone['ppt/presentation.xml']);sldlist=pres.find('p:sldIdLst',NS)
    keep_ids={sldlist[33].get('{'+NS['r']+'}id'),sldlist[34].get('{'+NS['r']+'}id')}
    for item in list(sldlist):
        if item.get('{'+NS['r']+'}id')not in keep_ids:sldlist.remove(item)
    ext=pres.find('p:extLst',NS)
    if ext is not None:pres.remove(ext)
    standalone['ppt/presentation.xml']=xml(pres)
    pr=E.fromstring(standalone['ppt/_rels/presentation.xml.rels'])
    for item in list(pr):
        if item.get('Type').endswith('/slide')and item.get('Id')not in keep_ids:pr.remove(item)
    standalone['ppt/_rels/presentation.xml.rels']=xml(pr)
    if 'docProps/app.xml'in standalone:
        app=E.fromstring(standalone['docProps/app.xml'])
        for e in app.iter():
            if E.QName(e).localname=='Slides':e.text='2'
            if E.QName(e).localname=='Notes':e.text='2'
        for e in list(app):
            if E.QName(e).localname in ['HeadingPairs','TitlesOfParts']:app.remove(e)
        standalone['docProps/app.xml']=xml(app)
    standalone=prune(standalone)
    save(standalone,OUT/'fama_french_update.pptx')
    receipt={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'changed_existing_parts':changed,'new_parts':sorted(set(package)-set(original_package)),
        'preserved_other_slides':35,'full_slide_count':37,'standalone_slide_count':2,
        'native_charts':2,'editable_table':1,'authoring':'template-preserving OOXML; original masters/layouts/themes retained'}
    (BUILD/'build_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('Created editable standalone and team-copy presentations; non-section parts preserved.')


def prune(package):
    seen=set();pending=['']
    while pending:
        part=pending.pop()
        if part in seen:continue
        seen.add(part)
        rel=posixpath.dirname(part)+'/_rels/'+posixpath.basename(part)+'.rels' if part else '_rels/.rels'
        rel=rel.lstrip('/')
        if rel not in package:continue
        seen.add(rel)
        for e in E.fromstring(package[rel]):
            if e.get('TargetMode')!='External':pending.append(rel_target(part,e.get('Target')))
    selected={p:b for p,b in package.items()if p in seen or p=='[Content_Types].xml'}
    types=E.fromstring(selected['[Content_Types].xml'])
    for item in list(types):
        if item.get('PartName')and item.get('PartName').lstrip('/')not in selected:types.remove(item)
    selected['[Content_Types].xml']=xml(types)
    return selected


def save(package,path):
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED)as z:
        for name,value in package.items():z.writestr(name,value)


if __name__=='__main__':main()
