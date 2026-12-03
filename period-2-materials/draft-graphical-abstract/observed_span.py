"""Render an editable graphical abstract whose main result is the measured series."""
import csv,math
from xml.etree import ElementTree as ET
from casework import write
from evidence import digest,inside
from fonts import choose

MISSING={'','na','n/a','nan','null','—','–','..'}

def observation(value):
    if value is None or value.strip().lower() in MISSING:return None
    item=float(value.strip().replace('−','-'))
    if not math.isfinite(item):raise ValueError('A source value is non-finite.')
    return item

def build(plan,root,out):
    from diagram import NS,add,label,line,wrap
    cfg=plan['inset'];path=inside(root,cfg['file'])
    with path.open(encoding='utf-8-sig',newline='') as stream:
        header=int(cfg.get('header_row',1))-1
        for _ in range(header):next(stream,None)
        reader=csv.DictReader(stream,delimiter=cfg.get('delimiter',','))
        data=[]
        for row in reader:
            x=observation(row[cfg['x']]);y=observation(row[cfg['y']])
            if x is None:raise ValueError('Every inset record needs its original x coordinate.')
            data.append((x,reader.line_num+header,y))
    data.sort(key=lambda row:(row[0],row[1]))
    valid=[r for r in data if r[2] is not None]
    if not valid:raise ValueError('The source contains no numeric observations.')
    start,stop=data[0][0],data[-1][0]
    lo=min(valid,key=lambda r:r[2]);hi=max(valid,key=lambda r:r[2])
    ymin,ymax=lo[2],hi[2]
    pad=(ymax-ymin)*.12 if ymax!=ymin else max(.5,abs(ymin)*.1)
    zh=cfg.get('language')!='en';wide=870;hunit=18
    headings=wrap(plan['title'],(wide-68)/29)
    h=478+33*(len(headings)-1)
    W=plan.get('width_mm',180)
    svg=ET.Element('{'+NS+'}svg',{'width':f'{W}mm','height':f'{W*h/wide:.3f}mm','viewBox':f'0 0 {wide} {h}','font-family':choose(plan.get('font'))[0],'fill':'black'})
    add(svg,'rect',x=0,y=0,width=wide,height=h,fill='white')
    for i,s in enumerate(headings):label(svg,28,42+33*i,s,27,weight='bold')
    shift=33*(len(headings)-1);chart_top=111+shift;left=87;right=601;bottom=364+shift
    range_low,range_high=ymin-pad,ymax+pad
    def coords(x,y):
        xx=left+(right-left)*((x-start)/(stop-start) if stop!=start else .5)
        yy=bottom-(bottom-chart_top)*(y-range_low)/(range_high-range_low)
        return xx,yy
    g=add(svg,'g',id='measured-series')
    label(g,28,80+shift,cfg['ylabel'],hunit,weight='bold')
    if ymin==ymax:tick_vals=[ymin]
    else:
        interval=(ymax-ymin)/5
        base=10**math.floor(math.log10(interval));multiple=next(k for k in (10,5,2,1) if k*base<=interval)
        step=base*multiple
        tick_vals=[i*step for i in range(math.ceil(range_low/step),math.floor(range_high/step)+1)]
    for y in tick_vals:
        _,yy=coords(start,y);line(g,left,yy,right,yy,stroke='#d5e0e3',stroke_width=.9)
        label(g,left-9,yy+5,format(y,'.6g'),15,'end')
    line(g,left,chart_top,left,bottom,stroke='black');line(g,left,bottom,right,bottom,stroke='black')
    ticks=sorted({start,stop}|({data[len(data)//2][0]} if len(data)>5 else set()))
    for x in ticks:
        xx,_=coords(x,ymin);line(g,xx,bottom,xx,bottom+4,stroke='black')
        label(g,xx,bottom+23,format(x,'.8g'),15,'middle')
    label(g,(left+right)/2,bottom+50,cfg['xlabel'],17,'middle')
    previous=None;mapping=[]
    for x,row,y in data:
        entry={'file':cfg['file'],'row':row,'x':x,'y':y}
        if y is None:previous=None;mapping.append(entry);continue
        point=coords(x,y)
        if previous is not None:line(g,*previous,*point,stroke='#205d70',stroke_width=2.7)
        previous=point;eid=f'inset-row-{row}';entry['id']=eid
        add(g,'circle',id=eid,cx=point[0],cy=point[1],r=2.1 if len(valid)>36 else 4.1,fill='#205d70',stroke='#173640',stroke_width=.7)
        mapping.append(entry)
    meta=add(svg,'g',id='observed-extrema')
    if (lo[0],lo[1])==(hi[0],hi[1]):
        card=[('观测值' if zh else 'Observed level',lo,'#eaf3f5')]
    else:
        card=[('最低实测值' if zh else 'Observed minimum',lo,'#eaf3f5'),('最高实测值' if zh else 'Observed maximum',hi,'#f6efe3')]
    for i,(ttl,(x,row,y),fill) in enumerate(card):
        yy=chart_top+i*113
        add(meta,'rect',x=635,y=yy,width=205,height=96,rx=4,fill=fill)
        label(meta,650,yy+24,ttl,15,weight='bold')
        label(meta,650,yy+54,format(y,'.7g')+(' '+cfg['unit'] if cfg.get('unit') else ''),23,weight='bold')
        label(meta,650,yy+78,format(x,'.7g')+' · '+('原表第 '+str(row)+' 行' if zh else 'Row '+str(row)),13)
        xx,py=coords(x,y);add(g,'circle',cx=xx,cy=py,r=6,fill='none',stroke='black',stroke_width=1.35)
    line(svg,28,h-46,841,h-46,stroke='#d5e0e3')
    validcount=len(valid);missing=len(data)-validcount
    foot=(f'{validcount} 个有效观测，{missing} 个缺测' if zh else f'{validcount} observed · {missing} missing')
    label(svg,28,h-20,foot,15)
    file_lines=wrap(path.name,(wide/2-30)/13)
    label(svg,839,h-20,('…'+file_lines[-1] if len(file_lines)>1 else path.name),13,'end')
    ET.ElementTree(svg).write(out/'figure.svg',encoding='utf-8',xml_declaration=True)
    write(out/'inset-data-map.json',mapping)
    write(out/'observed-summary.json',{'minimum':{'row':lo[1],'x':lo[0],'value':lo[2]},'maximum':{'row':hi[1],'x':hi[0],'value':hi[2]},'valid':validcount,'missing':missing,'source':cfg['file'],'sha256':digest(path)})
    write(out/'figure-plan.json',plan)
    return {'editable':'figure.svg','observed':validcount,'missing':missing}
