"""Compare editable source subtrees by stable object ID, including unchanged neighbours."""
from hashlib import sha256
from lxml import etree as X
from svg_edit import build as edit
from evidence import inside
from casework import write
def tree_map(path):
    tree=X.parse(str(path),X.XMLParser(resolve_entities=False,no_network=True,remove_blank_text=True))
    objects={}
    for el in tree.xpath('//*[@id]'):
        key=el.get('id')
        if key in objects:raise ValueError('Ambiguous original SVG identifier: '+key)
        objects[key]=sha256(X.tostring(el,method='c14n',with_comments=False)).hexdigest()
    return objects
def build(p,root,out,mode):
    before=tree_map(inside(root,p['starting_svg']));product=edit(p,root,out,mode)
    after=tree_map(out/product['editable']);targets={e['id'] for e in p['edits']}
    entries=[]
    for key in sorted(set(before)|set(after)):
        a,b=before.get(key),after.get(key)
        state='added' if a is None else 'removed' if b is None else 'equal' if a==b else 'changed'
        entries.append({'id':key,'requested':key in targets,'subtree':state,'before':a,'after':b})
    write(out/'svg-object-diff.json',entries)
    return dict(product,object_comparison='svg-object-diff.json')
