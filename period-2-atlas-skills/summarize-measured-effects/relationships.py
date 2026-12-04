"""Publish a compact, editable scientific plate with typed connectors and original locations."""
from collections import defaultdict
import math,re,unicodedata
from lxml import etree as E
from materials import write_json
from preview import font_info

SVG='http://www.w3.org/2000/svg'
INK='#23323b'
PASTEL=['#d2e9ed','#dceace','#f8dfbb','#e4dbef','#f4d3cc']
LINE={'sequence':('arrow','','过程'), 'increase':('arrow','','促进'), 'decrease':('bar','','抑制'),
      'association':(None,'4 4','相关'), 'evidence':(None,'2 4','取证'), 'possible':('open','8 4','推测'),
      'transport':('open','','传输'), 'sample':('open','3 3','取样'), 'signal':('arrow','2 4','信号'),
      'return':('open','8 4','回路'), 'binding':(None,'','结合'), 'transfer':('arrow','','转移')}


def el(parent,tag,**attributes):
    return E.SubElement(parent,'{'+SVG+'}'+tag,{k.replace('_','-'):str(v) for k,v in attributes.items()})


def draw_text(parent,x,y,s,size=16,color=INK,weight='normal',anchor='start'):
    node=el(parent,'text',x=x,y=y,font_size=size,fill=color,font_weight=weight,text_anchor=anchor)
    node.text=str(s)
    return node


def width(s):
    return sum(1.0 if unicodedata.east_asian_width(c) in 'WF' else .56 for c in s)


def wrap(s,capacity):
    result=[];line=''
    for token in re.findall(r'[A-Za-z0-9]+(?:[./_-][A-Za-z0-9]+)*|\s+|.',str(s)):
        if line and width(line+token)>capacity:
            result.append(line.rstrip());line=''
        if width(token)>capacity:
            for c in token:
                if line and width(line+c)>capacity:result.append(line);line=''
                line+=c
        else:line+=token if line else token.lstrip()
    if line.strip():result.append(line.strip())
    return result or ['']


def points(parent,coords,**kwargs):
    return el(parent,'polyline',points=' '.join(f'{x:.1f},{y:.1f}' for x,y in coords),fill='none',**kwargs)


def marker(parent,kind):
    m=el(parent,'marker',id='tip-'+kind,markerWidth=9,markerHeight=9,refX=8,refY=5,orient='auto',viewBox='0 0 10 10')
    d={'arrow':'M1 1 L8 5 L1 9 Z','open':'M1 1 L8 5 L1 9','bar':'M8 0 L8 10'}[kind]
    el(m,'path',d=d,fill=INK if kind=='arrow' else 'none',stroke=INK,stroke_width=1.35)


def style_edge(parent,c,kind,name=None):
    arrow,dash,_=LINE[kind];attrs={'stroke':INK,'stroke_width':1.6}
    if arrow:attrs['marker_end']='url(#tip-'+arrow+')'
    if dash:attrs['stroke_dasharray']=dash
    if name:attrs['id']=name
    return points(parent,c,**attrs)


def mark_part(parent,shape,x,y):
    g=el(parent,'g',transform=f'translate({x} {y})',stroke=INK,stroke_width=1.45,fill='white')
    if shape=='lens':
        el(g,'path',d='M0 -12 Q10 0 0 12 Q-10 0 0 -12Z')
    elif shape=='emitter':
        el(g,'circle',cx=-2,cy=0,r=7)
        for h in [-8,0,8]:el(g,'path',d=f'M6 {h*.5} L13 {h}')
    elif shape=='detector':
        el(g,'path',d='M-8 -9 H6 V9 H-8Z M6 -5 H12 M6 5 H12')
    elif shape=='gauge':
        el(g,'circle',cx=0,cy=0,r=10);el(g,'path',d='M0 0 L5 -5 M0 10 V14')
    elif shape=='tank':
        el(g,'path',d='M-9 -9 V9 Q0 14 9 9 V-9');el(g,'ellipse',cx=0,cy=-9,rx=9,ry=3)
    elif shape=='pump':
        el(g,'circle',cx=0,cy=0,r=10);el(g,'path',d='M-4 -6 L6 0 L-4 6 Z')
    elif shape=='controller':
        el(g,'rect',x=-10,y=-8,width=20,height=16,rx=2)
        for a in (-5,0,5):el(g,'path',d=f'M{a} 8 v4')
    else:el(g,'rect',x=-8,y=-8,width=16,height=16)



