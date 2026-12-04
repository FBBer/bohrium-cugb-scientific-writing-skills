"""Revise or remaster a real PowerPoint package while retaining its native scientific objects."""
from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZipFile,ZIP_DEFLATED
from decimal import Decimal
import posixpath as p
import re
from lxml import etree as X
from pptx import Presentation
from sources import write

P='http://schemas.openxmlformats.org/presentationml/2006/main'
D='http://schemas.openxmlformats.org/drawingml/2006/main'
C='http://schemas.openxmlformats.org/drawingml/2006/chart'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'

def q(ns,name):return '{'+ns+'}'+name
def parse(data):return X.fromstring(data,X.XMLParser(resolve_entities=False,no_network=True))
def xml(root):return X.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
def parts(path):
    with ZipFile(path) as f:return {n:f.read(n) for n in f.namelist() if not n.endswith('/')}
def package(items,target):
    with ZipFile(target,'w',compression=ZIP_DEFLATED) as z:
        for name,data in items.items():z.writestr(name,data)
def links(name):return p.join(p.dirname(name),'_rels',p.basename(name)+'.rels')
def target(part,name):
    value=p.normpath(name.lstrip('/') if name.startswith('/') else p.join(p.dirname(part),name))
    if value=='..' or value.startswith('../'):raise ValueError('A PowerPoint relation escaped the supplied package.')
    return value

def exact(values,expected,message):
    hits=[v for v in values if expected(v)]
    if len(hits)!=1:raise ValueError(message+f' Found {len(hits)}.')
    return hits[0]

def shapes(root):
    tree=root.find('.//'+q(P,'spTree'))
    if tree is None:raise ValueError('The supplied slide has no object tree.')
    for object in tree:
        for label in object:
            nv=label.find(q(P,'cNvPr'))
            if nv is not None:
                yield object,nv
                break

def shape_in(root,key):
    return exact(shapes(root),lambda a:a[1].get('id')==str(key) or a[1].get('name')==key,'Use a unique actual shape ID or name.')[0]

def replace_scope(container,old,new,index=None,occurrence=None):
    rows=[list(p.iter(q(D,'t'))) for p in container.iter(q(D,'p'))]
    if not old:raise ValueError('The original text is empty.')
    found=[]
    for k,items in enumerate(rows,1):
        if index is not None and k!=index:continue
        data=''.join(t.text or '' for t in items)
        starts=[m.start() for m in re.finditer(re.escape(old),data)]
        found.extend((k,pos,items) for pos in starts)
    if occurrence is not None:
        if index is None or type(occurrence) is not int or not 1<=occurrence<=len(found):raise ValueError('A selected occurrence needs its original paragraph number and a valid index.')
        hit=found[occurrence-1]
    else:hit=exact(found,lambda _:True,'The original span must be unique or explicitly positioned.')
    paragraph,start,runs=hit;last=start+len(old)
    if len(new)==len(old):
        cursor=0
        for el in runs:
            v=el.text or '';stop=cursor+len(v);a=max(cursor,start);b=min(stop,last)
            if a<b:el.text=v[:a-cursor]+new[a-start:b-start]+v[b-cursor:]
            cursor=stop
        return paragraph,start
    cursor=0;written=False
    for el in runs:
        v=el.text or '';stop=cursor+len(v);a=max(cursor,start);b=min(stop,last)
        if a<b:
            el.text=v[:a-cursor]+(new if not written else '')+v[b-cursor:]
            written=True
        cursor=stop
    return paragraph,start

def num(raw):
    try:n=Decimal(str(raw))
    except Exception as ex:raise ValueError('Native chart changes require numeric source and target cells.') from ex
    if not n.is_finite():raise ValueError('Chart values must be finite.')
    return n

