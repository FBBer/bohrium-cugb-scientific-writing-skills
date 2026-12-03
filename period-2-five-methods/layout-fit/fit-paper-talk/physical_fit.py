"""Fit an editable figure to a physical box or reflow only nominated native slide text frames."""
from io import BytesIO
import math,re,zipfile
from pathlib import Path
from lxml import etree
from PIL import ImageFont
from casework import write
from fonts import choose
SVG='http://www.w3.org/2000/svg'
def finite(seq):return all(type(v) in (int,float) and math.isfinite(v) for v in seq)
def fit_svg(path,spec):
    doc=etree.parse(str(path),etree.XMLParser(resolve_entities=False,no_network=True));inner=doc.getroot()
    v=[float(s) for s in re.split(r'[\s,]+',inner.get('viewBox','').strip()) if s]
    if len(v)!=4 or min(v[2:])<=0:raise ValueError('Supply an SVG with a positive original viewBox.')
    w,h=spec['size_mm'];m=spec.get('margin_mm',3)
    if not finite([w,h,m]) or m<0 or min(w,h)<=2*m:raise ValueError('Physical margins leave no content area.')
    scale=min((w-2*m)/v[2],(h-2*m)/v[3]);dw,dh=v[2]*scale,v[3]*scale
    outer=etree.Element('{'+SVG+'}svg',nsmap={None:SVG},attrib={'width':f'{w:g}mm','height':f'{h:g}mm','viewBox':f'0 0 {w:g} {h:g}'})
    etree.SubElement(outer,'{'+SVG+'}rect',attrib={'x':'0','y':'0','width':str(w),'height':str(h),'fill':spec.get('paper','#ffffff')})
    inner.set('x',str((w-dw)/2));inner.set('y',str((h-dh)/2));inner.set('width',str(dw));inner.set('height',str(dh));inner.set('preserveAspectRatio','xMidYMid meet');outer.append(inner)
    path.write_bytes(etree.tostring(outer,encoding='utf-8',xml_declaration=True))
    return {'canvas_mm':[w,h],'margin_mm':m,'placed_mm':[(w-dw)/2,(h-dh)/2,dw,dh],'source_viewBox':v,'aspect_error':abs(dw/dh-v[2]/v[3])}
def measure(lines,face,size,width):
    f=ImageFont.truetype(face,max(1,round(size*4))) if face else ImageFont.load_default(size=max(1,round(size*4)))
    count=0
    for line in lines:
        rest=''
        for word in re.findall(r'[A-Za-z0-9_./%+-]+|\s+|.',line):
            if rest and f.getlength(rest+word)>width*4:count+=1;rest=''
            if f.getlength(word)>width*4:
                for ch in word:
                    if rest and f.getlength(rest+ch)>width*4:count+=1;rest=''
                    rest+=ch
            else:rest+=word if rest else word.lstrip()
        count+=1
    return count
