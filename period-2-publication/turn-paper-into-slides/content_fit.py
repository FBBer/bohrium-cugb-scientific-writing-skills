"""Fit floating content into the real body placeholder or a supplied safe content region."""
from pptx.enum.shapes import PP_PLACEHOLDER
TYPES=(PP_PLACEHOLDER.BODY,PP_PLACEHOLDER.OBJECT,PP_PLACEHOLDER.SUBTITLE)
def bbox(shape):
    vals=(shape.left,shape.top,shape.width,shape.height)
    return tuple(int(v) for v in vals) if all(v is not None for v in vals) and vals[2]>0 and vals[3]>0 else None
def frame_for(slide,layout,setting,donor,model):
    if not setting or setting=='slide':return None
    if setting=='layout-body':
        options=[b for p in layout.placeholders if p.placeholder_format.type in TYPES for b in [bbox(p)] if b]
        if not options:raise ValueError('Target layout has no usable body frame. Supply an observed normalized content rectangle.')
        target=max(options,key=lambda v:v[2]*v[3])
    else:
        if not isinstance(setting,list) or len(setting)!=4:raise ValueError('Use layout-body or a normalized x,y,width,height content rectangle.')
        x,y,w,h=setting
        if min(x,y)<0 or min(w,h)<=0 or x+w>1.000001 or y+h>1.000001:raise ValueError('Content rectangle must fit the target slide.')
        target=tuple(round(k*v) for k,v in zip(setting,[model.slide_width,model.slide_height]*2))
    free=[bbox(s) for s in slide.shapes if not s.is_placeholder];free=[b for b in free if b]
    if not free:return None
    x0=min(x for x,y,w,h in free);y0=min(y for x,y,w,h in free)
    x1=max(x+w for x,y,w,h in free);y1=max(y+h for x,y,w,h in free)
    return (x0,y0,x1-x0,y1-y0),target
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
