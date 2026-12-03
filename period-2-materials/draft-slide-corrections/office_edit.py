"""Patch native text runs or attach the real target master/layout parts to the source deck."""
from copy import deepcopy
from io import BytesIO
from pathlib import PurePosixPath,Path
import posixpath as pp
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as X
from pptx import Presentation
from casework import write
from evidence import inside,digest
A='http://schemas.openxmlformats.org/drawingml/2006/main'
P='http://schemas.openxmlformats.org/presentationml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PK='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
def tag(ns,q):return '{'+ns+'}'+q
def xml(data):return X.fromstring(data,X.XMLParser(resolve_entities=False,no_network=True))
def dump(t):return X.tostring(t,xml_declaration=True,encoding='UTF-8',standalone=True)
def relpart(part):return pp.join(pp.dirname(part),'_rels',pp.basename(part)+'.rels')
def absolute(part,target):
    return (target.lstrip('/') if target.startswith('/') else pp.normpath(pp.join(pp.dirname(part),target)))
def savezip(items,path):
    with ZipFile(path,'w',compression=ZIP_DEFLATED) as z:
        for name,data in items.items():z.writestr(name,data)
def loadzip(path):
    with ZipFile(path) as z:return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def change_text(el,edit):
    from richtext import locate,replace_slots
    parts=[list(par.iter(tag(A,'t'))) for par in el.iter(tag(A,'p'))]
    texts=[''.join(t.text or '' for t in para) for para in parts]
    index,offset=locate(texts,edit['old'],edit.get('paragraph'),edit.get('occurrence'))
    replace_slots([(t,'text') for t in parts[index]],edit['old'],edit['text'],offset)
    return index+1,offset

def edit_deck(p,root,out):
    src=inside(root,p['starting_deck']);prs=Presentation(src);items=loadzip(src);changes=[]
    parts=[str(s.part.partname).lstrip('/') for s in prs.slides]
    for e in p['edits']:
        n=e['slide']
        if not 1<=n<=len(parts):raise ValueError(f'Unknown source page {n}')
        part=parts[n-1];doc=xml(items[part]);tree=doc.find('.//'+tag(P,'spTree'))
        if e.get('target')=='notes':
            if not prs.slides[n-1].has_notes_slide:raise ValueError('No source notes page')
            part=str(prs.slides[n-1].notes_slide.part.partname).lstrip('/');doc=xml(items[part])
            candidates=[shape for shape in doc.iter(tag(P,'sp'))
                        if any(ph.get('type')=='body' for ph in shape.iter(tag(P,'ph')))]
        else:
            candidates=[]
            for shape in tree.iter():
                if shape.tag not in [tag(P,k) for k in ['sp','pic','graphicFrame','cxnSp','grpSp']]:continue
                nv=next((x for x in shape if x.tag.split('}')[-1].startswith('nv')),None)
                idobj=nv.find(tag(P,'cNvPr')) if nv is not None else None
                if idobj is not None and (str(e.get('shape_id',''))==idobj.get('id') or e.get('name')==idobj.get('name')):candidates.append(shape)
        if len(candidates)!=1:raise ValueError('Select one original shape using its page and id or exact name.')
        content=candidates[0]
        if 'cell' in e:
            r,c=e['cell'];tbl=content.find('.//'+tag(A,'tbl'))
            if tbl is None or min(r,c)<1:raise ValueError('Use a native table cell (1-based row, column).')
            content=tbl.findall(tag(A,'tr'))[r-1].findall(tag(A,'tc'))[c-1]
        paragraph,offset=change_text(content,e)
        items[part]=dump(doc)
        changes.append({**e,'part':part,'verified_paragraph':paragraph,'original_offset':offset})
    if not changes:raise ValueError('No requested source edits.')
    savezip(items,out/'presentation.pptx')
    write(out/'edit-log.json',{'original':p['starting_deck'],'sha256':digest(src),'changes':changes})
    return {'editable':'presentation.pptx','pages':len(parts),'changed_parts':len({e['part'] for e in changes})}
