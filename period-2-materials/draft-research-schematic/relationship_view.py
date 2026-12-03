"""An editable overview and a second reading of every directed relationship."""
from pathlib import Path
from xml.etree import ElementTree as ET
from casework import write
from diagram import build as network, add, label, line, wrap, edge_style, STYLE, NS
from fonts import choose

HEADINGS = {
    'scheme': ('关系核对', 'Relationship register'),
    'pathway': ('作用方向与证据', 'Interactions and evidence'),
    'apparatus': ('装置通道与测点', 'Instrument and signal channels'),
    'abstract': ('证据与适用范围', 'Evidence and scope'),
}
def chinese(plan):
    return any('\u3400' <= x <= '\u9fff' for x in plan['title'])
def text_lines(group, x, y, value, measure, size=15, weight='normal'):
    rows = wrap(value, max(3,measure / size))
    for i, row in enumerate(rows):
        label(group,x,y+i*(size+4),row,size,weight=weight)
    return max(1,len(rows))*(size+4)
def source_loc(edge):
    from collections import defaultdict
    import re
    groups=defaultdict(list)
    for r in edge.get('sources',[]):
        file=str(r.get('file',''));loc=str(r.get('loc',''))
        if loc not in groups[file]:groups[file].append(loc)
    citations=[]
    for file,locs in groups.items():
        csv_cells=[re.fullmatch(r'R(\d+):C(\d+)',x) for x in locs]
        sheet_cells=[re.fullmatch(r"(.+)!([A-Z]+)(\d+)",x) for x in locs]
        if csv_cells and all(csv_cells) and len({m[1] for m in csv_cells})==1:
            compact='R'+csv_cells[0][1]+' · '+', '.join('C'+m[2] for m in csv_cells)
        elif sheet_cells and all(sheet_cells) and len({(m[1],m[3]) for m in sheet_cells})==1:
            compact=sheet_cells[0][1]+'!'+', '.join(m[2]+m[3] for m in sheet_cells)
        else:compact=', '.join(locs)
        citations.append(file+' '+compact)
    return ' · '.join(citations)

def relation_rows(doc, p, mode, y, width):
    left=26; usable=width-2*left
    first=left; action=left+usable*.29; last=left+usable*.54; cite=left+usable*.79
    zh=chinese(p); head=HEADINGS[mode][0 if zh else 1]
    g=add(doc,'g',id='relationship-register')
    label(g,left,y+20,head,19,weight='bold')
    heads=['起点','作用','终点','来源定位'] if zh else ['From','Relation','To','Source']
    for xx,word in zip([first,action,last,cite],heads):label(g,xx,y+50,word,14,weight='bold')
    y+=61; nodes={n['id']:n for n in p['nodes']};entries=[]
    for i,e in enumerate(p['edges']):
        a,b=nodes[e['from']],nodes[e['to']]; kind=e.get('type','flow')
        verb=e.get('label') or p.get('legend',{}).get(kind) or STYLE[kind][2]
        def name(node):return node['label']+(' · '+str(node['qualifier']) if node.get('qualifier') else '')
        evidence=source_loc(e); cells=[name(a),str(verb),name(b),evidence]
        widths=[usable*.26,usable*.21-30,usable*.23,usable*.20]
        tall=max(1,*[len(wrap(c,max(3,w/14))) for c,w in zip(cells,widths)])*18+18
        row=add(g,'g',id=f'register-row-{i+1}')
        add(row,'rect',x=left-7,y=y,width=usable+14,height=tall,fill='#eff5f5' if i%2==0 else '#ffffff')
        text_lines(row,first,y+21,cells[0],widths[0],14)
        arrow=line(row,action,y+15,action+25,y+15,stroke='black',stroke_width=1.7);edge_style(arrow,kind)
        if e.get('certainty')=='indirect':arrow.set('stroke-dasharray','4 3')
        text_lines(row,action+35,y+21,cells[1],widths[1],14)
        text_lines(row,last,y+21,cells[2],widths[2],14)
        text_lines(row,cite,y+21,cells[3],widths[3],13)
        entries.append({'edge':e.get('id',f'edge-{i+1}'),'row_svg':row.get('id'),'from':a['id'],'relation':kind,'to':b['id'],'evidence':e.get('sources',[])})
        y+=tall
    return y+22,entries

def build(plan,root,out,mode):
    product=network(plan,root,out,mode)
    path=out/'figure.svg';(out/'network.svg').write_bytes(path.read_bytes())
    tree=ET.parse(path); svg=tree.getroot()
    x,y,w,h=map(float,svg.get('viewBox').split())
    if mode=='abstract' and plan.get('inset') and plan.get('findings'):
        from finding_view import dominant
        svg, entries = dominant(plan,root,out)
    else:
        bottom, entries=relation_rows(svg,plan,mode,h+8,w)
        svg.set('viewBox',f'0 0 {w:g} {bottom:g}');svg.set('height',f"{plan.get('width_mm',180)*bottom/w:.3f}mm")
        background=svg.find('{'+NS+'}rect')
        if background is not None:background.set('height',str(bottom))
    if plan.get('composition')=='network':
        ET.ElementTree(svg).write(out/'relationship-view.svg',encoding='utf-8',xml_declaration=True)
    else:ET.ElementTree(svg).write(path,encoding='utf-8',xml_declaration=True)
    write(out/'relation-register.json',entries)
    return dict(product,overview='network.svg',evidence_register='relation-register.json')
