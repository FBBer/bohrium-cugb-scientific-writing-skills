"""Build a source-addressed graphical abstract for an explicitly paired comparison."""
from decimal import Decimal,InvalidOperation
from collections import OrderedDict
from statistics import mean
from xml.etree import ElementTree as ET
import math
from casework import write
from evidence import digest,inside
from fonts import choose
from source_draft import Records

EMPTY={'','na','n/a','nan','null','—','–','..'}

def scalar(value):
    token=str(value if value is not None else '').strip().replace('−','-')
    if token.casefold() in EMPTY:return None
    try:result=Decimal(token)
    except InvalidOperation as e:raise ValueError(f'Original reading {token!r} is not numeric.') from e
    if not result.is_finite():raise ValueError('Non-finite reading in the supplied table.')
    return result

def collect(root,cfg):
    t=Records(root,cfg['file'],cfg.get('sheet'),cfg.get('header_row',1))
    p,c,y=(cfg[k] for k in ('pair','condition','y'))
    base,target=cfg['levels']; pairs=OrderedDict();excluded=[];found=set()
    for n,row in t.rows:
        group=str(row[c]).strip() if row[c] is not None else ''
        if group not in (base,target):
            excluded.append({'row':n,'condition':group});continue
        ident=str(row[p]).strip() if row[p] is not None else ''
        if not ident:raise ValueError(f'Empty pair identity on source row {n}.')
        found.add(group);values=pairs.setdefault(ident,{})
        if group in values:raise ValueError(f'Multiple original records for {ident} / {group}. Supply distinct paired IDs.')
        value=scalar(row[y])
        values[group]={'value':value,'row':n,'locator':t.ref(n,y,row[y])['loc'],'original':row[y]}
    if len(found)!=2:raise ValueError('Both nominated levels must occur in the original material.')
    entries=[]
    for key,pair in pairs.items():
        readings=[pair.get(base),pair.get(target)]
        change=readings[1]['value']-readings[0]['value'] if all(item is not None and item['value'] is not None for item in readings) else None
        entries.append({'pair':key,'before':readings[0],'after':readings[1],'difference':change})
    changes=[p['difference'] for p in entries if p['difference'] is not None]
    if not changes:raise ValueError('The source has no complete pairs for the requested comparison.')
    return entries,changes,excluded

def fmt(value):
    if value==0:return '0'
    return format(Decimal(value),'.6g').replace('-','−')

def signed(x):
    return ('+' if x>0 else '')+fmt(x)

def ticks(lo,hi,number=5):
    if lo==hi:
        pad=max(abs(lo)*.1,.5);lo-=pad;hi+=pad
    else:
        pad=(hi-lo)*.07;lo-=pad;hi+=pad
    target=(hi-lo)/number
    scale=10**math.floor(math.log10(target))
    step=scale*next(n for n in (1,2,2.5,5,10) if n*scale>=target*(1-1e-12))
    a=math.floor(lo/step);b=math.ceil(hi/step)
    return a*step,b*step,[j*step for j in range(a,b+1)]

def digest_rows(entries):
    def copy(row):
        if row is None:return None
        return {**row,'value':str(row['value']) if row['value'] is not None else None}
    return [{'pair':a['pair'],'before':copy(a['before']),'after':copy(a['after']),'difference':str(a['difference']) if a['difference'] is not None else None} for a in entries]

