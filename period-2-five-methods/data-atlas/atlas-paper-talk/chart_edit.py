"""Apply checked cell-level edits to native chart caches and their embedded workbooks."""
from io import BytesIO
from math import isclose,isfinite
from pptx import Presentation
from openpyxl import load_workbook
from openpyxl.utils.cell import range_to_tuple
from evidence import inside,digest
from casework import read,write
from office_edit import edit_deck,loadzip,savezip,xml,dump,tag,relpart,absolute,R
C='http://schemas.openxmlformats.org/drawingml/2006/chart'
NS={'c':C}
def points(node):
    return {int(pt.get('idx')):pt.find(tag(C,'v')) for pt in node.findall('.//c:pt',NS)}
def unique(items,label):
    if len(items)!=1:raise ValueError(f'{label} matched {len(items)} original items. Select exactly one.')
    return items[0]
def number(v):
    if isinstance(v,bool) or v is None:raise ValueError('Select a numeric cached and embedded value.')
    n=float(v)
    if not isfinite(n):raise ValueError('The observed and replacement values must be finite.')
    return n
def same(x,y):return isclose(number(x),number(y),rel_tol=1e-12,abs_tol=1e-12)
def patch(items, prs, e):
    page=e['slide']
    if type(page) is not int or not 1<=page<=len(prs.slides):raise ValueError('Unknown original slide number.')
    slide=prs.slides[page-1]
    shape=unique([s for s in slide.shapes if s.has_chart and (s.name==e.get('name') or s.shape_id==e.get('shape_id'))],'chart object')
    part=str(shape.chart.part.partname).lstrip('/');doc=xml(items[part])
    def name(ser):return ''.join(ser.xpath('./c:tx//c:v/text()',namespaces=NS))
    ser=unique([s for s in doc.findall('.//c:ser',NS) if name(s)==str(e['series'])],'series')
    cat=ser.find('c:cat',NS)
    vals=ser.find('c:val',NS)
    if cat is None or vals is None:raise ValueError('Select an editable native category chart.')
    idx=unique([n for n,v in points(cat).items() if v is not None and v.text==str(e['category'])],'category')
    pt=points(vals).get(idx)
    if pt is None or not same(pt.text,e['expect']):raise ValueError('Original cached value differs from the requested precondition.')
    valnum=number(e['value']);formula=vals.findtext('c:numRef/c:f',namespaces=NS)
    if not formula:raise ValueError('The numeric cache has no workbook range.')
    sheet,(x0,y0,x1,y1)=range_to_tuple(formula)
    if x0==x1 and idx<=y1-y0:x,y=x0,y0+idx
    elif y0==y1 and idx<=x1-x0:x,y=x0+idx,y0
    else:raise ValueError('Values need one contiguous row or column of cells.')
    ext=doc.find('c:externalData',NS)
    if ext is None:raise ValueError('No embedded workbook.')
    rel=unique([r for r in xml(items[relpart(part)]) if r.get('Id')==ext.get(tag(R,'id'))],'embedded workbook relationship')
    if rel.get('TargetMode')=='External':raise ValueError('External workbook must be edited at its named source.')
    workbook=absolute(part,rel.get('Target'))
    wb=load_workbook(BytesIO(items[workbook]));cell=wb[sheet].cell(row=y,column=x)
    if cell.data_type=='f' or not same(cell.value,e.get('expect_workbook',e['expect'])):raise ValueError('Original workbook cell differs or is a formula.')
    coord=cell.coordinate;was=cell.value;cell.value=valnum
    buf=BytesIO();wb.save(buf);wb.close();items[workbook]=buf.getvalue()
    old_cache=pt.text;pt.text=format(valnum,'.15g');items[part]=dump(doc)
    return {'slide':page,'object':shape.name,'shape_id':shape.shape_id,'series':e['series'],'category':e['category'],'chart_part':part,
            'workbook_part':workbook,'cell':sheet+'!'+coord,'signed_bar':ser.getparent().tag==tag(C,'barChart') and min(number(old_cache),valnum)<0,'old_cache':old_cache,'old_workbook':was,'new':valnum,'sources':e.get('sources',[])}
def build(p,root,out,mode):
    path=inside(root,p['starting_deck']); prs=Presentation(path);original=loadzip(path);log={}
    if p.get('edits'):
        edit_deck(p,root,out);items=loadzip(out/'presentation.pptx');log=read(out/'edit-log.json')
    else:items=original.copy()
    changes=[patch(items,prs,e) for e in p['chart_edits']]
    if not changes:raise ValueError('No native chart edit was supplied.')
    changed=sorted(k for k in items if items[k]!=original.get(k))
    savezip(items,out/'presentation.pptx')
    log.update(original=p['starting_deck'],sha256=digest(path),chart_changes=changes,changed_parts=changed,unchanged_parts=sum(items[k]==original[k] for k in original))
    write(out/'edit-log.json',log)
    return {'editable':'presentation.pptx','pages':len(prs.slides),'changed_parts':len(changed),'native_cells':len(changes),'preview_via_odp':any(e['signed_bar'] for e in changes)}
