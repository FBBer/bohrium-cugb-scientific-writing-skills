"""Draw source-bound device, research and regulatory diagrams as one editable SVG."""
from collections import defaultdict
from math import isfinite
from xml.etree import ElementTree as XML
import re,unicodedata
from sources import write
from render import fonts

NS='http://www.w3.org/2000/svg'
XML.register_namespace('',NS)
PALETTE=['#c5e1ec','#f0d4a5','#c9dfbb','#dccce7','#f0c9c9','#c6e1d8']
STYLE={
    'flow':('', 'arrow','过程'), 'signal':('2 4','arrow','信号'),'transport':('', 'open','输送'),
    'return':('7 4','open','回流'),'increases':('', 'arrow','促进'),'inhibits':('', 'stop','抑制'),
    'association':('5 4',None,'相关'),'uncertain':('7 4','arrow','推测'),
    'binds':('',None,'结合'),'contains':('4 3',None,'包含'),'evidence':('2 4',None,'证据')
}

def add(parent,kind,**attrs):
    return XML.SubElement(parent,f'{{{NS}}}{kind}',{k.replace('_','-'):str(v) for k,v in attrs.items()})
def draw_line(parent,points,**attrs):
    return add(parent,'polyline',points=' '.join(f'{x:.2f},{y:.2f}' for x,y in points),fill='none',**attrs)
def text(parent,x,y,value,size=17,align='start',bold=False,**extra):
    obj=add(parent,'text',x=x,y=y,text_anchor=align,font_size=size,font_weight='bold' if bold else 'normal',**extra)
    obj.text=str(value);return obj

def wrap(value,units):
    words=re.findall(r'[^\W_]+(?:[-._+][^\W_]+)*|\s+|.',str(value))
    size=lambda s:sum(1 if unicodedata.east_asian_width(c) in 'WF' else .55 for c in s)
    result=[];line=''
    for word in words:
        if line and size(line+word)>units:
            result.append(line.rstrip());line=''
        if size(word)>units:
            for c in word:
                if line and size(line+c)>units:result.append(line.rstrip());line=''
                line+=c
        else:line+=word if line else word.lstrip()
    if line.strip():result.append(line.strip())
    return result or ['']

def canvas(width,height,dimensions):
    a,b=dimensions
    if not all(isfinite(n) and n>0 for n in (a,b)):
        raise ValueError('Set positive final dimensions in millimetres.')
    page=XML.Element(f'{{{NS}}}svg',{'width':f'{a}mm','height':f'{b}mm','viewBox':f'0 0 {width} {height}',
             'font-family':fonts()[0],'fill':'black'})
    add(page,'rect',width=width,height=height,fill='white')
    defs=add(page,'defs')
    for key,shape in [('arrow','M0 0 L9 5 L0 10 Z'),('open','M0 0 L9 5 L0 10'),('stop','M8 0 L8 10')]:
        mark=add(defs,'marker',id='rel-'+key,viewBox='0 0 10 10',refX='8',refY='5',markerWidth='7',markerHeight='7',orient='auto')
        add(mark,'path',d=shape,fill='black' if key=='arrow' else 'none',stroke='black',stroke_width=1.3)
    return page

def sourced(plan,key,ledger,columns):
    given=plan[key]
    if isinstance(given,list):
        for i,item in enumerate(given,1):
            for required in columns:
                if item.get(required) in (None,''):raise ValueError(f'{key} item {i} needs {required}.')
            refs=item.get('sources') or [item.get('source')]
            if not all(refs):raise ValueError(f'{key} item {i} needs an original location.')
            for r in refs:ledger.add(r,f'{key}:{item.get("id",i)}')
        return [dict(x) for x in given]
    config=given if isinstance(given,dict) else {'file':given}
    file=config['file'];sheet=config.get('sheet');header=config.get('header',1)
    fields,rows=ledger.rows(file,sheet,header)
    if any(k not in fields for k in columns):raise ValueError(f'{file} needs columns {columns}.')
    result=[]
    for idx,row in rows:
        if any(row[k] in (None,'') for k in columns):raise ValueError(f'Original row {idx} is missing a required value.')
        for k in columns:ledger.cell(file,idx,k,f'{key}:{idx}',row[k],sheet,header)
        result.append(dict(row,_row=idx))
    return result

def shape_icon(parent,kind,x,y):
    item=add(parent,'g',transform=f'translate({x} {y})',fill='none',stroke='black',stroke_width=1.45)
    if kind in ('tank','reservoir'):
        add(item,'ellipse',cx=0,cy=-7,rx=9,ry=3.2);add(item,'path',d='M-9 -7 V8 Q0 15 9 8 V-7')
    elif kind=='pump':
        add(item,'circle',cx=0,cy=0,r=10);add(item,'path',d='M-3 -5 L6 0 L-3 5 Z',fill='black')
    elif kind in ('gauge','sensor'):
        add(item,'circle',cx=0,cy=0,r=9);add(item,'path',d='M0 10 V15 M0 0 L5 -5')
    elif kind=='filter':
        add(item,'path',d='M-10 -9 H10 L4 0 V9 H-4 V0 Z')
    else:add(item,'rect',x=-7,y=-6,width=14,height=12)