class ImportParts:
    def __init__(self,target,template):
        self.target=target;self.source=template;self.tct=xml(target['[Content_Types].xml']);self.sct=xml(template['[Content_Types].xml']);self.names={}
    def copy(self,old):
        if old in self.names:return self.names[old]
        base=PurePosixPath(old);new=str(base.parent/('adapt-'+base.name))
        while new in self.target or new in self.names.values():new=str(PurePosixPath(new).with_name('a-'+pp.basename(new)))
        self.names[old]=new;self.target[new]=self.source[old]
        override=next((n.get('ContentType') for n in self.sct if n.get('PartName')=='/'+old),None)
        content=override or next(n.get('ContentType') for n in self.sct if n.get('Extension')==base.suffix.lstrip('.'))
        X.SubElement(self.tct,tag(CT,'Override'),PartName='/'+new,ContentType=content)
        if relpart(old) in self.source:
            rel=xml(self.source[relpart(old)])
            for r in rel:
                if r.get('TargetMode')=='External':continue
                child=self.copy(absolute(old,r.get('Target')));r.set('Target',pp.relpath(child,pp.dirname(new)))
            self.target[relpart(new)]=dump(rel)
        return new
def geometry(shape,target,source_size,target_size,frame=None):
    w,h=source_size;tw,th=target_size;sx=sy=tx=ty=0
    if frame:(sx,sy,w,h),(tx,ty,tw,th)=frame
    scale=min(tw/w,th/h)
    x,y,cx,cy=shape.left,shape.top,shape.width,shape.height
    if any(v is None for v in (x,y,cx,cy)):return
    xfrm=target.find(tag(P,'xfrm'))
    if xfrm is None:
        prop=next((el for el in target if el.tag in [tag(P,'spPr'),tag(P,'grpSpPr')]),None)
        if prop is None:return
        xfrm=prop.find(tag(A,'xfrm'))
        if xfrm is None:xfrm=X.Element(tag(A,'xfrm'));prop.insert(0,xfrm)
    table=target.find('.//'+tag(A,'tbl'))
    if table is not None:
        for element in table.iter(tag(A,'gridCol')):element.set('w',str(round(int(element.get('w'))*scale)))
        for element in table.iter(tag(A,'tr')):element.set('h',str(round(int(element.get('h'))*scale)))
    for name,args in [('off',{'x':round(tx+(tw-w*scale)/2+(x-sx)*scale),'y':round(ty+(th-h*scale)/2+(y-sy)*scale)}),('ext',{'cx':round(cx*scale),'cy':round(cy*scale)})]:
        node=xfrm.find(tag(A,name))
        if node is None:node=X.SubElement(xfrm,tag(A,name))
        for k,v in args.items():node.set(k,str(v))
