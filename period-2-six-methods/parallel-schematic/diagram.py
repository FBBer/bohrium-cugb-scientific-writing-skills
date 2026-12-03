"""Render a readable, grouped diagram from evidence-selected objects and explicit relations."""
import heapq
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from itertools import count
from pathlib import Path
from casework import write
from fonts import choose

NS='http://www.w3.org/2000/svg'
ET.register_namespace('',NS)
PALETTE=['#b9dceb','#f5d2a3','#cbdfb2','#dbcae8','#f1c7ca','#c7ddd6']
# dash, terminal, explanatory name
STYLE={'flow':('','arrow','flow'), 'activates':('','arrow','activation'), 'inhibits':('','bar','inhibition'),
       'binds':('','none','binding'), 'association':('5 4','none','association'), 'inferred':('5 4','arrow','inferred'),
       'signal':('2 4','arrow','measured signal'), 'transfer':('','open','transport'),
       'feedback':('6 3','arrow','feedback'), 'sequence':('8 3','arrow','sequence'), 'contains':('','none','containment'), 'evidence':('3 3','none','evidence')}
def add(parent, tag, **attrs):
    return ET.SubElement(parent,'{'+NS+'}'+tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})
def line(parent,x1,y1,x2,y2,**attrs):
    return add(parent,'line',x1=x1,y1=y1,x2=x2,y2=y2,**attrs)
def label(parent,x,y,s,size=17,anchor='start',weight='normal',**attrs):
    t=add(parent,'text',x=x,y=y,font_size=size,text_anchor=anchor,font_weight=weight,**attrs);t.text=str(s);return t
def width(s):
    return sum(1 if unicodedata.east_asian_width(c) in 'WF' else .57 for c in str(s))
def wrap(s,units):
    lines=[];cur=''
    for tok in re.findall(r'[A-Za-z0-9_.+/%−-]+|\s+|.',str(s)):
        if cur and width(cur+tok)>units:
            lines.append(cur.rstrip());cur=''
        if width(tok)>units:
            for c in tok:
                if width(cur+c)>units: lines.append(cur);cur=''
                cur+=c
        else: cur+=tok if cur else tok.lstrip()
    if lines and cur and width(cur.strip())<2.1 and len(lines[-1])>4:
        tail=lines[-1][-2:]
        take=2 if all(unicodedata.east_asian_width(c) in 'WF' for c in tail) else 1 if unicodedata.east_asian_width(tail[-1]) in 'WF' else 0
        if take:cur=lines[-1][-take:]+cur;lines[-1]=lines[-1][:-take].rstrip()
    return lines+[cur.rstrip()] if cur else lines or ['']
def route(start,end,boxes):
    """Orthogonal visibility grid; turns cost more than a short straight detour."""
    xs=sorted({start[0],end[0]} | {v for x,y,w,h in boxes for v in (x-12,x+w+12)})
    ys=sorted({start[1],end[1]} | {v for x,y,w,h in boxes for v in (y-12,y+h+12)})
    def blocked(a,b):
        x,y=a; u,v=b
        return any((x==u and lx<x<lx+w and max(min(y,v),ly)<min(max(y,v),ly+h)) or
                   (y==v and ly<y<ly+h and max(min(x,u),lx)<min(max(x,u),lx+w)) for lx,ly,w,h in boxes)
    source=(xs.index(start[0]),ys.index(start[1]),0); target=(xs.index(end[0]),ys.index(end[1]))
    costs={source:0}; previous={}; todo=[(0,source)]
    while todo:
        cost,s=heapq.heappop(todo);i,j,d=s
        if cost!=costs[s]: continue
        if (i,j)==target:
            pts=[]
            while True:
                pts.append((xs[s[0]],ys[s[1]]))
                if s==source: break
                s=previous[s]
            pts.reverse(); simplified=[]
            for point in pts:
                if len(simplified)>1 and ((simplified[-2][0]==simplified[-1][0]==point[0]) or (simplified[-2][1]==simplified[-1][1]==point[1])):
                    simplified.pop()
                simplified.append(point)
            return simplified
        for di,dj,nd in [(1,0,1),(-1,0,1),(0,1,2),(0,-1,2)]:
            a,b=i+di,j+dj
            if not (0<=a<len(xs) and 0<=b<len(ys)) or blocked((xs[i],ys[j]),(xs[a],ys[b])): continue
            new=cost+abs(xs[a]-xs[i])+abs(ys[b]-ys[j])+(26 if d and d!=nd else 0)
            state=(a,b,nd)
            if new<costs.get(state,math.inf):
                costs[state]=new;previous[state]=s;heapq.heappush(todo,(new,state))
    raise ValueError('No clear path between related entities; adjust group/row assignments.')
