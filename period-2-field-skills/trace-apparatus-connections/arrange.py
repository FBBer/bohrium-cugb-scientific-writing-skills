"""Translate an inventory, named ports and steps into a working editable drawing."""
import math,re
from material import read_table,write
from plate import scene,INK,OCEAN,PINE,CLAY

def unpack(spec,book,target):
    if isinstance(spec,list):return list(spec)
    mapping=spec['fields'];keys=list(mapping.values());rows=[]
    for no,r,sheet in read_table(book.root,spec,keys):
        row={k:r[name] for k,name in mapping.items()}
        row['ref']={'file':spec['file'],'at':'|'.join(['ROW',str(no),sheet or '',*keys])}
        book.row(spec['file'],sheet,no,r,target+'/'+str(row.get('id',no)));rows.append(row)
    return rows

def lines(s,n):
    words=re.findall(r'[A-Za-z0-9]+(?:[./-][A-Za-z0-9]+)*\s*|\s+|.',str(s));out=[''];used=0
    for word in words:
        scale=sum(1 if ord(c)>127 else .55 for c in word)
        if used and used+scale>n:out.append('');used=0
        out[-1]+=word if used else word.lstrip();used+=scale
    return out

def layout(p,book,out):
    equipment=unpack(p['inventory'],book,'inventory');endpoints=unpack(p['ports'],book,'port')
    links=unpack(p.get('links',[]),book,'connection');steps=unpack(p.get('procedure',[]),book,'step')
    if not equipment:raise ValueError('The source inventory is empty.')
    cols=max(int(e['column']) for e in equipment);rows=max(int(e['row']) for e in equipment)
    H=1000*p['mm'][1]/p['mm'][0];dy=min(150,(H-175-(90 if steps else 35))/rows)
    if dy<69 or 870/cols<90:raise ValueError('Use a larger canvas or a different row and column arrangement.')
    sx=870/cols;bx= min(166,sx*.70);by=min(86,dy*.70);objects=[];locations={};slots=set()
    for q in equipment:
        col,row=int(q['column']),int(q['row']);key=q['id']
        if (col,row) in slots or key in locations or min(col,row)<1:raise ValueError('Duplicate slot or ID in original arrangement.')
        slots.add((col,row));cx=60+sx*(col-.5);cy=103+dy*(row-.5);locations[key]=(cx,cy,bx,by)
        obj={'id':key,'name':q['label'],'ref':q['ref'],'geometry':[],'labels':[],'ports':{}}
        if q.get('glyph'):
            obj['glyph']={'name':q['glyph'],'rect':[cx-bx*.27,cy-by*.48,bx*.54,by*.84]}
        else:
            obj['geometry'].append({'type':'rect','attrs':{'x':cx-bx/2,'y':cy-by*.37,'width':bx,'height':by*.60,'rx':11,'fill':q.get('fill') or '#dfebe6','stroke':'#8ea69c','stroke-width':1.2}})
        labels=lines(q['label'], max(8,bx/15))
        bottom_port=any(e['object']==key and e['side']=='S' for e in endpoints)
        for j,t in enumerate(labels):
            if q.get('glyph') and bottom_port:
                xy,anchor=[cx-bx*.32,cy+j*16],'end'
            else:xy,anchor=[cx,cy+(by*.60 if q.get('glyph') else -4)+j*16],'middle'
            obj['labels'].append({'xy':xy,'text':t,'size':15,'anchor':anchor,'bold':True})
        objects.append(obj)
    byid={q['id']:q for q in objects}
    for e in endpoints:
        eq=e['object'];cx,cy,w,h=locations[eq];side=e['side'];frac=float(e.get('fraction') or .5);key=e['id']
        if not 0<=frac<=1 or key in byid[eq]['ports']:raise ValueError('Port name or position is invalid.')
        positions={'N':[cx+(frac-.5)*w,cy-h*.51],'S':[cx+(frac-.5)*w,cy+h*.83],'E':[cx+w*.50,cy+(frac-.5)*h],'W':[cx-w*.50,cy+(frac-.5)*h]}
        if side not in positions:raise ValueError('Port side must match N, E, S, or W.')
        g=byid[eq].get('glyph');point=positions[side]
        if g:
            gx,gy,gw,gh=g['rect'];name=g['name']
            outlines={'funnel':(.04,.96,.12,.88),'reservoir':(.12,.88,.07,.96),'gauge':(.19,.81,.08,.96),'reader':(.10,.90,.15,.81),'sensor':(.12,.88,.26,.69)}
            left,right,top,bottom=outlines.get(name,(0,1,0,1))
            horizontal=left+frac*(right-left);vertical=top+frac*(bottom-top)
            px,py={'N':(horizontal,top),'S':(horizontal,bottom),'W':(left,vertical),'E':(right,vertical)}[side]
            point=[gx+gw*px,gy+gh*py]
        byid[eq]['ports'][key]=point;book.cite(e['ref'],'port/'+eq+'.'+key)
    for e in links:
        if not isinstance(e.get('via',[]),list):raise ValueError('Waypoints must be an array of original layout coordinates.')
        if e.get('from')==e.get('to'):raise ValueError('A physical connection cannot begin and end at the same port.')
    sy=99+rows*dy+42;ann=[]
    if steps:
        steps.sort(key=lambda v:int(v['order']))
        if len(set(int(v['order']) for v in steps))!=len(steps):raise ValueError('Duplicate step number in source.')
        colstep=920/len(steps)
        for j,s in enumerate(steps):
            if any(k not in byid for k in str(s.get('objects','')).split(',') if k):raise ValueError('A procedure step identifies an absent component.')
            xx=42+j*colstep;ann.append({'xy':[xx,sy+30],'text':str(s['order']),'size':20,'color':CLAY,'bold':True,'ref':s['ref']})
            for k,v in enumerate(lines(s['label'],(colstep-40)/15)):
                ann.append({'xy':[xx+29,sy+29+17*k],'text':v,'size':15,'ref':s['ref']})
    legend_y=H-26 if not p.get('caption') else H-53
    if steps and sy+44>legend_y-12:raise ValueError('Procedure and legend need more page height.')
    if p.get('caption'):
        for j,t in enumerate(lines(p['caption']['text'],108)):
            ann.append({'xy':[41,H-21+17*j],'text':t,'ref':p['caption']['ref'],'size':13,'color':'#526563'})
    result=scene(dict(p,mode='scene',objects=objects,edges=links,annotations=ann,legend_y=legend_y),book,out)
    write(out/'connections-and-steps.json',{'inventory':equipment,'ports':endpoints,'links':links,'procedure':steps})
    return result
