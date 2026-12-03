"""Attach source-aware accessible descriptions and produce an ordered reading alternative with native table values."""
from pathlib import Path
from io import BytesIO
from html import escape
import zipfile
from lxml import etree
from casework import write
SVG='http://www.w3.org/2000/svg'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
def short_refs(refs):return ' · '.join(dict.fromkeys(r.get('file','')+' '+r.get('loc','') for r in refs if r.get('file')))
def put_desc(el,label,desc):
    for tag,text in [('title',label),('desc',desc)]:
        child=el.find('{'+SVG+'}'+tag)
        if child is None:child=etree.Element('{'+SVG+'}'+tag);el.insert(0 if tag=='title' else 1,child)
        if not child.text:child.text=text
    el.set('role','group');el.set('aria-label',label)
def graph(path,plan):
    tree=etree.parse(str(path),etree.XMLParser(resolve_entities=False,no_network=True));root=tree.getroot()
    root.set('role','img');title=plan.get('title','Figure');put_desc(root,title,plan.get('caption') or title);root.set('role','img')
    ids={e.get('id'):e for e in root.iter() if isinstance(e.tag,str) and e.get('id')};nodes={n['id']:n for n in plan.get('nodes',[])}
    rows=[]
    for key,node in nodes.items():
        if key not in ids:continue
        label=node['label'];group=next((g.get('label','') for g in plan.get('groups',[]) if g.get('id')==node.get('group')),'')
        desc=' · '.join(x for x in [group,node.get('qualifier',''),short_refs(node.get('sources',[]))] if x)
        put_desc(ids[key],label,desc or label);rows.append({'id':key,'label':label,'details':desc,'type':'entity'})
    for e in root.iter():
        if not isinstance(e.tag,str) or not e.get('data-from'):continue
        a,b=e.get('data-from'),e.get('data-to');kind=e.get('data-relation','')
        rel=plan.get('legend',{}).get(kind,kind);left=nodes.get(a,{}).get('label',a);right=nodes.get(b,{}).get('label',b)
        for key,side in [(a,'left'),(b,'right')]:
            node=nodes.get(key,{})
            if sum(1 for v in nodes.values() if v.get('label')==node.get('label'))>1:
                name=node['label']+' · '+(node.get('qualifier') or key)
                if side=='left':left=name
                else:right=name
        text=f'{left} → {right}';put_desc(e,text,rel);rows.append({'id':e.get('id'),'label':text,'details':rel,'type':'connection'})
    if not rows:
        seen=set()
        for e in root.xpath('//*[local-name()="text"]'):
            value=' '.join(''.join(e.itertext()).split())
            if not value or value in seen:continue
            seen.add(value);rows.append({'label':value,'details':'','type':'figure text'})
        # Preserve original labels and chart scales in the semantic reading copy.
    tree.write(str(path),encoding='UTF-8',xml_declaration=True)
    return [{'title':title,'objects':rows,'tables':[]}]
def deck(path,plan):
    from pptx import Presentation
    prs=Presentation(path);result=[];repl={}
    designated={e['slide'] for e in plan.get('edits',[])+plan.get('chart_edits',[])}
    selection=plan.get('reading_order',{}).get('pages')
    if selection is None:selection=sorted(designated) if plan.get('starting_deck') and designated else list(range(1,len(prs.slides)+1))
    if not all(type(p)==int and 1<=p<=len(prs.slides) for p in selection):raise ValueError('Reading pages exceed the original deck.')
    for n,s in enumerate(prs.slides,1):
        title=s.shapes.title.text if s.shapes.title is not None else f'Page {n}';items=[];tables=[]
        spec=plan.get('slides',[]);refs=short_refs(spec[n-1].get('sources',[])) if n<=len(spec) else ''
        for sh in sorted(s.shapes,key=lambda o:((o.top or 0),(o.left or 0),o.shape_id)):
            if sh.has_table:
                grid=[[c.text for c in row.cells] for row in sh.table.rows];tables.append(grid)
                label=sh.name;detail=f'{len(grid)} 行，{len(grid[0]) if grid else 0} 列。'+(' / '.join(grid[0]) if grid else '')
            elif sh.has_chart:
                label=sh.name;detail=[]
                for pl in sh.chart.plots:
                    try:cats=[str(c.label) for c in pl.categories]
                    except (AttributeError,ValueError):cats=[]
                    vals=list(pl.series);count=max([len(cats)]+[len(v.values) for v in vals])
                    matrix=[['分类']+[v.name or '系列' for v in vals]]
                    for j in range(count):matrix.append([cats[j] if j<len(cats) else str(j+1)]+[str(v.values[j]) if j<len(v.values) and v.values[j] is not None else '缺测' for v in vals])
                    tables.append(matrix);detail.append('，'.join(v.name or '系列' for v in vals)+f'，{count} 类')
                detail='。'.join(detail)
            elif sh.has_text_frame:
                label=sh.text.strip()
                if not label:continue
                detail='';label=label[:900]
            else:label=sh.name;detail=(spec[n-1].get('source_label','') if n<=len(spec) else '')
            items.append({'id':sh.shape_id,'label':label,'details':detail,'type':str(sh.shape_type)})
            if n in selection:
                nv=sh._element.xpath('./*/p:cNvPr')
                if nv and not nv[0].get('descr'):
                    nv[0].set('descr',' '.join(v for v in [label,detail,refs] if v)[:1200])
        result.append({'title':title,'objects':items,'tables':tables})
        if n in selection:repl[str(s.part.partname).lstrip('/')]=s.part.blob
    if repl:
        buf=BytesIO()
        with zipfile.ZipFile(path) as src,zipfile.ZipFile(buf,'w') as dst:
            for member in src.infolist():dst.writestr(member,repl.get(member.filename,src.read(member)))
        path.write_bytes(buf.getvalue())
    return result
