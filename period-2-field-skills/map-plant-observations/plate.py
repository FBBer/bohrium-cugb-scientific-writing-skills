"""Draw an evidence-linked, layered SVG or make scope-limited repairs to the supplied SVG."""
import math,re,textwrap,shutil,subprocess
from pathlib import Path
from lxml import etree as E
from material import write
SVG='http://www.w3.org/2000/svg'
INK='#173943';OCEAN='#28677a';PINE='#537548';CLAY='#a05e42'
STYLES={'flow':('point','',OCEAN),'sample':('point','',OCEAN),'signal':('open','7 5',CLAY),'timing':('open','2 5',PINE),'association':(None,'4 5','#5f6f70'),'inhibition':('stop','',CLAY),'activation':('point','',PINE),'movement':('open','',OCEAN),'unknown':(None,'2 6','#657177')}
ATTR={'path':{'d'},'rect':{'x','y','width','height','rx','ry'},'line':{'x1','x2','y1','y2'},'circle':{'cx','cy','r'},'ellipse':{'cx','cy','rx','ry'},'polygon':{'points'},'polyline':{'points'},'text':{'x','y','font-size','font-weight','text-anchor','font-style','transform'}}
STYLE={'stroke','fill','stroke-width','stroke-dasharray','opacity','transform','stroke-linejoin','stroke-linecap'}

def elem(parent,tag,attrs=None,text=None):
    x=E.SubElement(parent,'{'+SVG+'}'+tag,{k:str(v) for k,v in (attrs or {}).items()})
    if text is not None:x.text=str(text)
    return x

def line(parent,coords,color,width=2,**attrs):
    return elem(parent,'polyline',{'points':' '.join(f'{x:g},{y:g}' for x,y in coords),'fill':'none','stroke':color,'stroke-width':width,'stroke-linecap':'round','stroke-linejoin':'round',**attrs})

def label(parent,x,y,words,size=17,color=INK,anchor='start',bold=False):
    return elem(parent,'text',{'x':x,'y':y,'fill':color,'text-anchor':anchor,'font-size':size,'font-weight':'bold' if bold else 'normal'},words)

def serifless():
    try:
        val=subprocess.check_output(['fc-match','-f','%{family}','sans-serif:lang=zh-cn'],text=True).split(',')[0].strip()
    except (OSError,subprocess.CalledProcessError):val=''
    return val or 'sans-serif'

def ident(p):
    s=str(p)
    if not re.fullmatch(r'[A-Za-z][\w.-]*',s):raise ValueError('SVG object requires a unique XML identifier: '+s)
    return s

def set_size(size):
    w,h=map(float,size)
    if not all(math.isfinite(x) and x>0 for x in (w,h)):raise ValueError('Positive physical dimensions required.')
    return w,h,1000*h/w