def draw_section(parent,spec,x,y,key):
    # All marker positions are normalized coordinates explicitly chosen from the source.
    w,h=112,57
    g=el(parent,'g',id='section-'+key,transform=f'translate({x} {y})')
    el(g,'rect',x=0,y=0,width=w,height=h,rx=13,fill='#fcf9ee',stroke='#527766',stroke_width=2.5)
    el(g,'rect',x=5,y=5,width=w-10,height=h-10,rx=10,fill='#eef4dc',stroke='#a7be90',stroke_width=1)
    for pos in spec['markers']:
        px,py,angle=map(float,pos)
        if not (0.06<=px<=.94 and .12<=py<=.88 and math.isfinite(angle)):
            raise ValueError('Section marker lies outside the cell or has an invalid angle.')
        item=el(g,'g',transform=f'translate({w*px:.2f} {h*py:.2f}) rotate({angle:.2f})')
        el(item,'ellipse',cx=0,cy=0,rx=6.7,ry=2.8,fill='#42794b',stroke='#265a45',stroke_width=.65)
        el(item,'path',d='M-3.8 0 H3.8',stroke='#d1e6ac',stroke_width=.65)


def referenced(items,kind,book):
    if isinstance(items,list):
        for i,v in enumerate(items,1):
            refs=v.get('refs') or [v['ref']]
            for ref in refs:book.evidence(ref,f'{kind}/{v.get("key",i)}')
        return [dict(v) for v in items]
    cfg=items if isinstance(items,dict) else {'path':items}
    from materials import read_table
    fields,_=read_table(book.file(cfg['path']),cfg.get('sheet'),cfg.get('header',1))
    records=book.observations(cfg,fields,kind)
    return [dict(row) for _,row in records]