def update_chart(data,slide,change):
    from openpyxl import load_workbook
    from openpyxl.utils.cell import range_boundaries,get_column_letter
    key=change['shape']
    s=exact(slide.shapes,lambda z:z.shape_id==key or z.name==key,'Select a unique editable chart.')
    if not s.has_chart:raise ValueError('The specified object is not an editable chart.')
    part=str(s.chart.part.partname).lstrip('/')
    doc=parse(data[part])
    series=exact(doc.iter(q(C,'ser')),lambda z:' '.join(z.xpath('./c:tx//c:v/text()',namespaces={'c':C}))==change['series'],'Select an actual chart series.')
    position=exact(series.xpath('./c:cat//c:pt',namespaces={'c':C}),lambda z:z.findtext(q(C,'v'))==str(change['category']),'Select an actual unique chart category.').get('idx')
    original=exact(series.xpath('./c:val//c:pt',namespaces={'c':C}),lambda z:z.get('idx')==position,'The cell is absent from the original chart cache.').find(q(C,'v'))
    expected=num(change['old']);new=num(change['new'])
    if num(original.text)!=expected:raise ValueError('The old value differs from its original chart cache.')
    formula=series.findtext(f'./{q(C,"val")}/{q(C,"numRef")}/{q(C,"f")}')
    sheet,bang,cells=(formula or '').rpartition('!')
    if not bang:raise ValueError('The original chart needs a writable embedded worksheet.')
    sheet=sheet.strip("'").replace("''","'")
    x,y,r,b=range_boundaries(cells.replace('$',''));i=int(position)
    if x==r and y+i<=b:cell=f'{get_column_letter(x)}{y+i}'
    elif y==b and x+i<=r:cell=f'{get_column_letter(x+i)}{y}'
    else:raise ValueError('Use an original single-row or single-column chart data range.')
    external=doc.find(q(C,'externalData'))
    if external is None:raise ValueError('The chart has no original embedded data link.')
    rid=external.get(q(R,'id'))
    rel=exact(parse(data[links(part)]),lambda node:node.get('Id')==rid,'The embedded workbook relation is absent.')
    if rel.get('TargetMode')=='External':raise ValueError('Provide a deck with internally embedded workbook data.')
    workbook=target(part,rel.get('Target'))
    obj=load_workbook(BytesIO(data[workbook]))
    try:
        dst=obj[sheet][cell]
        if dst.data_type=='f' or num(dst.value)!=expected:raise ValueError('The embedded workbook contents disagree with the requested original or contain a formula.')
        dst.value=int(new) if new==new.to_integral_value() else float(new)
        buf=BytesIO();obj.save(buf)
    finally:obj.close()
    original.text=str(new);data[part]=xml(doc);data[workbook]=buf.getvalue()
    return {'package_part':part,'workbook':workbook,'position':sheet+'!'+cell,'before':str(expected),'after':str(new)}

def revise(plan,ledger,out):
    name=plan['deck'];original=ledger.path(name);prs=Presentation(original);data=parts(original);logs=[]
    before=dict(data)
    for change in plan['edits']:
        n=int(change['slide']);kind=change['kind']
        if not 1<=n<=len(prs.slides):raise ValueError('Edit page outside the original deck.')
        page=prs.slides[n-1]
        ledger.add(change['source'],f'edit:{n}:{kind}')
        if kind=='chart':op=update_chart(data,page,change)
        else:
            part=str(page.part.partname).lstrip('/')
            if kind=='notes':
                if not page.has_notes_slide:raise ValueError('The original slide had no speaker notes.')
                part=str(page.notes_slide.part.partname).lstrip('/')
                doc=parse(data[part])
                node=exact(shapes(doc),lambda z:any(ph.get('type')=='body' for ph in z[0].iter(q(P,'ph'))),'Original speaker-note body is ambiguous.')[0]
            else:
                doc=parse(data[part]);node=shape_in(doc,change['shape'])
                if kind=='table':
                    x,y=change['cell']
                    t=node.find('.//'+q(D,'tbl'))
                    if t is None or x<1 or y<1:raise ValueError('Select an editable original table cell with 1-based indices.')
                    node=t.findall(q(D,'tr'))[x-1].findall(q(D,'tc'))[y-1]
                elif kind!='text':raise ValueError('Use text, notes, table or chart as the edit kind.')
            para,offset=replace_scope(node,change['old'],change['new'],change.get('paragraph'),change.get('occurrence'))
            data[part]=xml(doc)
            op={'package_part':part,'paragraph':para,'offset':offset,'before':change['old'],'after':change['new']}
        ledger.archive_item(name,{'page':n,**{k:op[k] for k in ('package_part','position','paragraph') if k in op}},op['before'],f'original:slide:{n}')
        logs.append({'slide':n,'kind':kind,**op,**({'shape':change['shape']} if 'shape' in change else {})})
    if not logs:raise ValueError('The proposal contains no requested local edits.')
    final=out/'presentation.pptx';package(data,final)
    fresh=Presentation(final)
    if len(fresh.slides)!=len(prs.slides):raise ValueError('The edit changed the original slide count.')
    difference=sorted(n for n,b in before.items() if b!=data[n])
    write(out/'edit-log.json',{'operations':logs,'changed_parts':difference,'unchanged_parts':len(before)-len(difference)})
    return {'editable':final.name,'page_count':len(fresh.slides),'changes':logs}