def fit_deck(path,requests):
    from pptx import Presentation
    from pptx.util import Pt
    deck=Presentation(path);replacements={};records=[];touched=set()
    for req in requests:
        pg=req['page']
        if type(pg)!=int or not 1<=pg<=len(deck.slides):raise ValueError('Slide number is outside the original deck.')
        slide=deck.slides[pg-1]
        hits=[s for s in slide.shapes if s.has_text_frame and (s.shape_id==req.get('id') or s.name==req.get('name'))]
        if len(hits)!=1:raise ValueError('Select one original text frame by page and ID or name.')
        shape=hits[0];text=shape.text
        if (pg,shape.shape_id) in touched:raise ValueError('Text frame selected more than once.')
        touched.add((pg,shape.shape_id))
        if 'expect' in req and text!=req['expect']:raise ValueError('The selected frame no longer has the expected text.')
        box=req.get('box')
        if box:
            x,y,w,h=box
            if not finite(box) or min(x,y)<0 or min(w,h)<=0 or max(x+w,y+h)>1.000001:raise ValueError('Frame must lie within the canvas.')
            shape.left=int(x*deck.slide_width);shape.top=int(y*deck.slide_height);shape.width=int(w*deck.slide_width);shape.height=int(h*deck.slide_height)
        tf=shape.text_frame;paras=list(tf.paragraphs);width=(shape.width-tf.margin_left-tf.margin_right)/12700
        height=(shape.height-tf.margin_top-tf.margin_bottom)/12700
        if min(width,height)<=0:raise ValueError('Text frame has no usable area.')
        runs=[r for p in paras for r in p.runs]
        sizes=[r.font.size.pt for r in runs if r.font.size]
        desired=float(req.get('preferred_pt',max(sizes or [30])));low=float(req.get('minimum_pt',12))
        if not finite([low,desired]) or not 3<=low<=desired<=200:raise ValueError('Set a valid point-size range.')
        family,file=choose(req.get('font'));factor=float(req.get('line_height',1.30))
        if not 1<=factor<=2.5:raise ValueError('Line height must be between 1 and 2.5.')
        size=desired;lines=text.split('\n');count=measure(lines,file,size,width)
        while size>low and count*size*factor>height:
            size=max(low,size-.5);count=measure(lines,file,size,width)
        fits=count*size*factor<=height+.1
        if not fits:raise ValueError(f'P{pg} / {shape.name}: text exceeds the available area at the minimum size.')
        refs=[r.font.size.pt if r.font.size else None for r in runs]
        original_max=max((z for z in refs if z),default=desired);tf.word_wrap=True
        for para in paras:para.font.size=Pt(size)
        for r,old in zip(runs,refs):
            r.font.size=Pt(size*old/original_max if old else size)
        part=str(slide.part.partname).lstrip('/');replacements[part]=slide.part.blob
        records.append({'slide':pg,'id':shape.shape_id,'name':shape.name,'text':text,'font_used_for_measurement':family,
                        'size_pt':size,'lines_estimated':count,'width_pt':round(width,2),'height_pt':round(height,2),'fit_at_minimum':fits})
    if replacements:
        buf=BytesIO()
        with zipfile.ZipFile(path) as src,zipfile.ZipFile(buf,'w') as dst:
            for member in src.infolist():dst.writestr(member,replacements.get(member.filename,src.read(member)))
        path.write_bytes(buf.getvalue())
    return records

def apply(root,work,stage,plan,product):
    spec=plan.get('layout_fit')
    if not spec:return False
    target=stage/product['editable'];clone=bool(spec.get('copy',False));destination=stage if plan.get('deliver_fit') else work
    if clone:
        import shutil
        copied=destination/('fitted-copy'+target.suffix);shutil.copyfile(target,copied);target=copied
    rec={'editable':target.name,'copy':clone}
    if target.suffix=='.svg':rec['figure']=fit_svg(target,spec);changed=True
    else:rec['slides']=fit_deck(target,spec.get('frames',[]));changed=bool(rec['slides'])
    if clone:
        import tempfile,shutil
        from exporting import export
        with tempfile.TemporaryDirectory() as td:
            tmp=Path(td);shutil.copyfile(target,tmp/target.name)
            view=export(tmp,target.name,{'dpi':150})
            shutil.copyfile(tmp/view['pdf'],destination/'fitted-copy.pdf')
        rec['proof']='fitted-copy.pdf'
    write(work/'layout-fit.json',rec);return changed and not clone

def check(work,stage,plan,product,rendered):
    spec=plan.get('layout_fit')
    if not spec or not rendered:return []
    import fitz
    from casework import read
    rec=read(work/'layout-fit.json');issues=[]
    pdf=(stage if plan.get('deliver_fit') else work)/rec['proof'] if rec.get('copy') else stage/rendered['pdf']
    with fitz.open(pdf) as doc:
        if 'figure' in rec:
            size=[v*25.4/72 for v in (doc[0].rect.width,doc[0].rect.height)];rec['reopened_mm']=size
            if max(abs(a-b) for a,b in zip(size,rec['figure']['canvas_mm']))>.45:issues.append('Actual PDF physical size differs from the selected canvas.')
        else:
            norm=lambda s:''.join(s.split()).casefold()
            for r in rec['slides']:
                txt=norm(doc[r['slide']-1].get_text())
                r['visible_text_reopened']=norm(r['text']) in txt
                if not r['visible_text_reopened']:issues.append(f'P{r["slide"]}: rendered text does not contain the whole selected frame.')
    write((stage if plan.get('deliver_fit') else work)/'layout-fit.json',rec)
    return issues
