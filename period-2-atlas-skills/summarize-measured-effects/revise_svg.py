"""Make local changes in existing SVG objects and preserve text run boundaries."""
from lxml import etree
from materials import write_json


def text_parts(node):
    yield node,'text'
    for child in node:
        if isinstance(child.tag,str) and etree.QName(child).localname in ('tspan','textPath','a'):
            yield from text_parts(child)
        yield child,'tail'


def edit(topic,plan,book,out):
    spec=plan['edit_svg'];source=spec['path']
    tree=etree.parse(str(book.file(source)),etree.XMLParser(resolve_entities=False,no_network=True))
    nodes=tree.xpath('//*[@id]')
    objects={x.get('id'):x for x in nodes}
    if len(objects)!=len(nodes):raise ValueError('An original SVG object ID occurs more than once.')
    before={id:etree.tostring(n,method='c14n') for id,n in objects.items()};changes=[]
    for op in spec['operations']:
        key=op['id'];field=op['attribute'];node=objects[key]
        old,new=op['before'],op['after']
        ref=book.evidence(op['ref'],'revision/'+key)
        if field=='text':
            if etree.QName(node).localname not in ('text','tspan','textPath'):raise ValueError('Select a native SVG text object.')
            spans=list(text_parts(node));s=''.join(getattr(n,k) or '' for n,k in spans)
            if not old or s.count(old)!=1:raise ValueError('Select a unique original phrase within the object.')
            lo=s.index(old);hi=lo+len(old);offset=0
            for n,k in spans:
                val=getattr(n,k) or '';length=len(val);end=offset+length
                if offset<hi and end>lo:
                    first=max(offset,lo);last=min(end,hi)
                    replacement=new[(first-lo)*len(new)//len(old):(last-lo)*len(new)//len(old)]
                    setattr(n,k,val[:first-offset]+replacement+val[last-offset:])
                offset=end
        else:
            allowed={'fill','stroke','stroke-width','stroke-dasharray','marker-end','marker-start','opacity','font-size','x','y','d','points'}
            if field not in allowed:raise ValueError('Choose an editable graphic property.')
            css=[x.strip() for x in (node.get('style') or '').split(';') if x.strip()]
            positions=[i for i,s in enumerate(css) if s.partition(':')[0].strip()==field]
            actual=css[positions[0]].partition(':')[2].strip() if positions else node.get(field)
            if len(positions)>1 or str(old)!=actual:raise ValueError('The specified original graphic property differs.')
            if field.startswith('marker-') and new!='none':
                if not str(new).startswith('url(#') or not str(new).endswith(')') or new[5:-1] not in objects:
                    raise ValueError('Select an existing original SVG marker.')
            if positions:css[positions[0]]=field+':'+str(new);node.set('style',';'.join(css))
            else:node.set(field,str(new))
        book.remember('original/'+key,source,{'id':key,'attribute':field},old)
        changes.append({'id':key,'attribute':field,'before':old,'after':new,'authority':ref})
    if not changes:raise ValueError('The edit list is empty.')
    altered=[k for k,n in objects.items() if before[k]!=etree.tostring(n,method='c14n')]
    tree.write(str(out/'plate.svg'),encoding='UTF-8',xml_declaration=True)
    write_json(out/'changes.json',{'operations':changes,'changed_subtrees':altered,'original_id_count':len(nodes)})
    return {'file':'plate.svg','edits':changes,'pages':1}