def symbol(g,name,x,y,w,h):
    # Coordinates within glyphs are diagrammatic. Port coordinates are visible in the outer scene.
    b=elem(g,'g',{'transform':f'translate({x} {y}) scale({w/100} {h/100})','fill':'none','stroke':INK,'stroke-width':2.7,'stroke-linejoin':'round'})
    if name=='funnel':
        elem(b,'path',{'d':'M4 12 H96 L56 56 V88 H44 V56 Z','fill':'#d6e9ec'});line(b,[(4,12),(96,12)],OCEAN,3)
    elif name=='reservoir':
        elem(b,'path',{'d':'M12 7 V91 Q12 96 18 96 H82 Q88 96 88 90 V7','fill':'#f1f7f7'})
        elem(b,'path',{'d':'M15 58 Q38 53 51 58 T85 58 V92 H15Z','fill':'#a7d3db','stroke':'none'})
    elif name=='gauge':
        elem(b,'circle',{'cx':50,'cy':39,'r':31,'fill':'#f6f4e9'});line(b,[(50,40),(67,27)],CLAY,4)
        line(b,[(50,70),(50,96)],INK,3)
    elif name=='reader':
        elem(b,'rect',{'x':10,'y':15,'width':80,'height':52,'rx':5,'fill':'#e5eeed'})
        line(b,[(17,52),(32,52),(38,40),(47,53),(56,36),(62,49),(81,49)],OCEAN,2.3)
        line(b,[(50,67),(50,81),(28,81),(73,81)],INK,2.6)
    elif name=='sensor':
        elem(b,'rect',{'x':12,'y':26,'width':58,'height':43,'rx':5,'fill':'#e6ede1'})
        line(b,[(70,39),(88,39),(88,57),(70,57)],INK);line(b,[(24,49),(56,49)],PINE,4)
    elif name in ('bud-east','bud-west'):
        reflect=elem(b,'g',{'transform':'translate(100 0) scale(-1 1)'}) if name=='bud-west' else b
        elem(reflect,'path',{'d':'M45 94 Q44 65 56 48 Q66 32 75 29','stroke':PINE,'stroke-width':5})
        elem(reflect,'path',{'d':'M48 76 Q21 66 26 51 Q43 52 48 76 Z','fill':'#94b381','stroke':PINE})
        elem(reflect,'path',{'d':'M54 56 Q74 57 81 45 Q63 41 54 56Z','fill':'#b6cd9e','stroke':PINE})
        elem(reflect,'ellipse',{'cx':77,'cy':26,'rx':11,'ry':17,'transform':'rotate(-31 77 26)','fill':'#dbbb75','stroke':'#776038'})
        line(b,[(21,95),(74,95)],'#879998',1.6)
    else:raise ValueError('Unknown glyph. Supply native primitive geometry for another component.')

def draw_object(g,obj):
    for shape in obj.get('geometry',[]):
        typ=shape['type']
        if typ not in ATTR:raise ValueError('Unsupported native geometry '+typ)
        raw=shape['attrs']
        if set(raw)-ATTR[typ]-STYLE:raise ValueError('Unsupported attribute for '+typ)
        elem(g,typ,raw,shape.get('text'))
    if 'glyph' in obj:
        sym=obj['glyph'];symbol(g,sym['name'],*sym['rect'])
    for item in obj.get('labels',[]):
        label(g,*item['xy'],item['text'],item.get('size',18),item.get('color',INK),item.get('anchor','start'),item.get('bold',False))

