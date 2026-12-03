"""Create a navigable PDF proof connecting real rendered locations to verified source excerpts and back."""
from collections import defaultdict
from pathlib import Path
import re
import fitz
from casework import write

def normal(text):return re.sub(r'\s+','',str(text)).casefold()
def words(text,n=30):
    text=' '.join(str(text).split())
    return [text[j:j+n] for j in range(0,len(text),n)] or ['']

def lines_for_card(value,width,count):
    lines=words(value,width)
    if len(lines)>count:lines=lines[:count];lines[-1]=lines[-1][:-1]+'…'
    return lines

def probes(plan,ledger):
    selectors=plan.get('proof_links') or []
    if selectors:
        return [{**s,'refs':[r for r in ledger if all(r.get(k)==s['source'].get(k) for k in ('file','loc')) and r.get('match')=='located excerpt']} for s in selectors]
    entries=[]
    for i,s in enumerate(plan.get('slides',[]),1):entries.append((i,s.get('title',''),s.get('sources',[])))
    for node in plan.get('nodes',[]):entries.append((1,node.get('label',''),node.get('sources',[])))
    for change in plan.get('edits',[]):
        if change.get('target')!='notes':entries.append((change.get('slide',1),change.get('text',''),change.get('sources',[])))
    if not entries and plan.get('title'):entries.append((1,plan['title'],plan.get('sources',[])))
    result=[]
    for n,label,refs in entries:
        actual=[r for r in ledger if r.get('match')=='located excerpt' and any((r['file'],r['loc'])==(v.get('file'),v.get('loc')) for v in refs)]
        if label and actual:result.append({'page':n,'label':label,'refs':actual[:1]})
    return result

def select(page,spec):
    text=spec['label']
    if spec.get('box'):
        x0,y0,x1,y1=spec['box']
        if not 0<=x0<x1<=1 or not 0<=y0<y1<=1:raise ValueError('Evidence boxes use normalized page coordinates.')
        r=fitz.Rect(x0*page.rect.width,y0*page.rect.height,x1*page.rect.width,y1*page.rect.height)
        if not spec.get('visual') and normal(text) not in normal(page.get_textbox(r)):return None
        return r
    hits=page.search_for(text)
    if len(hits)==1:return hits[0]
    # Text split across lines or CJK/Latin font runs may require looking at a single rendered block.
    matches=[]
    for block in page.get_text('blocks'):
        if len(block)>4 and isinstance(block[4],str) and normal(text) in normal(block[4]):matches.append(fitz.Rect(block[:4]))
    return matches[0] if len(matches)==1 else None

def native_boxes(path):
    if path.suffix.lower()!='.svg':return {}
    from lxml import etree
    tree=etree.parse(str(path),etree.XMLParser(resolve_entities=False,no_network=True));root=tree.getroot()
    view=[float(x) for x in re.split(r'[ ,]+',root.get('viewBox','').strip()) if x]
    if len(view)!=4 or min(view[2:])<=0:return {}
    vx,vy,w,h=view;regions={}
    for group in root.xpath('//*[local-name()="g"][@id]'):
        rect=group.xpath('./*[local-name()="rect"]')
        if len(rect)!=1 or any(a.get('transform') for a in [group,*group.iterancestors()]):continue
        try:
            x,y,rw,rh=[float(rect[0].get(k,'0')) for k in ('x','y','width','height')]
        except ValueError:continue
        if rw>0 and rh>0:regions[group.get('id')]=[(x-vx)/w,(y-vy)/h,(x+rw-vx)/w,(y+rh-vy)/h]
    return regions

def make(root,work,stage,plan,product,rendered,ledger):
    if not rendered:return []
    dest=stage if plan.get('deliver_proof') else work
    doc=fitz.open(stage/rendered['pdf']);base=len(doc);records=[];skipped=[]
    native=native_boxes(stage/product['editable'])
    for s in probes(plan,ledger):
        n=s['page'];refs=s['refs'];label=s['label']
        if not refs or type(n)!=int or not 1<=n<=base:skipped.append({'label':label,'reason':'missing source or page'});continue
        target=s.get('object_id')
        if target and target not in native:skipped.append({'label':label,'reason':'native object ID unavailable'});continue
        if target:s={**s,'box':native[target]}
        r=select(doc[n-1],s)
        if r is None:skipped.append({'label':label,'reason':'missing or ambiguous rendered location'});continue
        records.append({'page':n,'label':label,'object_id':target,'points':list(r),'source':{k:refs[0][k] for k in ('file','loc','quote')}})
    fontfile=None
    try:
        from fonts import choose
        fontfile=choose()[1]
    except (ImportError,OSError):pass
    per_page=4
    for start in range(0,len(records),per_page):
        count=min(per_page,len(records)-start)
        p=doc.new_page(width=640,height=100+count*170)
        face='china-s'
        if fontfile:
            try:p.insert_font(fontname='CardFont',fontfile=fontfile);face='CardFont'
            except (RuntimeError,ValueError):pass
        p.insert_text((38,43),'原文证据',fontname=face,fontsize=23,color=(.1,.21,.22))
        for j,rec in enumerate(records[start:start+per_page]):
            no=start+j+1;y=65+j*170;r=fitz.Rect(32,y,608,y+160)
            p.draw_rect(r,color=(.65,.73,.73),fill=(.97,.98,.98),width=.65)
            p.insert_text((45,y+23),f'{no:02}   第 {rec["page"]} 页 · 点此返回原图',fontname=face,fontsize=12,color=(.12,.34,.35))
            src=rec['source'];label=rec['label']+(' · '+rec['object_id'] if rec.get('object_id') else '')
            def field(value,y0,size,limit,maximum,ink):
                for k,line in enumerate(lines_for_card(value,limit,maximum)):
                    p.insert_text((45,y+y0+k*(size+3)),line,fontname=face,fontsize=size,color=ink)
            field(label,46,16,34,2,(.08,.18,.19))
            field(src['file']+'  '+src['loc'],83,12,43,2,(.22,.33,.34))
            field(src['quote'],114,13,40,3,(.10,.14,.15))
            rec['index_page']=p.number+1;rec['index_y']=y;rec['return_box']=[r.x0,r.y0,r.x1,r.y1]
    for number,rec in enumerate(records,1):
        anchor=doc[rec['page']-1];r=fitz.Rect(rec['points']) & anchor.rect
        anchor.draw_line((r.x0,r.y1),(r.x1,r.y1),color=(.0,.43,.49),width=.8)
        anchor.insert_link({'kind':fitz.LINK_GOTO,'from':r,'page':rec['index_page']-1,'to':fitz.Point(30,rec['index_y'])})
        doc[rec['index_page']-1].insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(rec['return_box']),'page':rec['page']-1,'to':r.tl})
    pdf=dest/'linked-proof.pdf'
    if fontfile:
        try:doc.subset_fonts()
        except (RuntimeError,AttributeError):pass
    doc.save(pdf,garbage=3,deflate=True);doc.close()
    with fitz.open(pdf) as check:
        links=sum(len(p.get_links()) for p in check)
        if links<2*len(records):raise ValueError('Reopened PDF lost evidence navigation.')
    write(dest/'linked-proof.json',{'original_pages':base,'matched':records,'unresolved':skipped,'reopened_links':links})
    return [f'Evidence link unresolved: {x["label"]} ({x["reason"]}).' for x in skipped] if plan.get('proof_links') else []
