"""Compare named objects against the original SVG or presentation, in their actual slide order."""
from hashlib import sha256
from pathlib import Path
from lxml import etree
from casework import write
from evidence import inside

def canonical(el):
    return etree.tostring(el,method='c14n',exclusive=True,with_comments=False)

def state(path,rule):
    target=rule['id'];scope=rule.get('scope','object')
    if scope not in {'object','text'}:raise ValueError('Use object or text for protection scope.')
    if path.suffix.lower()=='.svg':
        tree=etree.parse(str(path),etree.XMLParser(resolve_entities=False,no_network=True))
        hits=tree.xpath('//*[@id=$target]',target=str(target))
        if len(hits)!=1:raise ValueError('SVG ID missing or ambiguous.')
        el=hits[0]
        data=''.join(el.itertext()).encode() if scope=='text' else canonical(el)
    elif path.suffix.lower()=='.pptx':
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
        deck=Presentation(path);page=rule.get('slide')
        if type(page)!=int or not 1<=page<=len(deck.slides):raise ValueError('Unknown slide number.')
        slide=deck.slides[page-1]
        def traverse(shapes):
            for shape in shapes:
                yield shape
                if shape.shape_type==MSO_SHAPE_TYPE.GROUP:yield from traverse(shape.shapes)
        hits=[s for s in traverse(slide.shapes) if s.shape_id==target]
        if len(hits)!=1:raise ValueError('Shape ID missing or ambiguous.')
        shape=hits[0]
        if scope=='text':
            if shape.has_table:text='\n'.join('\t'.join(c.text for c in row.cells) for row in shape.table.rows)
            elif shape.has_text_frame:text=shape.text
            else:raise ValueError('This object has no text to protect.')
            data=text.encode('utf-8')
        else:
            data=canonical(shape._element)
            if shape.has_chart:data+=canonical(shape.chart._chartSpace)
            if shape.shape_type==MSO_SHAPE_TYPE.PICTURE:data+=shape.image.blob
    else:raise ValueError('Select an SVG or PPTX original.')
    return sha256(data).hexdigest()

def compare(original,current,rules):
    rows=[]
    for r in rules:
        row={'object':r}
        try:
            row['before']=state(original,r);row['after']=state(current,r);row['equal']=row['before']==row['after']
        except (OSError,ValueError,KeyError,IndexError) as e:row.update(equal=False,issue=str(e))
        rows.append(row)
    return rows

def audit(root,stage,product,plan):
    rules=plan.get('protect_objects',[])
    if not rules:return []
    name=plan.get('starting_svg') or plan.get('starting_deck')
    if not name:raise ValueError('Select the original for protected-object comparisons.')
    found=compare(inside(root,name),stage/product['editable'],rules)
    write(stage/'protected-objects.json',found)
    return [f'Protected object differs: {r["object"]}.' for r in found if not r['equal']]
