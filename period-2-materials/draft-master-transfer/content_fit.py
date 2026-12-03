"""Fit floating content into the real body placeholder or a supplied safe content region."""
from pptx.enum.shapes import PP_PLACEHOLDER
TYPES=(PP_PLACEHOLDER.BODY,PP_PLACEHOLDER.OBJECT,PP_PLACEHOLDER.SUBTITLE)
def bbox(shape):
    vals=(shape.left,shape.top,shape.width,shape.height)
    return tuple(int(v) for v in vals) if all(v is not None for v in vals) and vals[2]>0 and vals[3]>0 else None
def placeholder_family(kind):
    if int(kind) in (1,3):return 'title'
    if int(kind) in (2,4,7,17):return 'body'
    return str(int(kind))

def match_placeholders(slide,layout):
    occupied=set();matches={}
    for shape in slide.shapes:
        if not shape.is_placeholder:continue
        old=shape.placeholder_format
        options=[q for q in layout.placeholders if q.placeholder_format.idx not in occupied
                 and placeholder_family(q.placeholder_format.type)==placeholder_family(old.type)]
        if options:
            hit=next((q for q in options if q.placeholder_format.idx==old.idx),options[0])
            matches[shape.shape_id]=hit;occupied.add(hit.placeholder_format.idx)
    return matches

def safe_frame(slide,layout,model,src_frame,matches):
    W,H=model.slide_width,model.slide_height;mx,my=round(.045*W),round(.047*H)
    x0,y0,x1,y1=mx,my,W-mx,H-my
    matched=[matches[s.shape_id] for s in slide.shapes if s.shape_id in matches
             and (not s.has_text_frame or s.text.strip())]
    footer_types={PP_PLACEHOLDER.FOOTER,PP_PLACEHOLDER.DATE,PP_PLACEHOLDER.SLIDE_NUMBER}
    reserved=matched+[p for p in layout.placeholders if p.placeholder_format.type in footer_types]
    obstacles=[]
    for p in reserved:
        rect=bbox(p)
        if not rect:continue
        x,y,w,h=rect
        a,b,c,d=max(x0,x-15000),max(y0,y-46000),min(x1,x+w+15000),min(y1,y+h+46000)
        if a<c and b<d:obstacles.append((a,b,c,d))
    xs=sorted({x0,x1,*[z for a,b,c,d in obstacles for z in (a,c)]})
    ys=sorted({y0,y1,*[z for a,b,c,d in obstacles for z in (b,d)]})
    from itertools import combinations
    candidates=[]
    _,_,source_w,source_h=src_frame
    for a,c in combinations(xs,2):
        if c-a<.18*W:continue
        for b,d in combinations(ys,2):
            if d-b<.17*H or any(a<r and x<c and b<v and y<d for x,y,r,v in obstacles):continue
            scale=min((c-a)/source_w,(d-b)/source_h)
            balance=abs((a+c)/2-W*.5)+abs((b+d)/2-H*.55)
            candidates.append(((scale,-balance,(c-a)*(d-b)),(a,b,c-a,d-b)))
    if not candidates:raise ValueError('The named target layout has no free usable region around its populated title or body. Choose a supported target layout or explicit region.')
    return max(candidates)[1]

def frame_for(slide,layout,setting,donor,model,matches=None):
    if not setting or setting=='slide':return None
    if matches is None:matches=match_placeholders(slide,layout)
    free=[bbox(s) for s in slide.shapes if not s.is_placeholder or setting=='layout-safe' and s.shape_id not in matches]
    free=[b for b in free if b]
    if not free:return None
    x0=min(x for x,y,w,h in free);y0=min(y for x,y,w,h in free)
    x1=max(x+w for x,y,w,h in free);y1=max(y+h for x,y,w,h in free)
    src=(x0,y0,x1-x0,y1-y0)
    if setting=='layout-safe':
        target=safe_frame(slide,layout,model,src,matches)
    elif setting=='layout-body':
        options=[b for p in layout.placeholders if p.placeholder_format.type in TYPES for b in [bbox(p)] if b]
        if not options:raise ValueError('Target layout has no usable body frame. Supply an observed normalized content rectangle.')
        target=max(options,key=lambda v:v[2]*v[3])
    else:
        if not isinstance(setting,list) or len(setting)!=4:raise ValueError('Use layout-safe, layout-body or a normalized x,y,width,height content rectangle.')
        x,y,w,h=setting
        if min(x,y)<0 or min(w,h)<=0 or x+w>1.000001 or y+h>1.000001:raise ValueError('Content rectangle must fit the target slide.')
        target=tuple(round(k*v) for k,v in zip(setting,[model.slide_width,model.slide_height]*2))
    return src,target
def readbacks(deck,records):
    byid=lambda slide:{s.shape_id:s for s in slide.shapes}
    for item in records:
        observed=byid(deck.slides[item['slide']-1])
        for r in item['objects']:
            clone=observed[r['id']]; bound=bbox(clone)
            r['after_emu']=bound
            if not bound:continue
            x,y,w,h=bound;tx,ty,tw,th=item['content_emu']
            r['inside_content']=x>=tx-3 and y>=ty-3 and x+w<=tx+tw+3 and y+h<=ty+th+3
            sw,sh=r['before_emu'][2:];r['aspect_error']=abs((w/h)/(sw/sh)-1)
            if not r['inside_content'] or r['aspect_error']>2e-5:raise ValueError('Content fit validation failed for '+clone.name)
