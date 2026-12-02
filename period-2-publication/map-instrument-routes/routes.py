"""Trace declared apparatus routes through the actual editable SVG along its directed, typed connections."""
from collections import defaultdict
from lxml import etree
from casework import write

def audit(file,routes):
    root=etree.parse(str(file),etree.XMLParser(resolve_entities=False,no_network=True))
    edge_list=root.xpath('//*[@data-from and @data-to and @data-relation]')
    seen=defaultdict(list)
    for e in edge_list:seen[(e.get('data-from'),e.get('data-to'),e.get('data-relation'))].append(e)
    records=[];issues=[]
    for spec in routes:
        name=spec['name'];steps=spec['steps'];nodes=spec['nodes'];parts=[]
        if len(nodes)<2 or len(steps)!=len(nodes)-1:raise ValueError('Provide one route step per neighboring pair.')
        for pos,(a,b,rule) in enumerate(zip(nodes,nodes[1:],steps),1):
            typ=rule['kind'];hits=seen[a,b,typ]
            selected=[e for e in hits if (not rule.get('id') or e.get('id')==rule['id']) and
                      all(rule.get(k) is None or e.get('data-'+k.replace('_','-'))==rule[k] for k in ('from_port','to_port'))]
            row={'step':pos,'from':a,'to':b,'kind':typ,'matches':len(selected)}
            if len(selected)==1:
                e=selected[0];row.update(id=e.get('id'),terminal=e.get('marker-end'),dash=e.get('stroke-dasharray'),from_port=e.get('data-from-port'),to_port=e.get('data-to-port'))
                if rule.get('directional',True) and not e.get('marker-end'):issues.append(f'{name}, step {pos}: arrowhead missing.')
                if not (e.get('points') or e.get('d') or (e.get('x1') is not None and e.get('x2') is not None)):
                    issues.append(f'{name}, step {pos}: no visible connector geometry.')
            else:issues.append(f'{name}, step {pos}: expected a unique directed connection {a} → {b} ({typ}), found {len(selected)}.')
            parts.append(row)
        records.append({'name':name,'steps':parts,'closed_loop':nodes[0]==nodes[-1],'start':nodes[0],'end':nodes[-1]})
    return {'routes':records,'connections_in_figure':len(edge_list),'issues':issues}

def apply(stage,product,plan):
    if not plan.get('route_checks'):return []
    r=audit(stage/product['editable'],plan['route_checks'])
    write(stage/'channel-routes.json',r)
    return r['issues']
