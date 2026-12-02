"""Edit requested SVG elements by their real IDs, retaining unrelated subtrees and namespaces."""
from copy import deepcopy
from lxml import etree
from casework import write
from evidence import inside,digest
def patch_text(element,old,new):
    if not old:raise ValueError('Supply nonempty old text.')
    slots=[]
    def walk(el):
        if el.text is not None: slots.append((el,'text'))
        for child in el:
            walk(child)
            if child.tail is not None:slots.append((child,'tail'))
    walk(element)
    strings=[getattr(e,k) for e,k in slots];total=''.join(strings)
    if total.count(old)!=1:raise ValueError('Old text missing or ambiguous on selected SVG element: '+old)
    begin=total.index(old);end=begin+len(old);pos=0
    for (e,k),s in zip(slots,strings):
        stop=pos+len(s)
        if pos<end and stop>begin:setattr(e,k,s[:max(0,begin-pos)]+(new if pos<=begin<stop else '')+s[max(0,end-pos):])
        pos=stop
def build(p,root,out,mode):
    src=inside(root,p['starting_svg'])
    tree=etree.parse(str(src),etree.XMLParser(remove_blank_text=False,resolve_entities=False,no_network=True))
    indexed={}
    for e in tree.iter():
        if isinstance(e.tag,str) and e.get('id'):
            if e.get('id') in indexed:raise ValueError('Duplicate input SVG ID: '+e.get('id'))
            indexed[e.get('id')]=e
    changes=[]
    for edit in p['edits']:
        e=indexed.get(edit['id'])
        if e is None:raise ValueError('Unknown original SVG ID: '+edit['id'])
        before=etree.tostring(e,encoding='unicode',with_tail=False)
        if 'text' in edit:patch_text(e,edit['old'],edit['text'])
        for attr,val in edit.get('attributes',{}).items():
            if attr not in ('fill','stroke','stroke-width','stroke-dasharray','marker-start','marker-end','opacity','font-size','d','points','x','y','transform'):
                raise ValueError('Unsupported SVG edit property: '+attr)
            styles=[item.strip() for item in (e.get('style') or '').split(';') if item.strip()]
            if any(item.split(':',1)[0].strip()==attr for item in styles):
                e.set('style',';'.join((attr+':'+str(val)) if i.split(':',1)[0].strip()==attr else i for i in styles))
            else:e.set(attr,str(val))
        after=etree.tostring(e,encoding='unicode',with_tail=False)
        if before==after:raise ValueError('Requested edit had no effect on '+edit['id'])
        changes.append({'id':edit['id'],'old':edit.get('old'),'new':edit.get('text'),'attributes':edit.get('attributes',{}),'sources':edit.get('sources',[])})
    if not changes:raise ValueError('Supply case-specific edits to the original SVG.')
    tree.write(str(out/'figure.svg'),encoding='UTF-8',xml_declaration=True)
    write(out/'edit-log.json',{'original':p['starting_svg'],'sha256':digest(src),'changes':changes})
    return {'editable':'figure.svg','edits':len(changes)}
