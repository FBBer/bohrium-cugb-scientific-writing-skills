"""Build a compact case brief and resolve visible text, table cells and speaker notes in source slides."""
from pathlib import Path
import argparse
import json
import hashlib
import unicodedata
from casework import read, write

def note_text(slide):
    if not slide.has_notes_slide:
        return ''
    text = slide.notes_slide.notes_text_frame
    return text.text if text is not None else ''

def slide_detail(path):
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    d = Presentation(path)
    rows = []
    def inspect_shapes(shapes, prefix):
        found = []
        for sh in shapes:
            anchor = prefix + '/shape-' + str(sh.shape_id)
            item = {'anchor': anchor, 'name': sh.name, 'id': sh.shape_id}
            if sh.has_table:
                item['cells'] = [
                    {'anchor': f'{anchor}/R{i}C{j}', 'row': i, 'column': j, 'text': cell.text}
                    for i, row in enumerate(sh.table.rows, 1) for j, cell in enumerate(row.cells, 1)
                    if not cell.is_spanned]
            elif sh.has_chart:
                chart = sh.chart
                plots = []
                for plot in chart.plots:
                    try:
                        categories = [str(c.label) for c in plot.categories]
                    except (AttributeError,ValueError):
                        categories = []
                    series = []
                    for s in plot.series:
                        series.append({'name': s.name, 'values': list(s.values)})
                    plots.append({'categories': categories, 'series': series})
                item['chart_plots'] = plots
            elif sh.shape_type == MSO_SHAPE_TYPE.GROUP:
                item['children'] = inspect_shapes(sh.shapes, anchor)
            elif sh.has_text_frame:
                item['text'] = sh.text
            found.append(item)
        return found
    for i, sl in enumerate(d.slides, 1):
        prefix = f'slide-{i}'
        rows.append({'page': i, 'layout': sl.slide_layout.name, 'objects': inspect_shapes(sl.shapes, prefix),
                     'notes': {'anchor': prefix+'/notes','text': note_text(sl)}})
    return rows

def contract_keys(contract):
    if isinstance(contract, list):
        return [c if isinstance(c,str) else c.get('name') or c.get('field') for c in contract if isinstance(c,(dict,str))]
    if not isinstance(contract, dict):
        return []
    needed = contract.get('required')
    if isinstance(needed,list):
        return [k for k in needed if isinstance(k,str)]
    if isinstance(contract.get('fields'),list):
        return contract_keys(contract['fields'])
    if isinstance(contract.get('properties'),dict):
        return list(contract['properties'])
    return list(contract)

def build_brief(root,work):
    case=read(root/'case.json')
    inventory=read(work/'inventory.json')
    index=read(work/'sources.json')
    decks={};issues={};figures={}
    for file in inventory:
        if Path(file).suffix.casefold()=='.pptx':
            try: decks[file]=slide_detail(root/file)
            except (ImportError,ValueError,KeyError,TypeError,AttributeError,OSError) as err: issues[file]=str(err)
        if Path(file).suffix.casefold()=='.pdf':
            try:
                from paper_index import scan
                figures[file]=scan(root/file)
            except (ImportError,RuntimeError,ValueError,OSError) as err:issues[file]=str(err)
    write(work/'figure-candidates.json',figures)
    write(work/'slide-locations.json',{'decks':decks,'unreadable':issues})
    anchors={(s['source'],s['location']) for s in index['sources']}
    def add(file,loc,txt):
        if txt and (file,loc) not in anchors:
            key=hashlib.sha256((file+'\0'+loc+'\0'+txt).encode()).hexdigest()[:20]
            index['sources'].append({'source':file,'location':loc,'id':'ppt-'+key,'text':txt})
            anchors.add((file,loc))
    def enrich(file,objects):
        for obj in objects:
            add(file,obj['anchor'],obj.get('text',''))
            for cell in obj.get('cells',[]):add(file,cell['anchor'],cell['text'])
            enrich(file,obj.get('children',[]))
    for file,captions in figures.items():
        for rec in captions:
            add(file,'p'+str(rec['page'])+'/'+rec['label'],rec['caption'])
    for deck,slides in decks.items():
        for slide in slides:
            enrich(deck,slide['objects']);note=slide['notes'];add(deck,note['anchor'],note['text'])
    write(work/'sources.json',index)
    grouped={}
    for item in index.get('sources',[]):
        group=grouped.setdefault(item['source'],{'spans':0,'first':[]})
        group['spans']+=1
        if len(group['first'])<2: group['first'].append({'loc':item['location'],'quote':item['text'][:110]})
    task=root/'task.md'
    info={'case_id':case['case_id'],'task':task.read_text(encoding='utf-8') if task.is_file() else '',
          'original_output_contract':case.get('output_contract',{}),
          'required_fields':contract_keys(case.get('output_contract',{})),
          'source_files':grouped,'decks':{k:len(v) for k,v in decks.items()},'inspection_errors':issues}
    from table_audit import audit_inputs
    audit_inputs(root,inventory,work)
    from intake import production_brief
    write(work/'production-brief.json',production_brief(case,inventory,read(Path(__file__).with_name('topic.json'))))
    write(work/'case-brief.json',info)
    return {'case_id':info['case_id'],'required_fields':info['required_fields'],'source_files':list(grouped),
            'decks':info['decks'],'case_brief':str(work/'case-brief.json'),'slide_locations':str(work/'slide-locations.json')}

def normalize(value):
    return ' '.join(unicodedata.normalize('NFKC',str(value)).split()).casefold()

def lookup(work,terms,limit,file=None):
    entries=read(work/'sources.json')['sources']
    candidates=[(s['source'],s['location'],s['text']) for s in entries]
    terms=[normalize(t) for t in terms];matches=[]
    for source,loc,raw in candidates:
        if file and source!=file:continue
        if all(t in normalize(raw) for t in terms):matches.append({'file':source,'loc':loc,'text':raw[:420]})
    return {'matches':len(matches),'shown':matches[:limit]}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('terms',nargs='+');ap.add_argument('--work',type=Path,default=Path('/app/work'))
    ap.add_argument('--file');ap.add_argument('--limit',type=int,default=10)
    a=ap.parse_args()
    if a.limit<1:ap.error('--limit must be positive')
    print(json.dumps(lookup(a.work,a.terms,a.limit,a.file),ensure_ascii=False,indent=2))
