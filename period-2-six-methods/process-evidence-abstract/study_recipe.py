"""Combine the source workflow with raw measured values as two editable panels."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import shutil
from casework import write
from fonts import choose

def linear_order(plan):
    nodes={n['id']:n for n in plan['nodes']}
    edges=plan['edges'];reach={e['from']:e for e in edges}
    before={e['to'] for e in edges}
    roots=[n for n in nodes if n not in before]
    if not 2<=len(nodes)<=5 or len(roots)!=1 or len(reach)!=len(edges) or len(before)!=len(edges):return None
    if len(edges)!=len(nodes)-1 or any(e.get('type') not in ('flow','sequence','transfer') for e in edges):return None
    path=[];current=roots[0]
    while current:
        path.append(current);current=reach[current]['to'] if current in reach else None
    return (path,reach) if len(path)==len(nodes) else None

def draw_linear(plan,title,scene):
    from diagram import NS,PALETTE,add,label,marker_defs,line,edge_style,wrap
    path,reaching=scene;nodes={n['id']:n for n in plan['nodes']};groups={g['id']:g['label'] for g in plan['groups']}
    boxes=[];y=58
    for k,ident in enumerate(path):
        t=nodes[ident];n_lines=wrap(t['label'],20)
        g_lines=wrap(groups[t['group']],22)
        h=31+17*len(g_lines)+20*len(n_lines)
        boxes.append((ident,y,h,n_lines,g_lines,k));y+=h+25
    box_height=y-4
    svg=ET.Element(f'{{{NS}}}svg',{'viewBox':f'0 0 425 {box_height}','fill':'black'})
    marker_defs(svg)
    label(svg,22,34,title,25,weight='bold')
    br=add(svg,'g',id='workflow')
    for index,(ident,y,h,rows,names,k) in enumerate(boxes):
        node=add(br,'g',id=ident)
        add(node,'rect',x=24,y=y,width=372,height=h,rx=5,fill=PALETTE[k%len(PALETTE)],fill_opacity=.62,stroke='black',stroke_width=1)
        for j,name in enumerate(names):label(node,42,y+24+j*17,name,14,weight='bold')
        for j,row in enumerate(rows):label(node,42,y+45+(len(names)-1)*17+j*20,row,19)
        if index+1<len(boxes):
            e=reaching[ident]
            rail=line(br,215,y+h,215,boxes[index+1][1],id=e.get('id','flow-'+ident),stroke='black',stroke_width=1.7)
            edge_style(rail,e.get('type','flow'))
            add(rail,'title').text=e.get('label',e.get('type','flow'))
    return svg

def combine(plan,root,out):
    from diagram import NS,build as draw_diagram,add,label,wrap
    from observed_span import build as draw_series
    language=plan['study_panel'].get('language')
    phase='材料与流程' if language!='en' else 'Materials and procedure'
    record='实测结果' if language!='en' else 'Measured results'
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);process=folder/'process';values=folder/'values'
        process.mkdir();values.mkdir()
        sequence={k:v for k,v in plan.items() if k!='study_panel'}
        sequence.update(title=phase,composition=None)
        draw_diagram(sequence,root,process,'abstract')
        draw_series({'title':record,'inset':plan['study_panel'],'font':plan.get('font')},root,values)
        sequence_order=linear_order(sequence)
        left=draw_linear(sequence,phase,sequence_order) if sequence_order else ET.parse(process/'figure.svg').getroot()
        right=ET.parse(values/'figure.svg').getroot()
        for name in ('inset-data-map.json','observed-summary.json'):shutil.copy2(values/name,out/name)
    # Keep each panel internally editable. A root viewBox above both named subfigures controls print size.
    views=[list(map(float,x.get('viewBox').split())) for x in (left,right)]
    width=1100;positions=[(20,435),(470,610)]
    title=wrap(plan['title'],(width-55)/30)
    y=62+34*(len(title)-1)
    heights=[w*box[3]/box[2] for (_,w),box in zip(positions,views)]
    height=y+max(heights)+16;mm=plan.get('width_mm',180)
    doc=ET.Element(f'{{{NS}}}svg',{'width':f'{mm}mm','height':f'{mm*height/width:.3f}mm','viewBox':f'0 0 {width} {height}',
        'font-family':choose(plan.get('font'))[0],'fill':'black'})
    add(doc,'rect',x=0,y=0,width=width,height=height,fill='white')
    for j,s in enumerate(title):label(doc,26,38+34*j,s,29,weight='bold')
    add(doc,'line',x1=462,y1=y+20,x2=462,y2=height-12,stroke='#d0dce1',stroke_width=1)
    for name,panel,(x,w),h in zip(('source-process','source-observation'),(left,right),positions,heights):
        for k,v in {'id':name,'x':x,'y':y,'width':w,'height':h}.items():panel.set(k,str(v))
        doc.append(panel)
    ET.ElementTree(doc).write(out/'figure.svg',encoding='utf8',xml_declaration=True)
    write(out/'figure-plan.json',plan)
    write(out/'panel-sources.json',{'source-process':[r for e in plan['edges'] for r in e.get('sources',[])],
                                  'source-observation':plan['study_panel_sources'],
                                  'display':['source-process','source-observation']})
    return {'editable':'figure.svg','relation_count':len(plan['edges']),'panel_count':2,'result_map':'observed-summary.json'}
