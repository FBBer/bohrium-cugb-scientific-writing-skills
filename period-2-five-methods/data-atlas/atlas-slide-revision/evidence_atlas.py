"""Read the finished native objects or original pairs and render a second, auditable view of the same evidence."""
from collections import OrderedDict
from pathlib import Path
from copy import deepcopy
import csv,io,math,re,textwrap,unicodedata
from xml.etree import ElementTree as ET
from casework import write,read
from fonts import choose
NS='http://www.w3.org/2000/svg'
def local(el):return el.tag.split('}')[-1] if isinstance(el.tag,str) else ''
def section(title,cols,rows,numeric=()):return {'title':title,'columns':cols,'rows':rows,'numeric':list(numeric)}
def first_ref(refs):return ' · '.join(dict.fromkeys(r.get('file','')+' '+r.get('loc','') for r in refs))
def native_graph(path,plan):
    root=ET.parse(path).getroot();nodes=plan.get('nodes',[])
    from collections import Counter
    counts=Counter(n['label'] for n in nodes)
    labels={n['id']:n['label']+(' · '+str(n.get('qualifier') or n['id']) if counts[n['label']]>1 else '') for n in nodes}
    edges=[(e.get('data-from'),e.get('data-to'),e.get('data-relation')) for e in root.iter() if e.get('data-from') and e.get('data-to')]
    if not edges:
        items=[[e.get('id'),''.join(e.itertext()).strip()] for e in root.iter() if e.get('id') and local(e) in ('text','tspan')]
        if not items:
            for e in root.iter():
                if local(e)=='g' and e.get('id'):
                    ts=[t for t in list(e) if local(t)=='text'];v=' '.join(''.join(t.itertext()).strip() for t in ts)
                    if v:items.append([e.get('id'),v])
        return [section('图元与实际文字',['可编辑 ID','文字'],items)]
    nodes=list(dict.fromkeys([k for k in labels]+[k for a,b,_ in edges for k in (a,b)]))
    types=plan.get('legend',{});relations={}
    for a,b,typ in edges:relations.setdefault((a,b),[]).append(types.get(typ,typ))
    parts=[]
    for j in range(0,len(nodes),4):
        subset=nodes[j:j+4]
        parts.append(section('从行节点指向列节点',['起点 / 终点']+[labels.get(n,n) for n in subset],
                  [[labels.get(a,a)]+[' / '.join(relations.get((a,b),[])) or '·' for b in subset] for a in nodes]))
    refs={(e.get('from'),e.get('to'),e.get('type','flow')):first_ref(e.get('sources',[])) for e in plan.get('edges',[])}
    parts.append(section('各条关系的材料位置',['起点','终点','关系','出处'],[[labels.get(a,a),labels.get(b,b),types.get(t,t),refs.get((a,b,t),'')] for a,b,t in edges]))
    return parts
def native_deck(path,plan):
    from pptx import Presentation
    prs=Presentation(path);tables=[];overview=[]
    for n,slide in enumerate(prs.slides,1):
        title=slide.shapes.title.text if slide.shapes.title is not None else ''
        for sh in slide.shapes:
            if sh.has_table:
                vals=[[c.text for c in row.cells] for row in sh.table.rows]
                if vals:tables.append(section(f'P{n}  '+title,vals[0],vals[1:]))
            if sh.has_chart:
                for pl in sh.chart.plots:
                    try:cats=[str(c.label) for c in pl.categories]
                    except (ValueError,AttributeError):cats=[]
                    series=list(pl.series);length=max([len(cats)]+[len(s.values) for s in series])
                    vals=[[cats[j] if j<len(cats) else str(j+1)]+[s.values[j] if j<len(s.values) else None for s in series] for j in range(length)]
                    tables.append(section(f'P{n}  '+sh.name,['分类']+[s.name or '系列' for s in series],vals,range(1,len(series)+1)))
        ps=plan.get('slides',[]);s=ps[n-1] if n<=len(ps) else {}
        overview.append([str(n),title,slide.slide_layout.name,s.get('seconds'),first_ref(s.get('sources',[]))])
    return [section('逐页主张与讲解时长',['页','主张','版式','秒','材料位置'],overview,[3])]+tables

def groups(stage,product,plan):
    file=stage/product['editable'];data=stage/'data-map.json'
    if data.is_file():
        mapping=read(data)
        if mapping.get('pairs'):
            levels=list(map(str,mapping['fields']['levels']));rows=[]
            for pair in mapping['pairs']:
                cells=pair['cells'];a,b=[cells.get(level,{}) for level in levels]
                delta=pair['difference'];delta=round(delta,10) if delta is not None else None
                rows.append([pair['pair'],a.get('value'),b.get('value'),delta,' / '.join(str(z.get('location','')) for z in [a,b])])
            unit=plan.get('data',{}).get('unit') or plan.get('ylabel','')
            return [section('配对原始读数与同单位差值',['配对键',*levels,'差值 '+unit,'原表位置'],rows,[1,2,3])]
        if mapping.get('marks'):
            rows=[[r['series'],r['x'],r['y'],r.get('error'),r['location']] for r in mapping['marks']]
            parts=[section('观测值和原始行',['系列','横坐标','读数','误差范围','原表位置'],rows,[2,3])]
            if mapping.get('missing'):parts.append(section('源数据中的缺口',['原表位置','原因'],[[r['location'],r['reason']] for r in mapping['missing']]))
            return parts
    if file.suffix.lower()=='.pptx':return native_deck(file,plan)
    parts=native_graph(file,plan)
    ins=stage/'inset-data-map.json'
    if ins.is_file():
        vals=read(ins);d=plan.get('inset',{})
        parts.insert(0,section('插图原始记录与缺口',[d.get('xlabel','x'),d.get('ylabel','y'),'原表行'],[[x['x'],x['y'],x.get('row')] for x in vals],[1]))
    return parts