class ImportTemplate:
    def __init__(self,source,dest):
        self.source=source;self.dest=dest;self.names={}
        self.from_types=parse(source['[Content_Types].xml']);self.to_types=parse(dest['[Content_Types].xml'])
    def bring(self,name):
        if name in self.names:return self.names[name]
        raw=PurePosixPath(name);dest=str(raw.parent/('master-import-'+raw.name))
        while dest in self.dest:dest=p.join(p.dirname(dest),'a-'+p.basename(dest))
        self.names[name]=dest
        self.dest[dest]=self.source[name]
        mime=next((e.get('ContentType') for e in self.from_types if e.get('PartName')=='/'+name),None)
        if mime is None:mime=next((e.get('ContentType') for e in self.from_types if e.get('Extension')==raw.suffix.lstrip('.')),None)
        if mime is None:raise ValueError('The template part is missing a content type.')
        X.SubElement(self.to_types,q(CT,'Override'),PartName='/'+dest,ContentType=mime)
        if links(name) in self.source:
            rr=parse(self.source[links(name)])
            for entry in rr:
                if entry.get('TargetMode')!='External':
                    original=target(name,entry.get('Target'))
                    entry.set('Target',p.relpath(self.bring(original),p.dirname(dest)))
            self.dest[links(dest)]=xml(rr)
        return dest
    def finalize(self):self.dest['[Content_Types].xml']=xml(self.to_types)

def family(n):
    n=int(n)
    if n in (1,3,5):return 'title'
    if n in (2,4,6,7,17):return 'body'
    return n

def match(original,layout):
    usable=list(layout.placeholders);by={}
    for item in original.shapes:
        if not item.is_placeholder:continue
        properties=item.placeholder_format
        options=[p for p in usable if family(p.placeholder_format.type)==family(properties.type)]
        if options:
            picked=next((p for p in options if p.placeholder_format.idx==properties.idx),options[0])
            by[item.shape_id]=picked;usable.remove(picked)
    return by

def rescale(node,shape,transform):
    source_x,source_y,scale,dx,dy=transform
    if any(z is None for z in (shape.left,shape.top,shape.width,shape.height)):return
    tx=node.find(q(P,'xfrm'))
    if tx is None:
        style=next((t for t in node if t.tag in (q(P,'spPr'),q(P,'grpSpPr'))),None)
        if style is None:return
        tx=style.find(q(D,'xfrm'))
        if tx is None:tx=X.Element(q(D,'xfrm'));style.insert(0,tx)
    for name,val in [('off',{'x':round(dx+(shape.left-source_x)*scale),'y':round(dy+(shape.top-source_y)*scale)}),
                     ('ext',{'cx':round(shape.width*scale),'cy':round(shape.height*scale)})]:
        el=tx.find(q(D,name))
        if el is None:el=X.SubElement(tx,q(D,name))
        for k,v in val.items():el.set(k,str(v))
    for kind,key in [('gridCol','w'),('tr','h')]:
        for item in node.iter(q(D,kind)):
            item.set(key,str(round(int(item.get(key))*scale)))

def region(page,layout,selected,size,custom):
    from slide_builder import occupied,FOOTERS
    W,H=size
    if custom:
        x,y,w,h=custom
        if min(x,y)<0 or min(w,h)<=0 or x+w>1.00001 or y+h>1.00001:raise ValueError('A named content region lies outside the new template.')
        return (x*W,y*H,w*W,h*H)
    top,bottom=.065*H,.91*H
    for s in page.shapes:
        slot=selected.get(s.shape_id)
        if slot is not None and (not s.has_text_frame or s.text.strip()):
            rect=occupied(slot)
            if rect and rect[1]+rect[3]<.69*H:top=max(top,rect[1]+rect[3]+.025*H)
    for ph in layout.placeholders:
        if ph.placeholder_format.type in FOOTERS and ph.top is not None and ph.top>.73*H:
            bottom=min(bottom,ph.top-.012*H)
    if bottom-top<.18*H:raise ValueError('The actual template leaves insufficient space for original free objects.')
    return (.06*W,top,.88*W,bottom-top)

