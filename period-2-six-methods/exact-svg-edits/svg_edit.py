"""Edit requested SVG elements by their real IDs, retaining unrelated subtrees and namespaces."""
import shutil
from urllib.parse import urlsplit,unquote
from pathlib import Path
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
    from richtext import replace_slots
    replace_slots(slots,old,new)
def local_media(tree,src,root,out):
    copied=[]
    for el in tree.iter():
        if el.tag.rsplit('}',1)[-1] not in ('image','use','feImage'):continue
        for key in ['href','{http://www.w3.org/1999/xlink}href']:
            value=el.get(key)
            if not value or value.startswith(('#','data:')):continue
            link=urlsplit(value)
            if link.scheme or link.netloc:raise ValueError('A referenced image needs a local source copy: '+value)
            target=(src.parent/unquote(link.path)).resolve()
            if not target.is_relative_to(root.resolve()) or not target.is_file():raise ValueError('Missing local SVG resource: '+value)
            rel='media/'+digest(target)[:12]+'-'+target.name;dst=out/rel;dst.parent.mkdir(exist_ok=True)
            shutil.copyfile(target,dst);el.set(key,rel+(('#'+link.fragment) if link.fragment else ''))
            copied.append({'source':value,'asset':rel,'sha256':digest(target)})
    return copied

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
        if edit.get('expected_attributes'):
            from svg_corrections import value
            for attr,want in edit['expected_attributes'].items():
                if value(e,attr)!=want:raise ValueError('The expected original attribute has changed: '+edit['id']+' / '+attr)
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
        changes.append({'id':edit['id'],'old':edit.get('old'),'new':edit.get('text'),'attributes':edit.get('attributes',{}),'expected_attributes':edit.get('expected_attributes',{}),'sources':edit.get('sources',[])})
    if not changes:raise ValueError('Supply case-specific edits to the original SVG.')
    media=local_media(tree,src,root,out)
    tree.write(str(out/'figure.svg'),encoding='UTF-8',xml_declaration=True)
    write(out/'edit-log.json',{'original':p['starting_svg'],'sha256':digest(src),'changes':changes,'local_media':media})
    return {'editable':'figure.svg','edits':len(changes)}