def rel_style(element,kind):
    dash,marker,_=STYLE[kind]
    if dash:element.set('stroke-dasharray',dash)
    if marker:element.set('marker-end','url(#rel-'+marker+')')

def build(profile,plan,ledger,out):
    if plan.get('original_svg'):
        from svg_revision import revise
        return revise(plan,ledger,out)
    nodes=sourced(plan,'nodes',ledger,('id','label','zone','rank'))
    rows=sourced(plan,'edges',ledger,('from','to','type'))
    steps=sourced(plan,'procedure',ledger,('step','label')) if plan.get('procedure') else []
    if steps:
        numbers=[int(x['step']) for x in steps]
        if any(n<=0 for n in numbers) or len(set(numbers))!=len(numbers):
            raise ValueError('Procedure steps need unique positive numbers.')
        steps.sort(key=lambda x:int(x['step']))
    if not nodes:raise ValueError('There are no original entities.')
    ids={}
    for item in nodes:
        key=str(item['id'])
        if key in ids or not re.fullmatch(r'[\w][\w.-]*',key):raise ValueError('Entity IDs must be distinct safe SVG identifiers.')
        rank=float(item['rank'])
        if rank!=int(rank):raise ValueError('Original rank must identify a whole visual column.')
        item.update(id=key,rank=int(rank));ids[key]=item
    edges=[]
    for k,row in enumerate(rows,1):
        a,b,typ=str(row['from']),str(row['to']),str(row['type'])
        if a not in ids or b not in ids or typ not in STYLE:
            raise ValueError(f'Check the endpoints or relation type on relation {k}.')
        edges.append((a,b,typ,str(row.get('label') or ''),f'relation-{k}'))
    parents={};children=defaultdict(list)
    for a,b,typ,*unused in edges:
        if typ!='contains':continue
        if b in parents or ids[a]['rank']!=ids[b]['rank']:raise ValueError('A contained entity needs one parent in the same column.')
        parents[b]=a;children[a].append(b)
    for key in parents:
        trail=set();n=key
        while n in parents:
            if n in trail:raise ValueError('A containment loop cannot be drawn as nesting.')
            trail.add(n);n=parents[n]
    columns=sorted(set(n['rank'] for n in nodes))
    W=max(850,283*len(columns)+68);left=36;pitch=(W-2*left)/len(columns);box_w=pitch-55
    title_lines=wrap(plan['title'],(W-80)/26)
    first=85+31*(len(title_lines)-1)
    boxes={};bound={};labels={};regions=[]
    def visit(id,x,y,w):
        n=ids[id];caption=wrap(n['label'],max(4,(w-(62 if n.get('kind') else 20))/18))
        labels[id]=caption;h=max(49,len(caption)*21+15)
        boxes[id]=(x,y,w,h)
        end=y+h
        if children[id]:
            if w<95:raise ValueError('The selected grouping is too deep for these columns. Increase the width or divide the structure.')
            for child in children[id]:end=visit(child,x+12,end+13,w-24)
            end+=12
        bound[id]=(x,y,w,end-y)
        return end
    for k,column in enumerate(columns):
        x=left+k*pitch;y=first
        grouped=defaultdict(list)
        for item in nodes:
            if item['rank']==column and item['id'] not in parents:grouped[item['zone']].append(item['id'])
        for zone,identifiers in grouped.items():
            zone_lines=wrap(zone,(box_w-14)/15)
            head=y
            y+=33+len(zone_lines)*18
            for id in identifiers:y=visit(id,x+10,y,box_w-20)+23
            regions.append((x,head,box_w,y-head-7,zone_lines,identifiers,(k+len(regions))%len(PALETTE)))
            y+=18
    floor=max((y+h for _,y,_,h,*_ in regions),default=first)
    uses=[e for e in edges if e[2]!='contains']
    skips=[i for i,(a,b,typ,*_) in enumerate(uses) if abs(columns.index(ids[a]['rank'])-columns.index(ids[b]['rank']))>1 or typ=='return']
    bypass={i:floor+21+17*j for j,i in enumerate(skips)}
    lg_top=floor+41+17*len(skips)
    legends=[];x=left;y=lg_top
    for typ in dict.fromkeys(e[2] for e in edges):
        msg=plan.get('legend',{}).get(typ,STYLE[typ][2] if plan.get('language')!='en' else typ)
        wid=55+len(msg)*13
        if x+wid>W-left and x!=left:x=left;y+=29
        legends.append((x,y,typ,msg));x+=wid+21
    scope=wrap(plan.get('caption',''),(W-70)/15) if plan.get('caption') else []
    step_lines=[wrap(str(s['step'])+'  '+s['label'],(W-76)/16) for s in steps]
    H=y+32+len(scope)*20+(24+sum(len(ls)*21+4 for ls in step_lines) if steps else 0)
    dims=plan.get('dimensions_mm',[180,180*H/W])
    svg=canvas(W,H,dims)
    for i,s in enumerate(title_lines):text(svg,left,38+i*31,s,26,bold=True)
    grid=add(svg,'g',id='zones');paths=add(svg,'g',id='connections');objects=add(svg,'g',id='entities')
    for j,(x,t,w,h,z,roots,color) in enumerate(regions,1):
        section=add(grid,'g',id='zone-'+str(j))
        add(section,'rect',x=x,y=t,width=w,height=h,rx=6,fill=PALETTE[color],fill_opacity=.31,stroke='black',stroke_width=1.2,stroke_dasharray='5 4')
        for i,name in enumerate(z):text(section,x+11,t+23+i*18,name,15,bold=True)
        def cell(parent,id):
            a,b,c,d=bound[id];h=boxes[id][3]
            item=add(parent,'g',id='item-'+id)
            add(item,'rect',x=a,y=b,width=c,height=d,rx=7 if profile.get('form')=='mechanism' else 4,
                fill=PALETTE[color],fill_opacity=.5 if children[id] else 1,stroke='black',stroke_width=1.3,stroke_dasharray='4 3' if children[id] else '')
            label_x=a+c/2
            if ids[id].get('kind'):
                shape_icon(item,ids[id]['kind'],a+19,b+h/2);label_x+=13
            for pos,value in enumerate(labels[id]):
                text(item,label_x,b+h/2+6+(pos-(len(labels[id])-1)/2)*21,value,17,'middle',bold=bool(children[id]))
            for sub in children[id]:cell(item,sub)
        for root in roots:cell(objects,root)
    def sides(i):
        a,b,*_=uses[i]
        x,y,w,h=boxes[a];u,v,p,q=boxes[b]
        if a==b:return 'right','top'
        if ids[a]['rank']==ids[b]['rank']:return 'right','right'
        return ('right','left') if x<u else ('left','right')
    groups=defaultdict(list)
    for i,(a,b,*_) in enumerate(uses):
        use=sides(i)
        groups[a,use[0]].append((i,0));groups[b,use[1]].append((i,1))
    def port(key,side,i,k):
        x,y,w,h=boxes[key];take=groups[key,side];share=(take.index((i,k))+1)/(len(take)+1)
        if side=='top':return (x+w*share,y)
        return (x+w if side=='right' else x,y+h*share)
    for i,(a,b,typ,display,ref) in enumerate(uses):
        side,tgt=sides(i);u=port(a,side,i,0);v=port(b,tgt,i,1)
        sx=u[0]+(14 if side=='right' else -14);vx=v[0]+(14 if tgt=='right' else -14)
        if a==b:
            coords=[u,(sx,u[1]),(sx,v[1]-12),(v[0],v[1]-12),v]
        elif i in bypass:
            coords=[u,(sx,u[1]),(sx,bypass[i]),(vx,bypass[i]),(vx,v[1]),v]
        else:
            rail=max(sx,vx)+7+(i%3)*5 if side==tgt else (sx+vx)/2+(i%3-1)*7
            coords=[u,(rail,u[1]),(rail,v[1]),v]
        if typ=='inhibits':coords[-1]=((coords[-1][0]+coords[-2][0])/2,coords[-1][1])
        connector=draw_line(paths,coords,id=ref,stroke='black',stroke_width=1.8)
        rel_style(connector,typ)
        add(connector,'title').text=f'{ids[a]["label"]} · {display or typ} · {ids[b]["label"]}'
    key=add(svg,'g',id='legend')
    for x,y,typ,msg in legends:
        if typ=='contains':add(key,'rect',x=x,y=y-15,width=28,height=14,fill='none',stroke='black',stroke_dasharray='4 3')
        else:rel_style(draw_line(key,[(x,y-6),(x+29,y-6)],stroke='black',stroke_width=1.8),typ)
        text(key,x+41,y,msg,15)
    y+=24
    for item in scope:
        text(svg,left,y,item,15)
        y+=20
    if steps:
        step_group=add(svg,'g',id='procedure')
        draw_line(step_group,[(left,y-5),(W-left,y-5)],stroke='#89969d',stroke_width=1)
        y+=20
        for i,lines in enumerate(step_lines,1):
            step=add(step_group,'g',id=f'procedure-step-{i}')
            for line in lines:
                text(step,left+4,y,line,16)
                y+=21
            y+=4
    XML.ElementTree(svg).write(out/'figure.svg',encoding='utf-8',xml_declaration=True)
    write(out/'diagram-map.json',{'entities':[{'id':n['id'],'svg':'item-'+n['id'],'rank':n['rank'],'zone':n['zone'],'parent':parents.get(n['id'])} for n in nodes],
          'relationships':[{'from':a,'to':b,'kind':t,'svg':'item-'+b if t=='contains' else k,'label':label} for a,b,t,label,k in edges],
          'procedure':[{'step':s['step'],'label':s['label'],'svg':f'procedure-step-{i}'} for i,s in enumerate(steps,1)]})
    return {'editable':'figure.svg','entities':len(nodes),'relationships':len(edges),'procedure_steps':len(steps)}