def anchors(a,b):
    ax,ay,w,h=a;bx,by,v,z=b
    if ax+w<bx: return (ax+w,ay+h/2),(bx,by+z/2)
    if bx+v<ax: return (ax,ay+h/2),(bx+v,by+z/2)
    if ay<by:return (ax+w/2,ay+h),(bx+v/2,by)
    return (ax+w/2,ay),(bx+v/2,by+z)
def edge_style(el,typ):
    dash,end,_=STYLE[typ]
    if dash:el.set('stroke-dasharray',dash)
    if end!='none':el.set('marker-end','url(#tip-'+end+')')
def marker_defs(root):
    defs=add(root,'defs')
    for name,path in [('arrow','M1 1 L9 5 L1 9 Z'),('bar','M8 0 L8 10'),('open','M1 1 L9 5 L1 9')]:
        m=add(defs,'marker',id='tip-'+name,viewBox='0 0 10 10',refX=9,refY=5,markerWidth=7,markerHeight=7,orient='auto',overflow='visible')
        add(m,'path',d=path,fill='black' if name=='arrow' else 'none',stroke='black',stroke_width=1.6)
def glyph(parent,kind,x,y):
    g=add(parent,'g',transform=f'translate({x} {y})',fill='white',stroke='black',stroke_width=1.7)
    if kind in ('vessel','tank'):
        add(g,'path',d='M-12 -13 V10 Q0 16 12 10 V-13');add(g,'ellipse',cx=0,cy=-13,rx=12,ry=4)
        add(g,'path',d='M-11 2 Q-5 -1 0 2 T11 2',fill='none')
    elif kind in ('sensor','gauge'):
        add(g,'circle',cx=0,cy=-2,r=12);line(g,0,-2,7,-8);line(g,0,10,0,16)
    elif kind=='pump':
        add(g,'circle',cx=0,cy=0,r=13);add(g,'path',d='M-6 -8 L8 0 L-6 8 Z')
    elif kind=='sample':
        add(g,'path',d='M-8 -12 V7 Q0 20 8 7 V-12 Z');line(g,-7,1,7,1)
    elif kind=='result':
        add(g,'path',d='M-12 -12 V12 H13 M-8 4 L-2 -3 L4 1 L12 -9',fill='none')
    else:
        add(g,'circle',cx=0,cy=0,r=5,fill='black')
from dependency_layout import directional_edges