def build(plan,root,out):
    from diagram import NS,add,label,line,wrap
    cfg=plan['paired_abstract']
    entries,changes,excluded=collect(root,cfg)
    base,target=cfg['levels'];cn=cfg.get('language')!='en';suffix=' '+cfg['unit'] if cfg.get('unit') else ''
    speak=lambda zh,en:zh if cn else en
    wide=1000;titles=wrap(plan['title'],(wide-68)/28);space=33*(len(titles)-1)
    detailed=len(entries)<=15
    row_height=34 if detailed else 35
    chart_top=197+space;bottom=chart_top+max(4,len(entries) if detailed else 5)*row_height
    h=bottom+116;paper=plan.get('width_mm',180)
    doc=ET.Element(f'{{{NS}}}svg',{'width':f'{paper}mm','height':f'{paper*h/wide:.3f}mm','viewBox':f'0 0 {wide} {h}',
        'font-family':choose(plan.get('font'))[0],'fill':'black'})
    add(doc,'rect',x=0,y=0,width=wide,height=h,fill='white')
    for i,text in enumerate(titles):label(doc,32,39+33*i,text,27,weight='bold')
    effect=mean(changes); positives=sum(x>0 for x in changes);negatives=sum(x<0 for x in changes);zeros=sum(x==0 for x in changes)
    add(doc,'rect',x=32,y=66+space,width=936,height=65,rx=5,fill='#e9f3f4')
    label(doc,49,93+space,speak('平均配对差','Mean paired difference'),16,weight='bold')
    precision=max(1,*[-v['value'].as_tuple().exponent for e in entries for v in (e['before'],e['after']) if v and v['value'] is not None])
    shown=effect.quantize(Decimal(1).scaleb(-min(precision,6)))
    rendered=('+' if shown>0 else '')+format(abs(shown),'f')
    if shown<0:rendered='−'+rendered
    label(doc,49,117+space,rendered+suffix,22,weight='bold')
    label(doc,956,96+space,str(target)+' − '+str(base),16,'end',weight='bold')
    label(doc,956,119+space,speak(f'{len(changes)} 对完整 · {len(entries)-len(changes)} 对缺配',f'{len(changes)} complete · {len(entries)-len(changes)} incomplete'),15,'end')
    mm=add(doc,'g',id='axis-and-scope');start=add(doc,'g',id='paired-marks')
    def axis(x0,x1,title,lim,zero=False):
        a,b,ts=lim
        f=lambda v:x0+(float(v)-a)*(x1-x0)/(b-a)
        label(mm,x0,169+space,title,18,weight='bold')
        for t in ts:
            x=f(t);line(mm,x,chart_top-4,x,bottom,stroke='#8c9fa9' if zero and t==0 else '#d9e5e8',
                stroke_width=1.9 if zero and t==0 else 1)
            label(mm,x,bottom+21,fmt(round(t,10)) if abs(t)<1e8 else f'{t:.2g}',14,'middle')
        line(mm,x0,bottom,x1,bottom,stroke='black',stroke_width=1.35)
        return f
    sample=[float(q['value']) for e in entries for q in (e['before'],e['after']) if q and q['value'] is not None]
    ds=[float(x) for x in changes]
    if detailed:
        label(mm,35,169+space,cfg['pair_caption'],16,weight='bold')
        xvalue=axis(165,554,speak('两组原始读数','Observed values')+(' ('+cfg['unit']+')' if cfg.get('unit') else ''),ticks(min(sample),max(sample)))
        xdelta=axis(644,949,speak('逐对差值','Within-pair difference')+(' ('+cfg['unit']+')' if cfg.get('unit') else ''),ticks(min([0,*ds]),max([0,*ds])),True)
        for i,entry in enumerate(entries,1):
            y=chart_top+(i-.45)*row_height
            g=add(start,'g',id=f'pair-{i}')
            name=' '.join(entry['pair'].split());bits=wrap(name,15/0.75)
            label(g,35,y+5,bits[0]+('…' if len(bits)>1 else ''),15)
            add(g,'title').text=name
            sides=[v['value'] if v else None for v in (entry['before'],entry['after'])]
            a,b=(xvalue(v) if v is not None else None for v in sides)
            if a is not None and b is not None:line(g,a,y,b,y,stroke='#7d909b',stroke_width=1.6)
            if a is not None:add(g,'circle',cx=a,cy=y,r=5.1,fill='#24687d',stroke='black',stroke_width=.8)
            if b is not None:add(g,'path',d=f'M{b} {y-6} l6 6 -6 6 -6 -6 z',fill='none',stroke='#a55d26',stroke_width=2)
            d=entry['difference']
            if d is None:label(g,950,y+5,speak('缺配','incomplete'),13,'end',fill='#465b62')
            else:
                z=xdelta(0);end=xdelta(d);lo,hi=sorted((z,end))
                if lo==hi:add(g,'circle',cx=z,cy=y,r=3.7,fill='#354b58')
                else:add(g,'rect',x=lo,y=y-6,width=hi-lo,height=12,rx=1,fill='#a55d26' if d<0 else '#24687d')
                label(g,end+(8 if d>=0 else -8),y+5,signed(d),14,'start' if d>=0 else 'end')
        y=bottom+49
        add(mm,'circle',cx=42,cy=y-4,r=5,fill='#24687d',stroke='black')
        label(mm,55,y,base,15)
        x=60+max(90,len(base)*10)
        add(mm,'path',d=f'M{x} {y-10} l6 6 -6 6 -6 -6 z',fill='none',stroke='#a55d26',stroke_width=2)
        label(mm,x+13,y,target,15)
    else:
        xdelta=axis(97,928,speak('逐对差值分布','Distribution of within-pair differences')+(' ('+cfg['unit']+')' if cfg.get('unit') else ''),ticks(min([0,*ds]),max([0,*ds])),True)
        for i,d in enumerate(changes,1):
            x=xdelta(d); yy=chart_top+27+((i*47)%11)*9
            mark=add(start,'circle',id=f'difference-{i}',cx=x,cy=yy,r=3.3,fill='#a55d26' if d<0 else '#24687d',fill_opacity=.52)
            add(mark,'title').text=signed(d)
        label(mm,35,bottom+48,speak(f'{negatives} 对下降 · {zeros} 对不变 · {positives} 对上升',f'{negatives} decreased · {zeros} unchanged · {positives} increased'),15)
    line(doc,32,h-43,967,h-43,stroke='#d9e5e8')
    scope=speak('按原表完整配对计算，缺配未纳入均值','Mean uses complete pairs in the original table.')
    if excluded:scope+=speak(f' · 其他组 {len(excluded)} 行',f' · {len(excluded)} rows outside selected levels')
    label(doc,32,h-19,scope,14)
    label(doc,968,h-19,inside(root,cfg['file']).name,13,'end')
    ET.ElementTree(doc).write(out/'figure.svg',encoding='utf-8',xml_declaration=True)
    write(out/'paired-data-map.json',{'file':cfg['file'],'sha256':digest(inside(root,cfg['file'])),'unit':cfg.get('unit'),'levels':[base,target],
        'definition':target+' minus '+base,'rows':digest_rows(entries),'mean':str(effect),'complete':len(changes),'incomplete':len(entries)-len(changes),'excluded':excluded})
    write(out/'figure-plan.json',plan)
    return {'editable':'figure.svg','complete_pairs':len(changes),'incomplete_pairs':len(entries)-len(changes),'data_map':'paired-data-map.json'}
