"""Verify targeted SVG changes in the actual original objects and reopen the revised drawing."""
from lxml import etree as XML
import re
from sources import write

ATTRS={'stroke','stroke-width','stroke-dasharray','fill','opacity','x','y','marker-start','marker-end','width','height','points','d'}
def slots(node):
    seq=[(node,'text')] if node.text is not None else []
    for ch in node:
        seq.extend(slots(ch))
        if ch.tail is not None:seq.append((ch,'tail'))
    return seq

def replace(node,old,new):
    locations=slots(node)
    content=''.join(getattr(e,k) or '' for e,k in locations)
    if not old or content.count(old)!=1:raise ValueError('The nominated text must occur exactly once inside the original object.')
    left=content.index(old);right=left+len(old);position=0
    for el,k in locations:
        v=getattr(el,k) or '';end=position+len(v)
        if position<right and end>left:
            start_in_range=max(position,left);end_in_range=min(end,right)
            new_start=(start_in_range-left)*len(new)//len(old)
            new_end=(end_in_range-left)*len(new)//len(old)
            setattr(el,k,v[:start_in_range-position]+new[new_start:new_end]+v[end_in_range-position:])
        position=end

def revise(plan,ledger,out):
    source=plan['original_svg'];path=ledger.path(source)
    tree=XML.parse(str(path),XML.XMLParser(resolve_entities=False,no_network=True))
    found={}
    for v in tree.xpath('//*[@id]'):
        key=v.get('id')
        if key in found:raise ValueError('The original SVG repeats an object ID.')
        found[key]=v
    log=[];targets=set()
    baseline={k:XML.tostring(v,method='c14n') for k,v in found.items()}
    for row in plan['changes']:
        key,kind,old,new=[row[x] for x in ('id','property','old','new')]
        if key not in found or (key,kind) in targets or old==new:raise ValueError('Select one actual original object and one distinct change.')
        targets.add((key,kind));v=found[key]
        ledger.add(row['source'],'edit:'+key)
        if kind=='text':replace(v,old,new)
        else:
            if kind not in ATTRS:raise ValueError('Change one supported editable SVG attribute.')
            style=[s.strip() for s in (v.get('style') or '').split(';') if s.strip()]
            css=[s for s in style if s.split(':',1)[0].strip()==kind]
            if len(css)>1 or (css[0].split(':',1)[1].strip() if css else v.get(kind))!=str(old):
                raise ValueError('The supplied original attribute does not match the editable object.')
            if kind.startswith('marker-') and new!='none':
                m=re.fullmatch(r'url\(#([^)]+)\)',new)
                if not m or m[1] not in found or XML.QName(found[m[1]]).localname!='marker':raise ValueError('Choose an actual original marker.')
            if css:v.set('style',';'.join(kind+':'+str(new) if s==css[0] else s for s in style))
            else:v.set(kind,str(new))
        ledger.archive_item(source,{'object_id':key,'property':kind},old,'original:'+key)
        log.append({'id':key,'property':kind,'before':old,'after':new})
    if not log:raise ValueError('At least one scoped SVG edit is needed.')
    for e in tree.xpath('//*[@href or @*[local-name()="href"]]'):
        for k,v in e.attrib.items():
            if k.rsplit('}',1)[-1]=='href' and not str(v).startswith(('#','data:')):
                raise ValueError('Bundle the vector artwork with embedded media first.')
    changed={k for k,v in found.items() if XML.tostring(v,method='c14n')!=baseline[k]}
    write(out/'edit-log.json',{'operations':log,'retained_other_ids':len(found)-len(changed),'changed_subtree_ids':sorted(changed)})
    tree.write(str(out/'figure.svg'),encoding='utf-8',xml_declaration=True)
    return {'editable':'figure.svg','changes':log}
