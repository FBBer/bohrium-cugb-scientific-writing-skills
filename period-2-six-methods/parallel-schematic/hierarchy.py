"""Use nested SVG groups for explicit containment with separate connectors for other relationships."""
from collections import defaultdict
from xml.etree import ElementTree as ET
from casework import write

def forest(nodes,edges):
    children=defaultdict(list)
    owner={}
    for edge in edges:
        if edge.get('type','flow')!='contains':continue
        parent,child=edge['from'],edge['to']
        if child in owner:
            raise ValueError(f'Containment for {child} appears multiple times. Resolve the original ownership.')
        children[parent].append(child)
        owner[child]=parent
    for ident in owner:
        seen={ident};cursor=ident
        while cursor in owner:
            cursor=owner[cursor]
            if cursor in seen:raise ValueError('The original containment forms a cycle at '+cursor)
            seen.add(cursor)
    return [n['id'] for n in nodes if n['id'] not in owner],children

def layout(plan,root,out):
    from diagram import NS,PALETTE,STYLE,add,label,line,wrap,width,marker_defs,anchors,route,edge_style
    from fonts import choose
    nodes={n['id']:n for n in plan['nodes']}
    edges=[{'id':f'edge-{j}',**e} for j,e in enumerate(plan['edges'],1)];roots,children=forest(list(nodes.values()),edges)
    rules={(e['from'],e['to']):e for e in edges if e.get('type','flow')=='contains'}
    headings=wrap(plan['title'],28)
    top=70+32*(len(headings)-1)
    ncols=min(3,len(roots));gap=42; margin=30
    widest=max(640,ncols*260+(ncols-1)*gap+margin*2)
    pitch=(widest-2*margin+gap)/ncols;cell_width=pitch-gap
    ancestry=[];boxes={};roots_pos={};body={};labels={}

    def coordinates(ident,x,y,w):
        node=nodes[ident]
        room=max(6,(w-20)/16)
        titles=wrap(node['label'],room)
        if node.get('qualifier'):titles.extend(wrap(node['qualifier'],room))
        labels[ident]=titles
        title_height=max(43,20*len(titles)+16)
        boxes[ident]=(x,y,w,title_height)
        bottom=y+title_height
        if children[ident]:
            # Increasing depth leaves at least an 18-unit boundary around visible subgroups.
            step=min(18,max(8,(w-102)/4))
            for child in children[ident]:
                bottom=coordinates(child,x+step,bottom+15,w-2*step)
            bottom+=13
        body[ident]=(x,y,w,bottom-y)
        return bottom
    for start in range(0,len(roots),ncols):
        batch=roots[start:start+ncols]
        heights=[]
        for j,ident in enumerate(batch):
            x=margin+j*pitch
            heights.append(coordinates(ident,x,top,cell_width));roots_pos[ident]=start+j
        bottom=max(heights);top=bottom+52
    legend_y=bottom+39
    terms=[k for k in dict.fromkeys(e.get('type','flow') for e in edges) if k!='contains']
    group_entries=[('contains',plan.get('legend',{}).get('contains','包含'))]
    group_entries.extend((k,plan.get('legend',{}).get(k,STYLE[k][2])) for k in terms)
    lx=margin;ly=legend_y;slots=[]
    for key,name in group_entries:
        estimated=55+width(name)*15
        if lx+estimated>widest-margin and lx!=margin:lx=margin;ly+=26
        slots.append((lx,ly,key,name));lx+=estimated+14
    caption=wrap(plan['caption'],(widest-2*margin)/15) if plan.get('caption') else []
    height=ly+31+21*len(caption);mm=plan.get('width_mm',180)
    svg=ET.Element(f'{{{NS}}}svg',{'width':f'{mm}mm','height':f'{height*mm/widest:.3f}mm','viewBox':f'0 0 {widest} {height}',
        'font-family':choose(plan.get('font'))[0],'fill':'black'})
    marker_defs(svg);add(svg,'rect',x=0,y=0,width=widest,height=height,fill='white')
    for i,title in enumerate(headings):label(svg,margin,37+32*i,title,26,weight='bold')
    entities=add(svg,'g',id='entities')

    def draw(group,ident,root_color,depth):
        x,y,w,h=body[ident]
        attrs={'id':ident,'data-depth':depth}
        item=add(group,'g',**attrs)
        if children[ident]:
            add(item,'rect',x=x,y=y,width=w,height=h,rx=5,fill=root_color,fill_opacity=.20+min(.1,depth*.04),
                stroke='black',stroke_width=1.25,stroke_dasharray='5 4')

        else:
            add(item,'rect',x=x,y=y,width=w,height=h,rx=4,fill=root_color,stroke='black',stroke_width=1.55)
        for i,word in enumerate(labels[ident]):
            label(item,x+w/2,y+24+i*20,word,16,'middle',weight='bold' if children[ident] else 'normal')
        for child in children[ident]:
            e=rules[ident,child];relationship=add(item,'g',id=e['id'])
            add(relationship,'desc').text=e.get('label','contains')
            draw(relationship,child,root_color,depth+1)
            ancestry.append({'parent':ident,'child':child,'relationship_id':e['id'],'sources':e.get('sources',[])})
    for ident in roots:draw(entities,ident,PALETTE[roots_pos[ident]%len(PALETTE)],0)
    obstacles=[(x-2,y-2,w+4,h+4) for x,y,w,h in boxes.values()]
    rel=add(svg,'g',id='relations')
    links=[e for e in edges if e.get('type','flow')!='contains']
    ports=defaultdict(list)
    endpoints={}
    def side(point,rect):
        x,y,w,h=rect
        if point[0]==x:return 'left'
        if point[0]==x+w:return 'right'
        return 'top' if point[1]==y else 'bottom'
    for i,e in enumerate(links):
        if e['from']==e['to']:continue
        for end,pt in zip(('from','to'),anchors(boxes[e['from']],boxes[e['to']])):
            key=(e[end],side(pt,boxes[e[end]]))
            ports[key].append((i,end));endpoints[i,end]=key
    def port(i,end):
        key=endpoints[i,end];uses=ports[key];slot=uses.index((i,end));f=(slot+1)/(len(uses)+1)
        x,y,w,h=boxes[key[0]];g=8+min(16,slot*6)
        if key[1]=='left':return (x,y+h*f),(x-g,y+h*f)
        if key[1]=='right':return (x+w,y+h*f),(x+w+g,y+h*f)
        if key[1]=='top':return (x+w*f,y),(x+w*f,y-g)
        return (x+w*f,y+h),(x+w*f,y+h+g)
    for i,e in enumerate(links):
        if e['from']==e['to']:
            x,y,w,h=boxes[e['from']];p0=(x+w,y+h*.62)
            points=[p0,(x+w+12,p0[1]),(x+w+12,y-12),(x+w*.72,y-12),(x+w*.72,y)]
        else:
            u,u2=port(i,'from');v,v2=port(i,'to')
            if e.get('type','flow')=='inhibits':v=((v[0]+v2[0])/2,(v[1]+v2[1])/2)
            points=[u,*route(u2,v2,obstacles),v]
        connector=add(rel,'polyline',id=e['id'],points=' '.join(f'{x:.1f},{y:.1f}' for x,y in points),fill='none',stroke='black',stroke_width=1.9)
        edge_style(connector,e.get('type','flow'))
        if e.get('certainty')=='indirect':connector.set('stroke-dasharray','5 4')
        add(connector,'title').text=e.get('label',e.get('type','flow'))
    legend=add(svg,'g',id='legend')
    for x,y,key,name in slots:
        if key=='contains':add(legend,'rect',x=x,y=y-14,width=28,height=13,rx=2,fill='none',stroke='black',stroke_dasharray='4 3')
        else:edge_style(line(legend,x,y-5,x+29,y-5,stroke='black',stroke_width=1.8),key)
        label(legend,x+38,y,name,15)
    for i,phrase in enumerate(caption):label(svg,margin,ly+26+i*21,phrase,14)
    ET.ElementTree(svg).write(out/'figure.svg',encoding='utf-8',xml_declaration=True)
    write(out/'containment-map.json',ancestry)
    write(out/'figure-plan.json',plan)
    return {'editable':'figure.svg','objects':len(nodes),'relations':len(edges),'containment':'containment-map.json'}
