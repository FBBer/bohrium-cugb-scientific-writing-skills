"""Compose a quantitative graphical abstract around original observations and their scope."""
import csv, math
from xml.etree import ElementTree as ET
from casework import write
from evidence import inside
from diagram import add, label, line, NS, wrap
from relationship_view import chinese, text_lines
from fonts import choose

def dominant(plan,root,out):
    inset=plan['inset']; data=inside(root,inset['file']);marks=[]
    with data.open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.DictReader(stream,delimiter=inset.get('delimiter',','))
        for row in reader:
            x=float(row[inset['x']]); raw=row[inset['y']].strip()
            val=None if raw.casefold() in ('','na','n/a','nan') else float(raw)
            if not math.isfinite(x) or (val is not None and not math.isfinite(val)):raise ValueError('Non-finite data in graphical abstract.')
            marks.append((x,val,reader.line_num))
    valid=[v for x,v,r in marks if v is not None]
    if not valid:raise ValueError('No source observations for the main figure.')
    marks.sort(key=lambda z:z[0]); xs=[t[0] for t in marks]
    xmin,xmax=min(xs),max(xs); ymin,ymax=min(valid),max(valid)
    if xmin==xmax:xmin-=.5;xmax+=.5
    yr=(ymax-ymin)*.10 or max(abs(ymin)*.03,.5);ymin-=yr;ymax+=yr
    w=850; mm=plan.get('width_mm',180);xx0,xx1=86,477; y0,y1=126,328
    facts=plan['findings']; record=[]; zh=chinese(plan)
    titles=wrap(plan['title'],34); offset=(len(titles)-1)*26
    y0+=offset;y1+=offset
    sv=ET.Element('{'+NS+'}svg',{'width':f'{mm}mm','font-family':choose(plan.get('font'))[0],'fill':'black'})
    bg=add(sv,'rect',x=0,y=0,width=w,height=500,fill='white')
    for j,t in enumerate(titles):label(sv,26,36+26*j,t,24,weight='bold')
    label(sv,28,77+offset,inset['title'],17,weight='bold')
    label(sv,28,102+offset,inset['ylabel'],13)
    def X(n):return xx0+(n-xmin)*(xx1-xx0)/(xmax-xmin)
    def Y(n):return y1-(n-ymin)*(y1-y0)/(ymax-ymin)
    for v in [min(valid),(min(valid)+max(valid))/2,max(valid)] if max(valid)!=min(valid) else [min(valid)]:
        yy=Y(v);line(sv,xx0,yy,xx1,yy,stroke='#bac9ca',stroke_width=.8);label(sv,xx0-7,yy+4,format(v,'.5g'),12,'end')
    line(sv,xx0,y0,xx0,y1,stroke='black');line(sv,xx0,y1,xx1,y1,stroke='black')
    ticks=sorted(set(xs));ticks=ticks if len(ticks)<=6 else [ticks[0],ticks[len(ticks)//2],ticks[-1]]
    for tick in ticks:label(sv,X(tick),y1+18,format(tick,'.5g'),12,'middle')
    label(sv,(xx0+xx1)/2,y1+40,inset['xlabel'],15,'middle')
    group=add(sv,'g',id='source-observations');last=None
    for x,v,row in marks:
        ident=f'observation-{row}';record.append({'id':ident,'file':inset['file'],'row':row,'x':x,'y':v})
        if v is None:last=None;continue
        pt=X(x),Y(v)
        if last:line(group,*last,*pt,stroke='#25617d',stroke_width=3)
        add(group,'circle',id=ident,cx=pt[0],cy=pt[1],r=5,fill='#25617d',stroke='black')
        last=pt
    yy=79+offset
    for i,fact in enumerate(facts,1):
        gg=add(sv,'g',id=f'finding-{i}')
        yy+=text_lines(gg,535,yy,fact['role'],278,15,'bold')+5
        yy+=text_lines(gg,535,yy,fact['text'],278,17)+20
    line(sv,508,69+offset,508,max(yy-20,y1+23),stroke='#9cb6b8')
    end=max(yy,y1+62);cap=plan.get('caption','')
    if cap:end+=text_lines(sv,28,end,cap,790,13)
    end+=16;bg.set('height',str(end));sv.set('viewBox',f'0 0 {w} {end}');sv.set('height',f'{mm*end/w:.3f}mm')
    write(out/'inset-data-map.json',record)
    return sv,record
