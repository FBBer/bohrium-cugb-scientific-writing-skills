"""Resolve requested local edits against exact SVG IDs and observed original values."""
from lxml import etree
from source_draft import Records,require_text,unique_refs,infer_title
from evidence import inside,digest

ATTRIBUTES={'fill','stroke','stroke-width','stroke-dasharray','marker-start','marker-end','opacity','font-size','d','points','x','y','transform'}

def value(element,key):
    styles=[entry.strip().partition(':') for entry in (element.get('style') or '').split(';') if entry.strip()]
    css=[part.strip() for name,colon,part in styles if colon and name.strip()==key]
    if len(css)>1:raise ValueError(f'Conflicting inline {key} styles on the original object.')
    return css[0] if css else element.get(key)

def scene(original):
    tree=etree.parse(str(original),etree.XMLParser(remove_blank_text=False,resolve_entities=False,no_network=True))
    index={}
    for e in tree.xpath('//*[@id]'):
        k=e.get('id')
        if k in index:raise ValueError(f'Original SVG repeats the object ID {k!r}.')
        index[k]=e
    return tree,index

def draft(root,opts):
    src=inside(root,opts.original_svg)
    t=Records(root,opts.source,opts.sheet,opts.header_row)
    _,index=scene(src)
    ident=t.col('id','object_id','对象编号',required=True)
    prop=t.col('property','attribute','属性',required=True)
    before=t.col('old','original','原值',required=True)
    after=t.col('new','replacement','新值',required=True)
    records=[];refs=[];seen=set()
    for row,fields in t.rows:
        key=require_text(fields[ident],'SVG ID');attr=require_text(fields[prop],'SVG property')
        old=require_text(fields[before],'original value');new=require_text(fields[after],'replacement')
        if old==new:raise ValueError(f'Row {row} declares the same old and new value.')
        if (key,attr) in seen:raise ValueError(f'Row {row} repeats the same change target.')
        seen.add((key,attr))
        if key not in index:raise ValueError(f'Row {row} names a nonexistent SVG object {key!r}.')
        element=index[key]
        sources=[t.ref(row,c,fields[c]) for c in (ident,prop,before,after)]
        edit={'id':key,'sources':sources}
        if attr=='text':
            # Reuse the native text editing behavior, including formatting across tspans.
            from svg_edit import patch_text
            clone=etree.fromstring(etree.tostring(element,with_tail=False))
            patch_text(clone,old,new)
            edit.update(old=old,text=new)
        else:
            if attr not in ATTRIBUTES:raise ValueError(f'Row {row} names an unsupported attribute.')
            if value(element,attr)!=old:raise ValueError(f'Original {attr} on {key} does not match row {row}.')
            if attr in ('marker-start','marker-end') and new!='none':
                import re
                match=re.fullmatch(r'url\(#([^)]+)\)',new)
                if not match or match[1] not in index or etree.QName(index[match[1]]).localname!='marker':
                    raise ValueError('Use none or the exact ID of an original SVG marker definition.')
            edit.update(attributes={attr:new},expected_attributes={attr:old})
        records.append(edit);refs.extend(sources)
    return {'title':infer_title(root,src.stem),'starting_svg':opts.original_svg,'edits':records,
            'sources':unique_refs(refs),'source_revision_sha256':digest(src)},[opts.original_svg,opts.source],['Reopen the original and revised diagram; check the changed objects and nearby scientific labels.']
