"""Edit original Office content in place or transplant original scientific slides into a real target presentation."""
import posixpath
from decimal import Decimal
from io import BytesIO
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as X
from pptx import Presentation
from openpyxl.utils.cell import range_boundaries,get_column_letter
from materials import write_json
from talk import layout_for,TITLES,FOOTERS

P='http://schemas.openxmlformats.org/presentationml/2006/main'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
C='http://schemas.openxmlformats.org/drawingml/2006/chart'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
K='http://schemas.openxmlformats.org/package/2006/relationships'
T='http://schemas.openxmlformats.org/package/2006/content-types'
S='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
N={'p':P,'a':A,'c':C,'r':R,'k':K,'s':S}

def q(ns,key):return '{'+ns+'}'+key
def parse(data):return X.fromstring(data,X.XMLParser(resolve_entities=False,no_network=True))
def emit(node):return X.tostring(node,encoding='UTF-8',xml_declaration=True,standalone=True)
def readzip(path):
    with ZipFile(path) as z:return {k:z.read(k) for k in z.namelist() if not k.endswith('/')}
def writezip(path,data):
    with ZipFile(path,'w',compression=ZIP_DEFLATED) as z:
        for n,b in data.items():z.writestr(n,b)
def relfile(part):
    return posixpath.join(posixpath.dirname(part),'_rels',posixpath.basename(part)+'.rels') if part else '_rels/.rels'
def resolve_target(part,target):
    t=posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join(posixpath.dirname(part),target))
    if t.startswith('../') or t in ('..','.'):raise ValueError('Invalid Office part path.')
    return t
def relative(parent,other):return posixpath.relpath(other,posixpath.dirname(parent) or '.')
def one(items,msg):
    found=list(items)
    if len(found)!=1:raise ValueError(msg+f' Found {len(found)}.')
    return found[0]
def rel_for(data,parent,rid):
    node=one((r for r in parse(data[relfile(parent)]) if r.get('Id')==rid),'Unknown package relationship.')
    if node.get('TargetMode')=='External':raise ValueError('An editable original embedded object is required.')
    return resolve_target(parent,node.get('Target'))
def owned_object(tree,key):
    def matches():
        for nv in tree.xpath('.//p:spTree//p:cNvPr',namespaces=N):
            if str(key) in (nv.get('id'),nv.get('name')):yield nv.getparent().getparent()
    return one(matches(),'Object ID or name must be unique on its original page.')