def html(pages):
    out=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>可读图稿与报告</title><style>body{max-width:54rem;margin:2rem auto;padding:0 1.2rem;font:1.1rem/1.65 system-ui;color:#172c30;background:#fff}section{border-top:2px solid #42766d;padding:1rem 0}h1{font-size:1.65rem}h2{font-size:1.32rem}small{color:#364d50}td,th{padding:.4rem .7rem;border-bottom:1px solid #acbcbb;text-align:left}th{background:#eef4f3}table{border-collapse:collapse;margin:1rem 0}a{color:#075e69}li{margin:.35rem 0}@media print{nav{display:none}section{break-inside:avoid}}</style><main><h1>'+escape(pages[0]['title'] if pages else '阅读稿')+'</h1>']
    if len(pages)>1:out.append('<nav aria-label="页目录"><ol>'+''.join(f'<li><a href="#p{n}">{escape(p["title"])}</a></li>' for n,p in enumerate(pages,1))+'</ol></nav>')
    for n,p in enumerate(pages,1):
        out.append(f'<section id="p{n}">')
        if len(pages)>1:out.append('<h2>'+escape(p['title'])+'</h2>')
        for grid in p.get('tables',[]):
            if not grid:continue
            out.append('<table><thead><tr>'+''.join('<th scope="col">'+escape(str(c))+'</th>' for c in grid[0])+'</tr></thead><tbody>')
            for r in grid[1:]:out.append('<tr>'+''.join('<td>'+escape(str(c))+'</td>' for c in r)+'</tr>')
            out.append('</tbody></table>')
        items=[x for x in p['objects'] if x.get('label')!=p['title'] and not (p.get('tables') and x.get('type')=='figure text' and str(x['label']).replace('.','',1).lstrip('-−').isdigit())]
        if items:
            out.append('<ol>')
            for x in items:out.append('<li>'+escape(str(x['label']))+(' <small>'+escape(str(x['details']))+'</small>' if x.get('details') else '')+'</li>')
            out.append('</ol>')
        out.append('</section>')
    return ''.join(out)+'</main></html>\n'
def apply(root,work,stage,plan,product):
    # Protected originals receive an explicitly separate accessible derivative unless the task authorizes changing the primary.
    import shutil
    target=stage/product['editable'];opts=plan.get('reading_order',{})
    dest=stage if plan.get('deliver_reading') else work
    native=target if opts.get('primary') and not (plan.get('starting_deck') or plan.get('starting_svg')) else dest/('reading-copy'+target.suffix)
    if native!=target:shutil.copyfile(target,native)
    pages=graph(native,plan) if native.suffix.lower()=='.svg' else deck(native,plan)
    if target.suffix.lower()=='.svg' and (stage/'data-map.json').exists():
        from casework import read
        m=read(stage/'data-map.json')
        if m.get('pairs'):
            levels=list(map(str,m['fields']['levels']));grid=[['配对键',*levels,'差值']]
            for r in m['pairs']:
                vals=[r['cells'].get(k,{}).get('value') for k in levels]+[r.get('difference')]
                grid.append([r['pair']]+[format(v,'.8g') if v is not None else '缺测' for v in vals])
            pages[0]['tables'].append(grid)
        elif m.get('marks'):
            def display(value):return '缺测' if value is None else str(value)
            grid=[['系列','横坐标','读数','误差范围','原表位置']]
            for item in m['marks']:grid.append([display(item.get(k)) for k in ('series','x','y','error','location')])
            pages[0]['tables'].append(grid)
    inset=stage/'inset-data-map.json'
    if target.suffix.lower()=='.svg' and inset.is_file():
        from casework import read
        spec=plan.get('inset',{});grid=[[spec.get('xlabel','横坐标'),spec.get('ylabel','读数'),'原始行']]
        for row in read(inset):grid.append([str(row['x']),str(row['y']) if row['y'] is not None else '缺测',str(row['row'])])
        pages[0]['tables'].append(grid)
    (dest/'reading.html').write_text(html(pages),encoding='utf-8')
    write(dest/'reading-order.json',{'editable':native.name,'pages':pages})
    return native==target