def transfer(plan,ledger,out):
    from slide_builder import selector,occupied
    name,style=plan['deck'],plan['template'];src=ledger.path(name);tpl=ledger.path(style)
    base=Presentation(src);template=Presentation(tpl);data=parts(src)
    transplant=ImportTemplate(parts(tpl),data)
    pres='ppt/presentation.xml';doc=parse(data[pres]);rels=parse(data[links(pres)])
    masters=doc.find(q(P,'sldMasterIdLst'))
    if masters is None:masters=X.Element(q(P,'sldMasterIdLst'));doc.insert(0,masters)
    registered=set();identifiers={r.get('Id') for r in rels}
    selections=plan['layouts']
    if len(selections)!=len(base.slides):raise ValueError('Name one actual target layout for every original page.')
    size=(template.slide_width,template.slide_height);logs=[]
    for i,(page,choice) in enumerate(zip(base.slides,selections),1):
        layout=selector(template,choice);layout_path=transplant.bring(str(layout.part.partname).lstrip('/'))
        master=transplant.bring(str(layout.slide_master.part.partname).lstrip('/'))
        if master not in registered:
            registered.add(master)
            index=next(n for n in range(1,len(identifiers)+2) if f'rId{n}' not in identifiers)
            rid=f'rId{index}';identifiers.add(rid)
            X.SubElement(rels,q(PKG,'Relationship'),Id=rid,Type=R+'/slideMaster',Target=p.relpath(master,'ppt'))
            number=max([2147483647]+[int(m.get('id')) for m in masters])+1
            article=X.SubElement(masters,q(P,'sldMasterId'),id=str(number));article.set(q(R,'id'),rid)
        part=str(page.part.partname).lstrip('/');sl=parse(data[part]);rr=parse(data[links(part)])
        current=exact(rr,lambda r:r.get('Type','').endswith('/slideLayout'),'The original layout link is absent.')
        current.set('Target',p.relpath(layout_path,p.dirname(part)));data[links(part)]=xml(rr)
        mapped=match(page,layout);native={sh.shape_id:sh for sh in page.shapes}
        floating=[(sh,occupied(sh)) for sh in page.shapes if sh.shape_id not in mapped and occupied(sh)]
        rect=region(page,layout,mapped,size,plan.get('content_regions',{}).get(str(i))) if floating else None
        transform=None
        if floating:
            u=min(b[0] for _,b in floating);v=min(b[1] for _,b in floating)
            width=max(b[0]+b[2] for _,b in floating)-u;height=max(b[1]+b[3] for _,b in floating)-v
            x,y,w,h=rect;scale=min(w/width,h/height)
            transform=u,v,scale,x+(w-width*scale)/2,y+(h-height*scale)/2
        cs=sl.find(q(P,'cSld'));background=cs.find(q(P,'bg'))
        if background is not None:cs.remove(background)
        sl.attrib.pop('showMasterSp',None)
        for node,info in shapes(sl):
            id=int(info.get('id'));original=native.get(id)
            if original is None:continue
            holder=node.find('./*/'+q(P,'nvPr')+'/'+q(P,'ph'))
            if id in mapped:
                replacement=mapped[id]._element.find('./*/'+q(P,'nvPr')+'/'+q(P,'ph'))
                holder.attrib.clear();holder.attrib.update(replacement.attrib)
                override=node.find('./'+q(P,'spPr')+'/'+q(D,'xfrm'))
                if override is not None:override.getparent().remove(override)
                for run in node.iter(q(D,'rPr')):
                    run.attrib.pop('sz',None)
                    for item in list(run):
                        if item.tag in (q(D,'latin'),q(D,'ea'),q(D,'cs')):run.remove(item)
            else:
                if holder is not None:holder.getparent().remove(holder)
                if transform:rescale(node,original,transform)
        data[part]=xml(sl)
        ledger.archive_item(name,{'page':i,'layout':page.slide_layout.name},page.slide_layout.name,f'slide:{i}:original')
        ledger.archive_item(style,{'master_layout':layout.name},layout.name,f'slide:{i}:template')
        logs.append({'slide':i,'from_layout':page.slide_layout.name,'to_layout':layout.name,'mapped_placeholder_ids':sorted(mapped),'content_rect_emu':rect})
    dimensions=doc.find(q(P,'sldSz'))
    dimensions.attrib.clear()
    dimensions.attrib.update(parse(transplant.source[pres]).find(q(P,'sldSz')).attrib)
    data[pres]=xml(doc);data[links(pres)]=xml(rels);transplant.finalize()
    path=out/'presentation.pptx';package(data,path)
    reopened=Presentation(path)
    if len(reopened.slides)!=len(base.slides) or (reopened.slide_width,reopened.slide_height)!=size:raise ValueError('Template fit could not be read back.')
    for slide,log in zip(reopened.slides,logs,strict=True):
        if slide.slide_layout.name!=log['to_layout']:raise ValueError('The selected native layout did not survive export.')
    write(out/'template-map.json',{'size_emu':size,'slides':logs})
    return {'editable':path.name,'page_count':len(reopened.slides),'changes':logs}

def build(profile,plan,ledger,out):
    if not plan.get('deck'):
        from slide_builder import build as compose
        return compose(profile,plan,ledger,out)
    if profile['builder']=='template':return transfer(plan,ledger,out)
    if not plan.get('template'):return revise(plan,ledger,out)
    raise ValueError('Create the verified local corrections first, then use the template transfer on the revised native file.')