def replace_phrase(element,op):
    paragraphs=element.xpath('.//a:p',namespaces=N);selection=op.get('paragraph')
    old,new=op['before'],op['after']
    if not isinstance(old,str) or not old or not isinstance(new,str):raise ValueError('Text edits require nonempty original text.')
    matches=[]
    for j,para in enumerate(paragraphs,1):
        if selection is not None and j!=selection:continue
        nodes=para.xpath('./a:r/a:t|./a:fld/a:t',namespaces=N)
        sentence=''.join(n.text or '' for n in nodes)
        start=0
        while True:
            offset=sentence.find(old,start)
            if offset<0:break
            matches.append((j,nodes,offset));start=offset+len(old)
    occurrence=op.get('occurrence')
    if occurrence is None:selection,nodes,offset=one(matches,'Select one paragraph and occurrence for the original phrase.')
    else:
        if not 1<=occurrence<=len(matches):raise ValueError('Occurrence outside the selected original text.')
        selection,nodes,offset=matches[occurrence-1]
    cursor=0;right=offset+len(old)
    for n in nodes:
        original=n.text or '';end=cursor+len(original)
        if end>offset and cursor<right:
            l=max(offset,cursor);h=min(end,right)
            n.text=original[:l-cursor]+new[(l-offset)*len(new)//len(old):(h-offset)*len(new)//len(old)]+original[h-cursor:]
        cursor=end
    return selection,offset


def chart_update(parts,page,op):
    tree=parse(parts[page])
    shape=owned_object(tree,op['object'])
    chart_ref=one(shape.xpath('.//c:chart',namespaces=N),'Choose an original chart frame.')
    chart_part=rel_for(parts,page,chart_ref.get(q(R,'id')))
    chart=parse(parts[chart_part])
    sr=one((s for s in chart.xpath('//c:ser',namespaces=N) if s.xpath('string(./c:tx//c:v)',namespaces=N)==op['series']),'Choose an existing chart series.')
    cat=one((c for c in sr.xpath('./c:cat//c:pt',namespaces=N) if c.findtext(q(C,'v'))==str(op['category'])),'Choose one chart category.')
    idx=int(cat.get('idx'))
    cached=one((e for e in sr.xpath('./c:val//c:pt',namespaces=N) if e.get('idx')==str(idx)),'Original chart cache is missing the value.').find(q(C,'v'))
    source=Decimal(str(op['before']).replace('−','-'));new=Decimal(str(op['after']).replace('−','-'))
    if not new.is_finite() or Decimal(cached.text)!=source:raise ValueError('Verify the original chart number before updating it.')
    area=sr.findtext(f'./{q(C,"val")}/{q(C,"numRef")}/{q(C,"f")}')
    sheet_name,bang,ref=(area or '').rpartition('!')
    if not bang:raise ValueError('Original chart series is not associated with a single worksheet range.')
    x,y,r,b=range_boundaries(ref.replace('$',''));sheet_name=sheet_name.strip("'").replace("''","'")
    if x==r and idx<=b-y:address=f'{get_column_letter(x)}{y+idx}'
    elif y==b and idx<=r-x:address=f'{get_column_letter(x+idx)}{y}'
    else:raise ValueError('The category is outside the stored data range.')
    emb=one(chart.xpath('/c:chartSpace/c:externalData',namespaces=N),'Choose an embedded original workbook.')
    wb_name=rel_for(parts,chart_part,emb.get(q(R,'id')));wb=readzip(BytesIO(parts[wb_name]))
    master='xl/workbook.xml';wbtree=parse(wb[master])
    ws=one((z for z in wbtree.xpath('//s:sheet',namespaces=N) if z.get('name')==sheet_name),'The chart worksheet does not exist.')
    part=rel_for(wb,master,ws.get(q(R,'id')));cells=parse(wb[part])
    cell=one((z for z in cells.xpath('//s:c',namespaces=N) if z.get('r')==address),'The original worksheet cell is absent.')
    if cell.find(q(S,'f')) is not None or cell.get('t','n')!='n':raise ValueError('Supply an editable raw numeric worksheet cell.')
    original=cell.find(q(S,'v'))
    if original is None or Decimal(original.text)!=source:raise ValueError('Embedded workbook and original chart cache disagree.')
    original.text=str(new);cached.text=str(new);wb[part]=emit(cells);buffer=BytesIO();writezip(buffer,wb)
    parts[wb_name]=buffer.getvalue();parts[chart_part]=emit(chart)
    return {'part':chart_part,'workbook':wb_name,'cell':sheet_name+'!'+address}


def correct(plan,book,out):
    name=plan['original_deck'];original=book.file(name);deck=Presentation(original);pristine=readzip(original);changed=dict(pristine)
    edits=[]
    for op in plan['corrections']:
        i=op['page'];kind=op['type']
        if not 1<=i<=len(deck.slides):raise ValueError('The requested original page is outside the deck.')
        slide=deck.slides[i-1];part=str(slide.part.partname).lstrip('/');authority=book.evidence(op['ref'],f'edit/{i}/{kind}')
        if kind=='chart':which=chart_update(changed,part,op)
        else:
            if kind=='notes':
                if not slide.has_notes_slide:raise ValueError('The selected slide lacks existing notes.')
                part=str(slide.notes_slide.part.partname).lstrip('/')
                tree=parse(changed[part])
                shape=one((p for p in tree.xpath('//p:sp',namespaces=N) if p.xpath('./p:nvSpPr/p:nvPr/p:ph[@type="body"]',namespaces=N)),'A notes body is required.')
            else:
                tree=parse(changed[part]);shape=owned_object(tree,op['object'])
                if kind=='table':
                    r,c=op['cell'];tab=one(shape.xpath('.//a:tbl',namespaces=N),'Choose a table object.')
                    if min(r,c)<1:raise ValueError('Table cells use positive row and column indices.')
                    shape=tab.findall(q(A,'tr'))[r-1].findall(q(A,'tc'))[c-1]
                elif kind!='text':raise ValueError('Original deck edits support text, table cells, notes and native chart values.')
            paragraph,offset=replace_phrase(shape,op)
            changed[part]=emit(tree);which={'part':part,'paragraph':paragraph,'char_offset':offset}
        book.remember('original/'+str(i),name,{'page':i,'object':op.get('object',kind),**which},op['before'])
        edits.append({'page':i,'type':kind,'before':op['before'],'after':op['after'],'authority':authority,**which})
    if not edits:raise ValueError('No original change requests were supplied.')
    result=out/'talk.pptx';writezip(result,changed)
    assert len(Presentation(result).slides)==len(deck.slides)
    write_json(out/'native-edits.json',{'operations':edits,'changed_parts':[k for k in changed if changed[k]!=pristine[k]],
                 'identical_parts':sum(changed[k]==v for k,v in pristine.items())})
    return {'file':result.name,'pages':len(deck.slides),'edits':edits}


class PackageImport:
    def __init__(self,source,dest):
        self.source=source;self.dest=dest;self.mapping={};self.done=set();self.layouts={}
        self.types=parse(source['[Content_Types].xml']);self.output_types=parse(dest['[Content_Types].xml'])

    def assign(self,source):
        if source in self.mapping:return self.mapping[source]
        folder,file=posixpath.split(source)
        name=posixpath.join(folder,'research-'+file)
        while name in self.dest or name in self.mapping.values():name=posixpath.join(folder,'z-'+posixpath.basename(name))
        self.mapping[source]=name
        return name

    def import_part(self,source):
        dest=self.assign(source)
        if source in self.done:return dest
        self.done.add(source)
        typ=next((e.get('ContentType') for e in self.types if e.get('PartName')=='/'+source),None)
        if not typ:typ=one((e for e in self.types if e.get('Extension')==source.rpartition('.')[2]),'Unknown source part content type.').get('ContentType')
        X.SubElement(self.output_types,q(T,'Override'),PartName='/'+dest,ContentType=typ)
        self.dest[dest]=self.source[source]
        if relfile(source) in self.source:
            relationships=parse(self.source[relfile(source)])
            for r in relationships:
                if r.get('TargetMode')=='External':continue
                orig=resolve_target(source,r.get('Target'))
                if source in self.layouts and r.get('Type','').endswith('/slideLayout'):renamed=self.layouts[source]
                else:renamed=self.import_part(orig)
                r.set('Target',relative(dest,renamed))
            self.dest[relfile(dest)]=emit(relationships)
        return dest


def geometry(shape):
    vals=(shape.left,shape.top,shape.width,shape.height)
    return tuple(int(v) for v in vals) if all(v is not None for v in vals) else None


def float_in(node,shape,ratio,u,v,dx,dy):
    gx,gy,gw,gh=geometry(shape)
    xform=node.find(q(P,'xfrm'))
    if xform is None:
        prop=next((s for s in node if s.tag in (q(P,'spPr'),q(P,'grpSpPr'))),None)
        if prop is None:return
        xform=prop.find(q(A,'xfrm'))
        if xform is None:xform=X.Element(q(A,'xfrm'));prop.insert(0,xform)
    for key,numbers in [('off',{'x':dx+(gx-u)*ratio,'y':dy+(gy-v)*ratio}),('ext',{'cx':gw*ratio,'cy':gh*ratio})]:
        child=xform.find(q(A,key))
        if child is None:child=X.SubElement(xform,q(A,key))
        for a,b in numbers.items():child.set(a,str(round(b)))
    for tag,attr in [('tr','h'),('gridCol','w')]:
        for child in node.iter(q(A,tag)):
            if child.get(attr):child.set(attr,str(round(int(child.get(attr))*ratio)))


def adopt_layout(tree,page,layout,size,supplied):
    W,H=size
    shapes={s.shape_id:s for s in page.shapes}
    mapped={};slots=list(layout.placeholders)
    for sid,s in shapes.items():
        if not s.is_placeholder or s._element.tag!=q(P,'sp'):continue
        original=s.placeholder_format
        candidates=[v for v in slots if v.placeholder_format.type==original.type or original.type in TITLES and v.placeholder_format.type in TITLES]
        if candidates:
            match=next((v for v in candidates if v.placeholder_format.idx==original.idx),candidates[0])
            mapped[sid]=match;slots.remove(match)
    floating=[(s,geometry(s)) for sid,s in shapes.items() if sid not in mapped and geometry(s)]
    top=.075*H;bottom=.91*H
    for sid,s in mapped.items():
        if s.placeholder_format.type in TITLES and geometry(s):top=max(top,s.top+s.height+.022*H)
    for s in layout.placeholders:
        if s.placeholder_format.type in FOOTERS and s.top is not None and s.top>.73*H:bottom=min(bottom,s.top-.012*H)
    rect=(.062*W,top,.876*W,bottom-top)
    if supplied:
        x,y,w,h=supplied
        if min(x,y)<0 or min(w,h)<=0 or x+w>1.001 or y+h>1.001:raise ValueError('Content area is outside the target master.')
        rect=(x*W,y*H,w*W,h*H)
    if min(rect[2:])<=0:raise ValueError('The requested target layout has no available content area.')
    transform=None
    if floating:
        u=min(b[0] for _,b in floating);v=min(b[1] for _,b in floating)
        width=max(b[0]+b[2] for _,b in floating)-u;height=max(b[1]+b[3] for _,b in floating)-v
        if width<=0 or height<=0:raise ValueError('Original floating objects have an empty bounding box.')
        x,y,w,h=rect;ratio=min(w/width,h/height)
        transform=(ratio,u,v,x+(w-width*ratio)/2,y+(h-height*ratio)/2)
    tree.attrib.pop('showMasterSp',None)
    c=tree.find(q(P,'cSld'));bg=c.find(q(P,'bg'))
    if bg is not None:c.remove(bg)
    for obj in c.find(q(P,'spTree')):
        info=obj.xpath('./*/p:cNvPr',namespaces=N)
        if not info:continue
        sid=int(info[0].get('id'))
        if sid not in shapes:continue
        ph=obj.find('./*/'+q(P,'nvPr')+'/'+q(P,'ph'))
        if sid in mapped:
            model=mapped[sid]._element.find('./*/'+q(P,'nvPr')+'/'+q(P,'ph'))
            ph.attrib.clear();ph.attrib.update(model.attrib)
            box=obj.find('./'+q(P,'spPr')+'/'+q(A,'xfrm'))
            if box is not None:box.getparent().remove(box)
            for r in obj.xpath('.//a:rPr|.//a:defRPr',namespaces=N):
                r.attrib.pop('sz',None)
                for font in list(r):
                    if font.tag in (q(A,'latin'),q(A,'ea'),q(A,'cs')):r.remove(font)
        elif transform and geometry(shapes[sid]):
            if ph is not None:ph.getparent().remove(ph)
            float_in(obj,shapes[sid],*transform)
    return {'mapped':sorted(mapped),'free_objects':len(floating),'available_emu':rect}


def remaster(plan,book,out):
    oldname,newname=plan['original_deck'],plan['template']
    src=book.file(oldname);target=book.file(newname)
    original=Presentation(src);template=Presentation(target);source=readzip(src);dest=readzip(target)
    choices=plan['page_layouts']
    if len(choices)!=len(original.slides):raise ValueError('Select a real target layout for each original slide.')
    importer=PackageImport(source,dest);slides=[];summary=[]
    pres='ppt/presentation.xml';p=parse(dest[pres]);rr=parse(dest[relfile(pres)])
    sids=p.find(q(P,'sldIdLst'))
    if sids is None:
        sids=X.Element(q(P,'sldIdLst'));before=p.find(q(P,'sldSz'));p.insert(p.index(before),sids)
    for e in list(sids):sids.remove(e)
    for r in list(rr):
        if r.get('Type','').endswith('/slide'):rr.remove(r)
    def newrel(to,suffix):
        taken={k.get('Id') for k in rr};idx=next(n for n in range(1,len(taken)+2) if f'rId{n}' not in taken)
        rid='rId'+str(idx);X.SubElement(rr,q(K,'Relationship'),Id=rid,Type=R+'/'+suffix,Target=relative(pres,to))
        return rid
    for index,(page,choice) in enumerate(zip(original.slides,choices),1):
        lo=layout_for(template,choice)
        part=str(page.part.partname).lstrip('/');importer.layouts[part]=str(lo.part.partname).lstrip('/')
        importer.assign(part);slides.append((page,part,lo))
    for index,(page,part,lo) in enumerate(slides,1):
        copied=importer.import_part(part);doc=parse(dest[copied])
        geometry_log=adopt_layout(doc,page,lo,(template.slide_width,template.slide_height),plan.get('content_areas',{}).get(str(index)))
        dest[copied]=emit(doc)
        relation=newrel(copied,'slide');node=X.SubElement(sids,q(P,'sldId'),id=str(255+index));node.set(q(R,'id'),relation)
        book.remember('source-slide/'+str(index),oldname,{'page':index,'layout':page.slide_layout.name},page.slide_layout.name)
        book.remember('target-layout/'+str(index),newname,{'master':lo.slide_master._element.cSld.get('name',''),'layout':lo.name},lo.name)
        summary.append({'page':index,'from':page.slide_layout.name,'to':lo.name,**geometry_log})
    source_notes=[k for k in parse(source[relfile(pres)]) if k.get('Type','').endswith('/notesMaster')]
    if source_notes:
        oldnotes=resolve_target(pres,source_notes[0].get('Target'));newnotes=importer.import_part(oldnotes)
        notes_list=p.find(q(P,'notesMasterIdLst'))
        if notes_list is None:
            notes_list=X.Element(q(P,'notesMasterIdLst'));p.insert(p.index(sids),notes_list)
        for r in list(rr):
            if r.get('Type','').endswith('/notesMaster'):rr.remove(r)
        for n in list(notes_list):notes_list.remove(n)
        el=X.SubElement(notes_list,q(P,'notesMasterId'));el.set(q(R,'id'),newrel(newnotes,'notesMaster'))
    dest[pres]=emit(p);dest[relfile(pres)]=emit(rr)
    reachable={'[Content_Types].xml'};queue=['']
    while queue:
        part=queue.pop()
        rel=relfile(part)
        if rel not in dest or rel in reachable:continue
        reachable.add(rel)
        for r in parse(dest[rel]):
            if r.get('TargetMode')=='External':continue
            full=resolve_target(part,r.get('Target'))
            if full not in dest:raise ValueError('A presentation dependency could not be located.')
            if full not in reachable:reachable.add(full);queue.append(full)
    for item in list(importer.output_types):
        if item.get('PartName') and item.get('PartName').lstrip('/') not in reachable:importer.output_types.remove(item)
    dest['[Content_Types].xml']=emit(importer.output_types)
    new=out/'talk.pptx';writezip(new,{k:v for k,v in dest.items() if k in reachable})
    actual=Presentation(new)
    if [s.slide_layout.name for s in actual.slides]!=[l.name for _,_,l in slides]:raise ValueError('Native template mapping did not survive reopening.')
    write_json(out/'template-report.json',{'pages':summary,'size_emu':[actual.slide_width,actual.slide_height],'retained_files':len(reachable)})
    return {'file':new.name,'pages':len(actual.slides),'edits':summary}


def make(topic,plan,book,out):
    return correct(plan,book,out) if topic==7 else remaster(plan,book,out)
