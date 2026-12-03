"""Keep parallel groups at the same horizontal stage when explicit source dependencies define a DAG."""
from graphlib import TopologicalSorter,CycleError

ORDERED={'flow','sequence','transfer','activates','inhibits','signal'}

def directional_edges(plan):
    owners={n['id']:n['group'] for n in plan['nodes']}
    return [dict(edge=e.get('id'),upstream=owners[e['from']],downstream=owners[e['to']],sources=e.get('sources',[]))
            for e in plan['edges'] if e.get('type','flow') in ORDERED and owners[e['from']]!=owners[e['to']]]

def stages(plan):
    names=[g['id'] for g in plan['groups']]
    dependencies={g:set() for g in names}
    edges=directional_edges(plan)
    if not edges:return None
    for e in edges:dependencies[e['downstream']].add(e['upstream'])
    try:ordered=list(TopologicalSorter(dependencies).static_order())
    except CycleError:return None
    levels={}
    for g in ordered:levels[g]=max((levels[parent]+1 for parent in dependencies[g]),default=0)
    return [[n for n in names if levels[n]==k] for k in range(max(levels.values())+1)]