def scene(plan,book,out):
    w,h,H=set_size(plan['mm']);svg=E.Element('{'+SVG+'}svg',nsmap={None:SVG},width=f'{w}mm',height=f'{h}mm',viewBox=f'0 0 1000 {H:g}')
    svg.set('font-family',plan.get('font') or serifless());svg.set('fill',INK)
    elem(svg,'title',text=plan['title']);elem(svg,'desc',text=plan.get('description',plan['title']))
    elem(svg,'rect',{'width':1000,'height':H,'fill':plan.get('background','#ffffff')})
    defs=elem(svg,'defs')
    for kind,(head,dash,col) in STYLES.items():
        if not head:continue
        marker=elem(defs,'marker',{'id':'tip-'+kind,'viewBox':'0 0 10 10','markerWidth':7,'markerHeight':7,'refX':9,'refY':5,'orient':'auto'})
        elem(marker,'path',{'d':{'point':'M1 1L9 5L1 9Z', 'open':'M1 1L9 5L1 9','stop':'M8 0V10'}[head],'fill':col if head=='point' else 'none','stroke':col,'stroke-width':1.5})
    label(svg,37,42,plan['title'],27,INK,bold=True)
    groups=elem(svg,'g',{'id':'diagram-field'});wires=elem(svg,'g',{'id':'connections'});captions=elem(svg,'g',{'id':'notes'})
    nodes={};ports={};index={'objects':[],'links':[]};used=set()
    def claim(key):
        key=ident(key)
        if key in used:raise ValueError('Repeated object ID '+key)
        used.add(key);return key
    for obj in plan['objects']:
        key=claim(obj['id']);book.cite(obj['ref'],'object/'+key)
        parent=nodes[obj['parent']] if obj.get('parent') else groups
        g=elem(parent,'g',{'id':'object-'+key});nodes[key]=g;elem(g,'title',text=obj.get('name',key));draw_object(g,obj)
        for name,xy in obj.get('ports',{}).items():
            if len(xy)!=2 or not (0<=xy[0]<=1000 and 0<=xy[1]<=H):raise ValueError('Port outside original frame.')
            ports[key+'.'+name]=list(xy)
        index['objects'].append({'id':'object-'+key,'parent':obj.get('parent'),'ports':obj.get('ports',{})})
    legend={}
    for e in plan.get('edges',[]):
        key=claim(e['id']);book.cite(e['ref'],'link/'+key)
        start,end=ports[e['from']],ports[e['to']];kind=e['kind'];head,dash,col=STYLES[kind]
        if 'via' in e:via=e['via']
        elif start[0]==end[0] or start[1]==end[1]:via=[]
        else:via=[[(start[0]+end[0])/2,start[1]],[(start[0]+end[0])/2,end[1]]]
        pts=[start,*via,end]
        if any(not (3<=a<=997 and 3<=b<=H-3) for a,b in pts):raise ValueError('Connection falls outside the editable canvas.')
        attrs={'id':'link-'+key,'data-source-port':e['from'],'data-target-port':e['to'],'data-relation':kind}
        if head:attrs['marker-end']='url(#tip-'+kind+')'
        if dash:attrs['stroke-dasharray']=dash
        line(wires,pts,col,2.1,**attrs);legend[kind]=e.get('legend',kind)
        index['links'].append({'id':attrs['id'],'from':e['from'],'to':e['to'],'type':kind,'points':pts})
    if legend and plan.get('legend_y'):
        px=40;ly=plan['legend_y']
        for k,tag in legend.items():
            head,dash,col=STYLES[k];attrs={}
            if head:attrs['marker-end']='url(#tip-'+k+')'
            if dash:attrs['stroke-dasharray']=dash
            line(captions,[(px,ly-5),(px+32,ly-5)],col,2,**attrs);label(captions,px+42,ly,tag,15)
            px+=max(100,56+sum(15 if ord(ch)>127 else 8 for ch in tag))
            if px>1000:raise ValueError('Shorten the legend or assign a second row.')
    for a in plan.get('annotations',[]):
        if a.get('ref'):book.cite(a['ref'],'annotation/'+a['text'][:28])
        label(captions,*a['xy'],a['text'],a.get('size',16),a.get('color',INK),a.get('anchor','start'),a.get('bold',False))
    dest=out/'artwork.svg';E.ElementTree(svg).write(str(dest),encoding='utf-8',xml_declaration=True)
    write(out/'object-map.json',index);return dest

def repair(plan,book,out):
    root=E.parse(str(book.source_file(plan['original'])),E.XMLParser(resolve_entities=False,no_network=True))
    edits=[];allow={'stroke','fill','opacity','stroke-width','stroke-dasharray','font-size','font-weight','x','y','text'}
    for e in plan['edits']:
        owner=e['object'];book.cite(e['ref'],'revision/'+owner)
        hit=root.xpath('//*[@id=$k]',k=owner)
        if len(hit)!=1:raise ValueError('Choose exactly one source SVG ID: '+owner)
        el=hit[0];tag=e['property']
        if tag not in allow:raise ValueError('Unsupported scoped edit.')
        if tag=='text':
            holders=el.xpath('descendant-or-self::*/text()');matches=[v for v in holders if e['old'] in str(v)]
            if len(matches)!=1 or str(matches[0]).count(e['old'])!=1:raise ValueError('Text patch spans nodes or is ambiguous. Identify its original span.')
            v=matches[0];parent=v.getparent();attr='tail' if v.is_tail else 'text'
            setattr(parent,attr,str(v).replace(e['old'],e['new'],1))
        else:
            if el.get(tag)!=str(e['old']):raise ValueError('Original attribute does not agree with the review instruction.')
            el.set(tag,str(e['new']))
        edits.append({'id':owner,**{k:e[k] for k in ('property','old','new')}})
    dest=out/'artwork.svg';root.write(str(dest),encoding='utf8',xml_declaration=True)
    write(out/'object-map.json',{'original':plan['original'],'changes':edits});return dest
