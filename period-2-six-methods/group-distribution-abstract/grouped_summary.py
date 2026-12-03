"""Render independent group distributions and disclose the observed scope."""
from collections import defaultdict
from xml.etree import ElementTree as ET
from math import floor,ceil,log10
from statistics import median
from casework import write
from evidence import inside,digest
from source_draft import Records,infer_title,require_text
from fonts import choose

def quantile(values,p):
    k=(len(values)-1)*p
    lo=floor(k)
    return values[lo]+(k-lo)*(values[ceil(k)]-values[lo])

def evaluate(root,settings):
    from observed_span import observation
    file=settings['file'];tab=Records(root,file,settings.get('sheet'),settings.get('header_row',1))
    group,value=settings['group'],settings['reading'];groups=defaultdict(list)
    for n,r in tab.rows:
        key=require_text(r[group],f'group membership at original row {n}')
        v=r[value]
        read=observation(str(v) if v is not None else None)
        groups[key].append({'row':n,'loc':tab.ref(n,value,v)['loc'],'measurement':read,'raw':v})
    if not any(r['measurement'] is not None for g in groups.values() for r in g):raise ValueError('Source has no valid observations.')
    return groups

def draft(root,opts):
    if not opts.source or not opts.series or not opts.y:raise ValueError('Independent groups require --source, --series and --y.')
    t=Records(root,opts.source,opts.sheet,opts.header_row)
    if opts.series==opts.y or not all(h in t.headers for h in (opts.series,opts.y)):raise ValueError('Use distinct original grouping and measurement columns.')
    config={**t.data_spec(),'group':opts.series,'reading':opts.y,'unit':opts.unit,
            'label':opts.y_label or opts.y,'language':opts.language}
    data=evaluate(root,config)
    sources=[t.header_ref(opts.series),t.header_ref(opts.y)]
    for rows in data.values():
        good=next((r for r in rows if r['measurement'] is not None),None)
        if good:sources.append(t.ref(good['row'],opts.y,good['raw']))
    return {'title':infer_title(root,t.name.rsplit('.',1)[0]),'grouped_distribution':config,'sources':sources},[t.name],['Check the original sample units, grouping keys and missing observations.']

def render(plan,root,out):
    from diagram import NS,add,label,line,wrap
    cfg=plan['grouped_distribution'];groups=evaluate(root,cfg);cn=cfg.get('language')!='en'
    desc=lambda z,e:z if cn else e
    obs=[r['measurement'] for g in groups.values() for r in g if r['measurement'] is not None]
    a,b=min(obs),max(obs)
    scale=(b-a) or max(abs(a)*.1,1)
    target=scale/5;ten=10**floor(log10(target));step=ten*next(k for k in (1,2,2.5,5,10) if k*ten>=target*(1-1e-10))
    lo=floor((a-.06*scale)/step);hi=ceil((b+.06*scale)/step)
    low,high=lo*step,hi*step
    wide=1050;title=wrap(plan['title'],(wide-70)/28);ext=32*(len(title)-1)
    left,right,top=235,846,139+ext
    size=56;bottom=top+size*len(groups)
    height=bottom+94;mm=plan.get('width_mm',180)
    doc=ET.Element(f'{{{NS}}}svg',{'width':f'{mm}mm','height':f'{mm*height/wide:.3f}mm','viewBox':f'0 0 {wide} {height}',
        'font-family':choose(plan.get('font'))[0],'fill':'black'})
    add(doc,'rect',x=0,y=0,width=wide,height=height,fill='white')
    for j,s in enumerate(title):label(doc,30,42+j*32,s,28,weight='bold')
    subtitle=desc(f'{len(groups)} 个独立分组，{len(obs)} 个有效观测',f'{len(groups)} independent groups · {len(obs)} observed values')
    label(doc,30,77+ext,subtitle,17)
    x=lambda n:left+(n-low)*(right-left)/(high-low)
    number=lambda n:format(n,'.6g').replace('-','−')
    label(doc,30,116+ext,desc('分组','Group'),16,weight='bold')
    label(doc,left,116+ext,desc('原始观测与四分位区间','Observations and interquartile ranges'),16,weight='bold')
    label(doc,1020,116+ext,desc('中位数 · n','Median · n'),16,'end',weight='bold')
    for k in range(lo,hi+1):
        q=k*step;xx=x(q)
        line(doc,xx,top-6,xx,bottom,stroke='#d8e3e6',stroke_width=1)
        label(doc,xx,bottom+22,number(round(q,10)),14,'middle')
    line(doc,left,bottom,right,bottom,stroke='black',stroke_width=1.4)
    label(doc,(left+right)/2,bottom+48,cfg['label']+(' ('+cfg['unit']+')' if cfg.get('unit') else ''),16,'middle')
    colors=['#24697c','#af653c','#467255','#62578a','#854f64','#536c78']
    report=[]
    for k,(key,rows) in enumerate(groups.items()):
        y=top+(k+.5)*size
        g=add(doc,'g',id=f"group-{k+1}")
        names=wrap(key,19)
        for t,s in enumerate(names[:2]):label(g,30,y+(t-(min(2,len(names))-1)/2)*16+5,s+('…' if len(names)>2 and t==1 else ''),15)
        add(g,'title').text=key
        valid=sorted(r['measurement'] for r in rows if r['measurement'] is not None)
        missing=len(rows)-len(valid);color=colors[k%len(colors)]
        summary={'group':key,'n':len(valid),'missing':missing,'rows':rows}
        if valid:
            for idx,r in enumerate(rows):
                v=r['measurement']
                if v is None:continue
                off=((idx*43)%19)-9
                add(g,'circle',id=f'observation-{r["row"]}',cx=x(v),cy=y+off,r=2.5,fill=color,fill_opacity=.48)
            q1,med,q3=quantile(valid,.25),median(valid),quantile(valid,.75)
            line(g,x(q1),y+15,x(q3),y+15,stroke='black',stroke_width=2.7)
            add(g,'path',d=f'M{x(med)} {y+10} l5 5 -5 5 -5 -5 z',fill='white',stroke='black',stroke_width=1.45)
            sub=f'{number(med)} · {len(valid)}'
            summary.update(q1=q1,median=med,q3=q3,minimum=valid[0],maximum=valid[-1])
        else:sub=desc('无有效读数','No values')
        label(g,1020,y+5,sub,15,'end')
        if missing:label(g,1020,y+23,desc(f'{missing} 个缺测',f'{missing} missing'),13,'end',fill='#445560')
        report.append(summary)
    line(doc,30,height-31,1020,height-31,stroke='#d8e3e6')
    label(doc,30,height-9,desc('圆点为原始值，线段为 Q1 至 Q3，菱形为中位数','Dots: source readings · segment: Q1–Q3 · diamond: median'),13)
    label(doc,1020,height-9,inside(root,cfg['file']).name,13,'end')
    ET.ElementTree(doc).write(out/'figure.svg',encoding='utf8',xml_declaration=True)
    write(out/'group-data-map.json',{'source':cfg['file'],'sha256':digest(inside(root,cfg['file'])),'reading':cfg['reading'],'unit':cfg.get('unit'),'quantile':'linear interpolation on sorted data, (n−1)p','groups':report})
    write(out/'figure-plan.json',plan)
    return {'editable':'figure.svg','groups':len(groups),'observed':len(obs),'missing':sum(q['missing'] for q in report)}