def make(topic,plan,book,out):
    cols=plan['columns'];lanes=plan.get('lanes') or ['']
    items=referenced(plan['items'],'object',book)
    edges=referenced(plan.get('connections',[]),'connection',book)
    steps=referenced(plan.get('steps',[]),'step',book)
    if not items or not cols or not lanes:raise ValueError('Supply actual diagram objects and the reading order.')
    cols=[str(s) for s in cols];lanes=[str(s) for s in lanes]
    rtl=plan.get('language')=='en'
    margin=33
    gutter=72
    cell=222
    left=margin+(84 if any(lanes) else 0)
    W=left+len(cols)*cell+(len(cols)-1)*gutter+66
    listing={};used_slots={};heights=[68.0]*len(lanes);entries=[]
    for v in items:
        id=str(v['key']);col=int(v['col'])-1;lane=int(v['lane'])-1
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]*',id) or id in listing:raise ValueError('Diagram identifiers must be unique.')
        if not 0<=col<len(cols) or not 0<=lane<len(lanes) or (col,lane) in used_slots:raise ValueError('Each outer object needs its own named row and column.')
        used_slots[col,lane]=id
        labels=wrap(v['label'],(cell-(72 if v.get('symbol') else 25))/18)
        details=wrap(v['detail'],(cell-25)/14) if v.get('detail') else []
        members=v.get('members') or []
        lead_height=max(57,19*len(labels)+17*len(details)+24)
        if v.get('section'):
            book.evidence(v['section']['ref'],'section/'+id)
            lead_height+=72
        total=lead_height
        for member in members:
            kid=str(member['key'])
            if kid==id or kid in listing or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]*',kid):raise ValueError('Nested object IDs must also be unique.')
            listing[kid]=member
            book.evidence(member['ref'],'member/'+kid)
            member['lines']=wrap(member['label'],(cell-44)/15)
            total+=len(member['lines'])*18+16
        if members:total+=9
        heights[lane]=max(heights[lane],total)
        listing[id]=v
        entries.append((v,col,lane,labels,details,members,lead_height,total))
    title=wrap(plan['title'],(W-2*margin)/25)
    top=58+27*(len(title)-1)
    head_lines=[wrap(c,(cell-10)/17) for c in cols]
    y=top+max(map(len,head_lines))*20+22
    row_y=[]
    for h in heights:
        row_y.append(y);y+=h+28
    bottom=y-18
    loc={};objects={}
    for v,col,lane,labels,details,members,lead,total in entries:
        x=left+col*(cell+gutter);y=row_y[lane]+(heights[lane]-total)/2
        loc[v['key']]=(x,y,cell,lead,col,lane)
        objects[v['key']]={'x':x,'y':y,'height':total}
        q=y+lead
        for m in members:
            h=len(m['lines'])*18+12
            loc[m['key']]=(x+10,q,cell-20,h,col,lane);q+=h+4
    track={};legend=[];outside=0
    for j,e in enumerate(edges):
        a,b,k=e['source'],e['target'],e['kind']
        if a not in loc or b not in loc or k not in LINE:raise ValueError('Check the source, target and meaning of each original edge.')
        if k not in legend:legend.append(k)
        if abs(loc[a][4]-loc[b][4])>1 or k=='return':
            track[j]=bottom+12+outside*16;outside+=1
    low=bottom+outside*16+22
    litems=[];lx=margin;ly=low+9
    for k in legend:
        label=plan.get('legend',{}).get(k,k if rtl else LINE[k][2]);w=52+width(label)*14
        if lx+w>W-margin:lx=margin;ly+=22
        litems.append((lx,ly,k,label));lx+=w+13
    cursor=ly+21
    edge_text=[]
    for e in edges:
        if e.get('label'):
            desc=listing[e['source']]['label']+' → '+listing[e['target']]['label']+' · '+str(e['label'])
            for line in wrap(desc,(W-2*margin)/14):
                edge_text.append((cursor+10,line));cursor+=18
    step_lines=[]
    if steps:
        sorted_steps=sorted(steps,key=lambda s:int(s['order']))
        if len({int(s['order']) for s in steps})!=len(steps):raise ValueError('Duplicate procedure order.')
        for st in sorted_steps:
            for line in wrap(str(st['order'])+'. '+st['label'],(W-2*margin)/15):
                step_lines.append((cursor+11,line));cursor+=19
    caption=plan.get('caption')
    cap=[]
    if caption:
        book.evidence(caption['ref'],'qualification')
        cap=wrap(caption['text'],(W-2*margin)/15)
    H=cursor+len(cap)*18+17
    mm=plan.get('size_mm',[184,184*H/W])
    if len(mm)!=2 or any(not math.isfinite(float(v)) or float(v)<=0 for v in mm):raise ValueError('Specify positive physical dimensions.')
    root=E.Element('{'+SVG+'}svg',nsmap={None:SVG},width=f'{mm[0]}mm',height=f'{mm[1]}mm',viewBox=f'0 0 {W} {H}')
    root.set('font-family',font_info(not rtl)[0]);root.set('fill',INK)
    el(root,'rect',x=0,y=0,width=W,height=H,fill='white')
    defs=el(root,'defs')
    for kind in ('arrow','open','bar'):marker(defs,kind)
    for i,line in enumerate(title):draw_text(root,margin,32+27*i,line,24,weight='bold')
    for c,lines in enumerate(head_lines):
        x=left+c*(cell+gutter)
        el(root,'rect',x=x,y=top-5,width=6,height=18,rx=2,fill=['#367e92','#538455','#9b662e','#815c88'][c%4])
        for k,line in enumerate(lines):draw_text(root,x+13,top+10+k*20,line,16,weight='bold')
    for j,lane in enumerate(lanes):
        if lane:
            for k,label in enumerate(wrap(lane,5)):draw_text(root,margin,row_y[j]+21+k*17,label,14,color='#415863')
    wires=el(root,'g',id='connections');nodes=el(root,'g',id='objects')
    ports=defaultdict(list)
    for j,e in enumerate(edges):
        a,b=e['source'],e['target'];forward=loc[a][4]<=loc[b][4]
        start_side='east' if forward else 'west'
        end_side='west' if forward else 'east'
        if loc[a][4]==loc[b][4]:start_side=end_side='east'
        ports[a,start_side].append((j,0));ports[b,end_side].append((j,1))
    def anchor(key,side,index,direction):
        x,y,w,h,_,_=loc[key];xs=ports[key,side]
        return (x+w if side=='east' else x,y+h*(xs.index((index,direction))+1)/(len(xs)+1))
    for j,e in enumerate(edges):
        a,b,k=e['source'],e['target'],e['kind'];f=loc[a][4]<=loc[b][4]
        sa='east' if f else 'west';sb='west' if f else 'east'
        if loc[a][4]==loc[b][4]:sa=sb='east'
        A=anchor(a,sa,j,0);B=anchor(b,sb,j,1)
        ax=A[0]+(17 if sa=='east' else -17);bx=B[0]+(17 if sb=='east' else -17)
        if j in track:
            yy=track[j];pts=[A,(ax,A[1]),(ax,yy),(bx,yy),(bx,B[1]),B]
        else:
            x=(ax+bx)/2 if sa!=sb else max(ax,bx)+9+5*(j%3)
            if a==b:
                y=loc[a][1]-8
                pts=[A,(x+6,A[1]),(x+6,y),(x,y),(x,B[1]),B]
            else:pts=[A,(x,A[1]),(x,B[1]),B]
        ed=style_edge(wires,pts,k,'edge-'+str(j+1));el(ed,'title').text=e.get('label') or k
    for v,col,lane,labels,details,members,lead,total in entries:
        key=v['key'];x,y,_,_,_,_=loc[key];color=PASTEL[col%len(PASTEL)]
        g=el(nodes,'g',id='obj-'+key)
        el(g,'rect',x=x,y=y,width=cell,height=total,rx=16 if topic==3 else 7,fill=color,stroke=INK,stroke_width=1.35)
        mid=x+13;dy=y+24
        if v.get('symbol'):
            mark_part(g,v['symbol'],x+23,y+lead/2);mid+=33
        for line in labels:draw_text(g,mid,dy,line,17,weight='bold');dy+=19
        for line in details:draw_text(g,mid,dy,line,13.5,color='#344851');dy+=17
        if v.get('section'):
            draw_section(g,v['section'],x+(cell-112)/2,y+lead-67,key)
        for m in members:
            mx,my,mw,mh,_,_=loc[m['key']];nested=el(g,'g',id='obj-'+m['key'])
            el(nested,'rect',x=mx,y=my,width=mw,height=mh,rx=4,fill='white',stroke='#5e737c',stroke_width=1)
            for n,line in enumerate(m['lines']):draw_text(nested,mx+10,my+20+n*18,line,15)
    for x,y,k,label in litems:
        style_edge(root,[(x,y-5),(x+26,y-5)],k)
        draw_text(root,x+35,y,label,13)
    for y,line in edge_text:draw_text(root,margin,y,line,13.3,color='#364d56')
    for y,line in step_lines:draw_text(root,margin,y,line,14)
    for i,line in enumerate(cap):draw_text(root,margin,cursor+11+i*18,line,13.5,color='#425862')
    E.ElementTree(root).write(str(out/'plate.svg'),encoding='UTF-8',xml_declaration=True)
    write_json(out/'diagram-index.json',{'entities':[{'key':k,'svg':'obj-'+k,'viewbox':vals[:4]} for k,vals in loc.items()],
         'connections':[{'key':'edge-'+str(i+1),'from':e['source'],'to':e['target'],'meaning':e['kind'],'label':e.get('label')} for i,e in enumerate(edges)],
         'steps':steps,'page_mm':mm})
    return {'file':'plate.svg','entity_count':len(loc),'connection_count':len(edges),'steps':len(steps),'pages':1}