def adapt(p,root,out):
    from slides import choose_layout
    from content_fit import frame_for, bbox, readbacks
    fits=[]
    src=inside(root,p['starting_deck']);template=inside(root,p['template'])
    donor=Presentation(src);model=Presentation(template);items=loadzip(src);incoming=ImportParts(items,loadzip(template))
    pres='ppt/presentation.xml';doc=xml(items[pres]);rel=xml(items[relpart(pres)]);masters=doc.find(tag(P,'sldMasterIdLst'))
    if masters is None:masters=X.Element(tag(P,'sldMasterIdLst'));doc.insert(0,masters)
    existing={n.get('Id') for n in rel};known={};mapping=[]
    settings=p.get('layouts',[None]*len(donor.slides))
    if len(settings)!=len(donor.slides):raise ValueError('Supply a target layout for each original page.')
    for i,(sl,choice) in enumerate(zip(donor.slides,settings),1):
        layout=choose_layout(model,choice)
        setting=p.get("content_regions",{}).get(str(i),p.get("content_region"))
        frame=frame_for(sl,layout,setting,donor,model)
        if frame:fits.append({"slide":i,"layout":layout.name,"source_emu":frame[0],"content_emu":frame[1],"objects":[]})
        lname=incoming.copy(str(layout.part.partname).lstrip('/'));mname=incoming.copy(str(layout.slide_master.part.partname).lstrip('/'))
        if mname not in known:
            rid=1
            while 'rId'+str(rid) in existing:rid+=1
            rid='rId'+str(rid);existing.add(rid);known[mname]=rid
            X.SubElement(rel,tag(PK,'Relationship'),Id=rid,Type=R+'/slideMaster',Target=pp.relpath(mname,'ppt'))
            item=X.SubElement(masters,tag(P,'sldMasterId'),id=str(max([2147483647]+[int(n.get('id')) for n in masters])+1));item.set(tag(R,'id'),rid)
        part=str(sl.part.partname).lstrip('/');srel=xml(items[relpart(part)])
        lr=next(n for n in srel if n.get('Type','').endswith('/slideLayout'));lr.set('Target',pp.relpath(lname,pp.dirname(part)));items[relpart(part)]=dump(srel)
        page=xml(items[part]);cs=page.find(tag(P,'cSld'));bg=cs.find(tag(P,'bg'))
        if bg is not None:cs.remove(bg)
        page.attrib.pop('showMasterSp',None)
        tree=cs.find(tag(P,'spTree'));used=set();page_map=[]
        for shape,el in zip(sl.shapes,[c for c in tree if c.tag not in [tag(P,'nvGrpSpPr'),tag(P,'grpSpPr'),tag(P,'extLst')]]):
            ph=el.find('./*/'+tag(P,'nvPr')+'/'+tag(P,'ph'));hit=None
            if ph is not None:
                st=shape.placeholder_format.type
                def family(t):
                    return 'title' if int(t) in (1,3) else 'body' if int(t) in (2,4,7) else str(int(t))
                options=[q for q in layout.placeholders if q.placeholder_format.idx not in used and family(q.placeholder_format.type)==family(st)]
                if options:hit=next((q for q in options if q.placeholder_format.idx==shape.placeholder_format.idx),options[0])
            if hit is not None:
                t=hit._element.find('./*/'+tag(P,'nvPr')+'/'+tag(P,'ph'));ph.attrib.clear();ph.attrib.update(t.attrib);used.add(hit.placeholder_format.idx)
                tr=el.find('./'+tag(P,'spPr')+'/'+tag(A,'xfrm'))
                if tr is not None:tr.getparent().remove(tr)
                for rp in el.iter():
                    if rp.tag in (tag(A,'rPr'),tag(A,'defRPr'),tag(A,'endParaRPr')):
                        rp.attrib.pop('sz',None)
                        for child in list(rp):
                            if child.tag in [tag(A,q) for q in ('latin','ea','cs','solidFill')]:rp.remove(child)
            else:
                if ph is not None:ph.getparent().remove(ph)
                geometry(shape,el,(donor.slide_width,donor.slide_height),(model.slide_width,model.slide_height),frame if not shape.is_placeholder else None)
                if frame and not shape.is_placeholder and bbox(shape):fits[-1]["objects"].append({"id":shape.shape_id,"name":shape.name,"before_emu":bbox(shape)})
            page_map.append({'shape':shape.shape_id,'placeholder':hit.placeholder_format.idx if hit is not None else None})
        items[part]=dump(page);mapping.append({'slide':i,'source_part':part,'layout':layout.name,'target_part':lname,'objects':page_map})
    size=doc.find(tag(P,'sldSz'));size.set('cx',str(model.slide_width));size.set('cy',str(model.slide_height))
    items[pres]=dump(doc);items[relpart(pres)]=dump(rel);items['[Content_Types].xml']=dump(incoming.tct)
    savezip(items,out/'presentation.pptx');write(out/'slide-map.json',mapping)
    readbacks(Presentation(out/'presentation.pptx'),fits);write(out/'content-fit.json',fits)
    write(out/'edit-log.json',{'original':p['starting_deck'],'sha256':digest(src),'template':p['template'],'template_sha256':digest(template),'slides':mapping})
    return {'editable':'presentation.pptx','pages':len(mapping),'imported_template_parts':len(incoming.names)}
