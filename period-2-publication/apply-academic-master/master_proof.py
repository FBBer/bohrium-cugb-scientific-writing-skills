"""Follow each final slide through its selected target layout, master and theme; verify original content independently."""
from hashlib import sha256
from pptx import Presentation
from casework import write
from evidence import inside
from deck_content import content
from slides import choose_layout

def fingerprint(layout):
    master=layout.slide_master.part
    theme=next((r.target_part for r in master.rels.values() if r.reltype.endswith('/theme')),None)
    h=lambda part:sha256(part.blob).hexdigest() if part is not None else None
    return {'layout':h(layout.part),'master':h(master),'theme':h(theme)}

def compare(original,template,edited,plan):
    model=Presentation(template);result=Presentation(edited)
    donor=content(original);found=content(edited)
    size=[model.slide_width,model.slide_height];issues=[];pages=[]
    if [result.slide_width,result.slide_height]!=size:issues.append('Canvas differs from the supplied template.')
    if len(donor)!=len(found):issues.append('Slide count changed during migration.')
    choices=plan.get('layouts',[None]*len(donor))
    preserve=not (plan.get('edits') or plan.get('chart_edits'))
    for a,b,slide,selector in zip(donor,found,result.slides,choices):
        n=a['number'];expected=choose_layout(model,selector);want=fingerprint(expected);actual=fingerprint(slide.slide_layout)
        mismatches=[k for k in want if want[k]!=actual[k] or want[k] is None]
        if mismatches:issues.append(f'Slide {n}: target '+', '.join(mismatches)+' differs.')
        checks=0
        if preserve:
            for sid,src in a['objects'].items():
                got=b['objects'].get(sid)
                if not got or got['fields']!=src['fields']:
                    issues.append(f'Slide {n}: original content changed in object {sid}.')
                checks+=len(src['fields'])
            if a['notes']!=b['notes']:issues.append(f'Slide {n}: original notes changed.')
        pages.append({'number':n,'layout':expected.name,'expected':want,'observed':actual,'check_failures':mismatches,'content_fields_checked':checks})
    return {'target_size_emu':size,'pages':pages,'issues':issues}

def apply(root,stage,product,plan):
    if not plan.get('starting_deck') or not plan.get('template'):return []
    report=compare(inside(root,plan['starting_deck']),inside(root,plan['template']),stage/product['editable'],plan)
    write(stage/'master-proof.json',report);return report['issues']