def amount(text):return sum(1 if unicodedata.east_asian_width(c) in 'WF' else .55 for c in str(text))
def wrap(text,limit):
    lines=[];current=''
    for char in str(text):
        if char=='\n' or (current and amount(current+char)>limit):
            lines.append(current);current=''
        if char!='\n':current+=char
    return lines+[current] if current or not lines else lines

def draw_page(title,cols,rows,scales,numeric):
    ET.register_namespace('',NS);w=900;margin=24;cw=(w-2*margin)/len(cols);f=16
    def lines(val):return wrap('缺测' if val is None else val,max(4,(cw-16)/f))
    hheads=max(len(lines(x)) for x in cols)*21+14
    heights=[max(len(lines(x)) for x in row)*21+15 for row in rows];height=68+hheads+sum(heights)+22
    root=ET.Element('{'+NS+'}svg',{'viewBox':f'0 0 {w} {height}','width':f'{w}px','height':f'{height}px','font-family':choose()[0]})
    def put(tag,**kwargs):return ET.SubElement(root,'{'+NS+'}'+tag,{k.replace('_','-'):str(v) for k,v in kwargs.items()})
    put('rect',x=0,y=0,width=w,height=height,fill='white')
    put('text',x=margin,y=41,font_size=25,font_weight='bold',fill='#173c42').text=title
    y=62
    for idx,(row,rh) in enumerate(zip([cols]+rows,[hheads]+heights)):
        put('rect',x=margin,y=y,width=w-2*margin,height=rh,fill='#dcebe7' if idx==0 else ('#f2f5f4' if idx%2==0 else '#ffffff'))
        for j,val in enumerate(row):
            x=margin+j*cw
            if idx>0 and j in numeric and type(val) in (int,float) and math.isfinite(val) and scales[j]>0:
                # A common centre line distinguishes positive and negative values.
                center=x+cw/2;delta=(cw*.43)*val/scales[j]
                put('rect',x=min(center,center+delta),y=y+rh-6,width=abs(delta),height=3,fill='#28756e' if val>=0 else '#975925')
            for k,s in enumerate(lines(val)):
                put('text',x=x+7,y=y+22+21*k,font_size=f,font_weight='bold' if idx==0 else 'normal',fill='#182b31').text=s
        y+=rh
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)

def make(root,work,stage,plan,product,rendered,ledger):
    dest=stage if plan.get('deliver_atlas') else work
    sections=groups(stage,product,plan)
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill,Font,Alignment
    import fitz,cairosvg
    book=Workbook();book.remove(book.active);pdf=fitz.open();pages=[]
    for j,sec in enumerate(sections,1):
        cols=sec['columns'];rows=sec['rows'];sh=book.create_sheet(f'{j:02}')
        sh.append(cols)
        for line in rows:sh.append(line)
        for row in sh.iter_rows():
            for cell in row:
                if isinstance(cell.value,str):cell.data_type='s'
                cell.alignment=Alignment(wrap_text=True,vertical='top')
        for c in sh[1]:c.font=Font(bold=True);c.fill=PatternFill('solid',fgColor='DAEAE4')
        sh.freeze_panes='B2';sh.auto_filter.ref=sh.dimensions
        for col in sh.columns:sh.column_dimensions[col[0].column_letter].width=min(50,max(12,max(amount(c.value or '') for c in col)+4))
        for offset in range(0,len(cols),5):
            use=list(range(offset,min(offset+5,len(cols))));nums={n for n,k in enumerate(use) if k in sec['numeric']}
            scales=[max([abs(r[k]) for r in rows if type(r[k]) in (int,float) and math.isfinite(r[k])]+[0]) for k in use]
            startrows=range(0,max(1,len(rows)),10)
            for start in startrows:
                small=[[row[k] for k in use] for row in rows[start:start+10]]
                svg=draw_page(sec['title'],[cols[k] for k in use],small,scales,nums)
                name=f'atlas-{len(pages)+1:02}.svg';(dest/name).write_bytes(svg)
                with fitz.open('pdf',cairosvg.svg2pdf(bytestring=svg)) as part:pdf.insert_pdf(part)
                pages.append({'file':name,'group':j,'rows':[start+1,start+len(small)],'source_columns':[k+1 for k in use]})
    pdf.save(dest/'atlas.pdf',deflate=True);pdf.close();book.save(dest/'atlas.xlsx')
    write(dest/'atlas.json',{'sections':sections,'pages':pages})
    return []
