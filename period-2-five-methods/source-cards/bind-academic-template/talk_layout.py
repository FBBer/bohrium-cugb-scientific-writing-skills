"""Plan evidence-first slide space and allocate a reproducible oral presentation clock."""
import csv, math
from copy import deepcopy
from fractions import Fraction
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def allocate(slides,total):
    if type(total) is not int or total<0:raise ValueError('The total presentation time is a non-negative integer in seconds.')
    implicit=[];base=0;weights={}
    for i,s in enumerate(slides):
        if 'seconds' in s:
            sec=s['seconds']
        else:
            sec=s.get('minimum_seconds',0);weight=Fraction(str(s.get('weight',1)))
            if weight<=0:raise ValueError('Each flexible slide needs a positive weight.')
            weights[i]=weight;implicit.append(i)
        if type(sec) is not int or sec<0:raise ValueError('Slide durations and minima must be non-negative whole seconds.')
        s['seconds']=sec;base+=sec
    left=total-base
    if left<0 or (not implicit and left):raise ValueError('Fixed durations and minima cannot fit the time budget.')
    if not implicit:return
    pool=sum(weights.values());shares={i:Fraction(left)*weights[i]/pool for i in implicit}
    floors={i:int(v) for i,v in shares.items()}
    for i in implicit:slides[i]['seconds']+=floors[i]
    order=sorted(implicit,key=lambda i:(-(shares[i]-floors[i]),i))
    for i in order[:left-sum(floors.values())]:slides[i]['seconds']+=1

def prepare(plan,mode):
    p=deepcopy(plan)
    if p.get('starting_deck'):return p
    slides=p['slides']
    if mode=='story' and 'duration_seconds' in p:allocate(slides,p['duration_seconds'])
    for s in slides:
        card=s.get('exhibit')
        if not card:continue
        if not card.get('heading') or not card.get('takeaway'):raise ValueError('Each exhibit needs its scientific label and takeaway.')
        if s.get('body') and not s.get('body_box'):s['body_box']=[.065,.24,.51,.54]
        for key in ('picture','chart','table'):
            if s.get(key):s[key].setdefault('box',[.065,.255,.52,.53])
    return p

def exhibit(slide,prs,s):
    from slides import add_text,box
    card=s.get('exhibit')
    if not card:return
    region=card.get('box',[.62,.24,.325,.58])
    x,y,w,h=region;anchor=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*box(prs,region))
    anchor.name='Evidence reading panel';anchor.fill.solid();anchor.fill.fore_color.rgb=RGBColor.from_string('E2F0EF');anchor.line.fill.background()
    def text(key,value,dy,dh,size,bold=False):
        sh=add_text(slide,prs,[x+.014,y+h*dy,w-.028,h*dh],value,size,key)
        for para in sh.text_frame.paragraphs:
            para.font.bold=bold;para.font.color.rgb=RGBColor.from_string('163539')
    text('Evidence heading',card['heading'],.035,.14,14,True)
    text('Evidence takeaway',card['takeaway'],.22,.42,card.get('takeaway_pt',22),True)
    if card.get('scope'):text('Scope of evidence',card['scope'],.68,.29,card.get('scope_pt',14))
def cues(plan,out):
    target=out/'rehearsal.tsv';t=0
    with target.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['slide','start_s','end_s','title','audience','speaker_cue','transition','anticipated_question','sources'])
        for n,s in enumerate(plan['slides'],1):
            stop=t+s.get('seconds',0);refs=' | '.join(str(r['file'])+' '+str(r.get('loc','')) for r in s.get('sources',[]))
            w.writerow([n,t,stop,s['title'],plan.get('audience',''),s.get('notes',''),s.get('transition',''),s.get('qa',''),refs]);t=stop

def cue_label(slide,prs,start,end,cue):
    from slides import add_text
    def clock(v):
        m,s=divmod(int(v),60)
        return f'{m:02d}:{s:02d}'
    shape=add_text(slide,prs,[.065,.842,.89,.056],clock(start)+'–'+clock(end)+'   '+cue,15,'Rehearsal timing cue')
    for para in shape.text_frame.paragraphs:
        para.font.bold=True;para.font.color.rgb=RGBColor.from_string('245B64')