def build(plan,root,out,mode):
    groups=plan['groups'];nodes=plan['nodes'];edges=plan.get('edges',[])
    ids=[n['id'] for n in nodes];gids=[g['id'] for g in groups]
    if not nodes or not groups or len(set(ids+gids))!=len(ids+gids):raise ValueError('Use unique group and node IDs.')
    if any(n['group'] not in gids for n in nodes):raise ValueError('Unknown containing group.')
    if any(e['from'] not in ids or e['to'] not in ids or e.get('type','flow') not in STYLE for e in edges):
        raise ValueError('Unresolved relation endpoint or type. Check actual materials.')
    if any(e.get('type')=='contains' for e in edges):
        from hierarchy import layout
        return layout(plan,root,out)
    by=defaultdict(list)
    for n in nodes:by[n['group']].append(n)
    fold=mode=='scheme' and bool(plan.get('fold_groups'))
    staged=plan.get('dependency_stages')
    cap=4
    columns=3 if fold and len(groups)>4 else len(groups)
    if staged and len(staged)<=cap:columns=len(staged)
    else:staged=None
    pitch_default,gap=(262,38) if fold else (254,34)
    left=25;wid=max(680,left*2+columns*pitch_default-gap)
    pitch=(wid-left*2+gap)/columns;gw=pitch-gap;nodew=gw-32
    titlelines=wrap(plan['title'],(wid-50)/25);row_top=90+32*(len(titlelines)-1)
    rows={};boxes={};headings={};grouped_bounds={}
    def arrange(g,x,start,hh):
        y=start+hh
        for n in sorted(by[g['id']],key=lambda a:a.get('row',0)):
            kind=n.get('kind');txt=wrap(n['label'],(nodew-(54 if kind else 20))/17)
            if n.get('qualifier'):txt+=wrap(n['qualifier'],(nodew-20)/17)
            height=max(48,len(txt)*21+20)
            rows[n['id']]=txt;boxes[n['id']]=(x+16,y,nodew,height);y+=height+34
        return y-18
    for g in groups:headings[g['id']]=wrap(g['label'],(gw-28)/18) if fold else [g['label']]
    if staged:
        group_lookup={g['id']:g for g in groups}
        for ix,stage in enumerate(staged):
            x=left+ix*pitch; y=row_top
            for ident in stage:
                end=arrange(group_lookup[ident],x,y,38+21*len(headings[ident]))
                grouped_bounds[ident]=(x,y,end);y=end+44
        bot=max(b[2] for b in grouped_bounds.values())
    else:
        for start in range(0,len(groups),columns):
            row=groups[start:start+columns]
            header_height=38+21*max(len(headings[g['id']]) for g in row) if fold else 53
            indices=[columns-1-i if start//columns%2 else i for i in range(len(row))]
            bot=max(arrange(g,left+i*pitch,row_top,header_height) for i,g in zip(indices,row))
            for ix,g in zip(indices,row):grouped_bounds[g['id']]=(left+ix*pitch,row_top,bot)
            row_top=bot+54
    legends=list(dict.fromkeys(e.get('type','flow') for e in edges))
    labels=plan.get('legend',{}); slots=[];lx=left;ly=bot+38
    for typ in legends:
        name=labels.get(typ,STYLE[typ][2]);size=48+width(name)*15+22
        if lx+size>wid-left and lx>left:lx=left;ly+=25
        slots.append((lx,ly,typ,name));lx+=size
    caption=wrap(plan.get('caption',''),(wid-50)/16) if plan.get('caption') else []
    from panels import extra_height,draw
    extra=extra_height(plan,mode);ht=ly+24+len(caption)*20+extra
    mm=plan.get('width_mm',180)
    svg=ET.Element('{'+NS+'}svg',{'width':f'{mm}mm','height':f'{mm*ht/wid:.3f}mm','viewBox':f'0 0 {wid} {ht}',
                'font-family':choose(plan.get('font'))[0],'fill':'black'})
    marker_defs(svg);add(svg,'rect',x=0,y=0,width=wid,height=ht,fill='white')
    for i,s in enumerate(titlelines):label(svg,left,40+i*32,s,26,weight='bold')
    bg=add(svg,'g',id='groups');paths=add(svg,'g',id='relations');fg=add(svg,'g',id='entities')
    for ix,g in enumerate(groups):
        x,group_top,group_bottom=grouped_bounds[g['id']]
        colr=g.get('color',PALETTE[ix%len(PALETTE)])
        gg=add(bg,'g',id='group-'+g['id'])
        add(gg,'rect',x=x,y=group_top,width=gw,height=group_bottom-group_top,rx=9,fill=colr,fill_opacity=.34,stroke='black',stroke_width=1.4,stroke_dasharray='5 4')
        for j,hdr in enumerate(headings.get(g['id'],[g['label']])):
            label(gg,x+14,group_top+27+j*21,hdr,17,weight='bold')
        for n in by[g['id']]:
            nx,ny,nw,nh=boxes[n['id']];ng=add(fg,'g',id=n['id'])
            add(ng,'rect',x=nx,y=ny,width=nw,height=nh,rx=18 if mode=='pathway' else 5,fill=colr,stroke='black',stroke_width=1.5)
            if n.get('kind'):glyph(ng,n['kind'],nx+23,ny+nh/2)
            tx=nx+nw/2+(16 if n.get('kind') else 0)
            for j,s in enumerate(rows[n['id']]):label(ng,tx,ny+nh/2-(len(rows[n['id']])-1)*10+6+j*21,s,17,'middle')
    ports=defaultdict(list)
    def side(pt,box):
        x,y,w,h=box
        if pt[0]==x:return 'left'
        if pt[0]==x+w:return 'right'
        return 'top' if pt[1]==y else 'bottom'
    endpoints={}
    for i,e in enumerate(edges):
        if e['from']==e['to']:continue
        for end,pt in zip(('from','to'),anchors(boxes[e['from']],boxes[e['to']])):
            key=(e[end],side(pt,boxes[e[end]]));ports[key].append((i,end));endpoints[i,end]=key
    def port(i,end):
        key=endpoints[i,end];items=ports[key];f=(items.index((i,end))+1)/(len(items)+1);x,y,w,h=boxes[key[0]]
        if key[1]=='left':return (x,y+h*f),(x-10,y+h*f)
        if key[1]=='right':return (x+w,y+h*f),(x+w+10,y+h*f)
        if key[1]=='top':return (x+w*f,y),(x+w*f,y-10)
        return (x+w*f,y+h),(x+w*f,y+h+10)
    padded=[(x-3,y-3,w+6,h+6) for x,y,w,h in boxes.values()]
    if fold:padded.extend((x+6,y+9,gw-12,23+21*(len(headings[g])-1)) for g,(x,y,_) in grouped_bounds.items())
    for i,e in enumerate(edges):
        if e['from']==e['to']:
            x,y,w,h=boxes[e['from']]; pts=[(x+w,y+h*.65),(x+w+10,y+h*.65),(x+w+10,y-10),(x+w*.7,y-10),(x+w*.7,y)]
        else:
            a,ao=port(i,'from');b,bo=port(i,'to')
            if e.get('type')=='inhibits':b=((b[0]+bo[0])/2,(b[1]+bo[1])/2)
            pts=[a,*route(ao,bo,padded),b]
        typ=e.get('type','flow')
        pe=add(paths,'polyline',id=e.get('id',f'edge-{i+1}'),points=' '.join(f'{x:.2f},{y:.2f}' for x,y in pts),fill='none',stroke='black',stroke_width=2)
        edge_style(pe,typ)
        if e.get('certainty')=='indirect':pe.set('stroke-dasharray','5 4')
        add(pe,'title').text=e.get('label',typ)
    lg=add(svg,'g',id='legend')
    for x,y,typ,s in slots:
        el=line(lg,x,y-5,x+29,y-5,stroke='black',stroke_width=1.9);edge_style(el,typ);label(lg,x+38,y,s,15)
    if extra:draw(svg,plan,mode,root,out,left,ly+22,wid-2*left)
    for i,s in enumerate(caption):label(svg,left,ly+24+extra+i*20,s,15)
    ET.ElementTree(svg).write(out/'figure.svg',encoding='utf-8',xml_declaration=True)
    if staged:write(out/'dependency-map.json',{'columns':staged,'directional_edges':directional_edges(plan)})
    write(out/'figure-plan.json',plan)
    return {'editable':'figure.svg','objects':len(nodes),'relations':len(edges),'groups':len(groups)}
