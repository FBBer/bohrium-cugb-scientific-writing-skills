"""Check the exact old-to-new instruction while inspecting every other visible object and chart/table cell."""
from casework import write
from evidence import inside
from deck_content import content
from copy import deepcopy

def select(page,edit):
    hits=[(sid,rec) for sid,rec in page['objects'].items() if sid==edit.get('shape_id') or rec['name']==edit.get('name')]
    if len(hits)!=1:raise ValueError('Each revision must uniquely identify an original object.')
    return hits[0]

def audit(original,edited,plan):
    before=content(original);after=content(edited);expected=deepcopy(before);edits=[]
    for change in plan.get('edits',[]):
        n=change['slide'];page=expected[n-1]
        if change.get('target')=='notes':k='notes';owner=page;sid=None
        else:
            sid,rec=select(page,change);owner=rec['fields']
            k='cell/%d/%d'%tuple(change['cell']) if 'cell' in change else 'text'
        if k not in owner or str(owner[k]).count(change['old'])!=1:raise ValueError('Ambiguous old value in source revision.')
        old=owner[k];owner[k]=old.replace(change['old'],change['text'],1)
        edits.append({'slide':n,'object':sid,'field':k,'before':old,'expected':owner[k]})
    for change in plan.get('chart_edits',[]):
        n=change['slide'];sid,rec=select(expected[n-1],change)
        fields=rec['fields'];pairs=[]
        for key,val in fields.items():
            if key.startswith('series/') and val==change['series']:
                _,plot,j=key.split('/')
                for cat,tag in fields.items():
                    if cat.startswith('category/'+plot+'/') and tag==str(change['category']):
                        pairs.append(f'value/{plot}/{j}/'+cat.split('/')[-1])
        if len(pairs)!=1:raise ValueError('Chart series/category must select one native cell.')
        k=pairs[0];old=fields[k];fields[k]=float(change['value'])
        edits.append({'slide':n,'object':sid,'field':k,'before':old,'expected':fields[k]})
    issues=[];checked=0
    if len(before)!=len(after):issues.append('Slide count changed.')
    for a,b in zip(expected,after):
        n=a['number']
        if a['notes']!=b['notes']:issues.append(f'Slide {n}: speaker notes differ from the requested result.')
        for sid,want in a['objects'].items():
            got=b['objects'].get(sid)
            if got is None or want['kind']!=got['kind']:issues.append(f'Slide {n}, object {sid}: lost or substituted.');continue
            for key in sorted(set(want['fields'])|set(got['fields'])):
                checked+=1
                if key not in want['fields'] or key not in got['fields'] or want['fields'][key]!=got['fields'][key]:
                    issues.append(f'Slide {n}, object {sid}, {key}: unexpected content.')
        extras=[r for k,r in b['objects'].items() if k not in a['objects']]
        note=plan.get('reading_note') or {}
        if n==note.get('slide'):
            notes=[r for r in extras if r['name']=='Source reading note' and r['fields'].get('text')==note['text']]
            if len(notes)!=1:issues.append(f'Slide {n}: source note absent or duplicated.')
            extras=[r for r in extras if r not in notes]
        if extras:issues.append(f'Slide {n}: additional unrequested object.')
    return {'source_slides':len(before),'requested_changes':edits,'checked_native_fields':checked,'issues':issues}

def apply(root,stage,product,plan):
    if not plan.get('starting_deck') or not (plan.get('edits') or plan.get('chart_edits')):return []
    report=audit(inside(root,plan['starting_deck']),stage/product['editable'],plan)
    write(stage/'revision-scope.json',report);return report['issues']
