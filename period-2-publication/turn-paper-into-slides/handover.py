"""Open the renamed outputs, enumerate editable content and link the reader's answer to actual evidence."""
from collections import Counter
from pathlib import Path
from lxml import etree
from PIL import Image
import fitz
from casework import read,write
from evidence import digest

def inspect_native(path):
    if path.suffix.lower()=='.svg':
        tree=etree.parse(str(path),etree.XMLParser(resolve_entities=False,no_network=True));r=tree.getroot()
        if etree.QName(r).localname!='svg':raise ValueError('Expected SVG root.')
        tags=Counter(etree.QName(x).localname for x in r.iter() if isinstance(x.tag,str))
        return {'format':'SVG','viewBox':r.get('viewBox'),'text_elements':tags['text'],'vector_elements':sum(tags[t] for t in ('path','line','polygon','polyline','circle','ellipse','rect')),
                'named_objects':len(r.xpath('//*[@id]'))}
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    if path.suffix.lower()!='.pptx':raise ValueError('Use the requested SVG or PPTX extension for the editable product.')
    deck=Presentation(path)
    return {'format':'PowerPoint','pages':[{'number':n,'layout':slide.slide_layout.name,'shapes':len(slide.shapes),
            'editable_texts':sum(s.has_text_frame and bool(s.text.strip()) for s in slide.shapes),
            'native_charts':sum(s.has_chart for s in slide.shapes),'native_tables':sum(s.has_table for s in slide.shapes),
            'pictures':sum(s.shape_type==MSO_SHAPE_TYPE.PICTURE for s in slide.shapes),
            'speaker_notes':bool(slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None and slide.notes_slide.notes_text_frame.text.strip())} for n,slide in enumerate(deck.slides,1)]}

def remap_reports(stage,names):
    for filename,fields in [('print-files.json',('file',)),('proof-details.json',('file',)),('visual-check.json',('comparison',)),('object-verification.json',('editable',))]:
        p=stage/names.get(filename,filename)
        if not p.is_file():continue
        data=read(p)
        rows=data if isinstance(data,list) else (data.get('comparisons',[]) if filename=='visual-check.json' else [data])
        for row in rows:
            for field in fields:
                if field in row:row[field]=names.get(row[field],row[field])
        write(p,data)

def inventory(stage,topic,plan,product,rendered,issues):
    names=plan.get('filenames',{})
    dest=names.get('delivery-index.json','delivery-index.json')
    if dest!='delivery-index.json':raise ValueError('delivery-index.json is the final integrity index.')
    remap_reports(stage,names)
    native=inspect_native(stage/product['editable'])
    role_by_name={product['editable']:'editable'}
    if rendered:
        role_by_name[rendered['pdf']]='PDF'
        with fitz.open(stage/rendered['pdf']) as pdf:
            if len(pdf)!=len(rendered['pages']):raise ValueError('Reopened PDF page count differs.')
        for pg in rendered['pages']:
            with Image.open(stage/pg['preview']) as image:image.verify()
            role_by_name[pg['preview']]='page preview'
    assets=[]
    for p in sorted(stage.rglob('*')):
        if p.is_file() and p!=stage/dest:
            rel=p.relative_to(stage).as_posix()
            assets.append({'file':rel,'role':role_by_name.get(rel,'supporting artifact'),'bytes':p.stat().st_size,'sha256':digest(p)})
    answer=plan.get('answer',{})
    report={'topic':topic['title'],'editable':product['editable'],'rendered_pdf':rendered.get('pdf'),'native':native,'artifacts':assets,
            'answer':{k:answer[k] for k in ('conclusion','evidence','scope') if k in answer},'open_questions':list(issues)}
    if plan.get('edges'):
        report['relation_legend']=[{'kind':k,'label':plan.get('legend',{}).get(k,k),'count':v} for k,v in sorted(Counter(e.get('type','unspecified') for e in plan['edges']).items())]
    if 'pairs_complete' in product:report['data_coverage']={k:product[k] for k in ('pairs_total','pairs_complete','mean_difference') if k in product}
    if plan.get('slides'):report['speaking_seconds']=[s.get('seconds') for s in plan['slides']]
    write(stage/dest,report);return report
