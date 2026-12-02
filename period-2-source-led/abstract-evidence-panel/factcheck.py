"""Check source-based facts against real editable objects and recompute declared comparisons from original cells."""
import csv
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree as ET
from casework import read,write
from evidence import inside
from brief import slide_detail,normalize

def original_cell(root,cell):
    file=inside(root,cell['file'])
    row=cell['row']; column=cell['column']
    if type(row) is not int or row<2 or not isinstance(column,str):
        raise ValueError('Numeric source needs a header name and a physical record number (header = 1).')
    if file.suffix.lower() in ('.csv','.tsv'):
        with file.open(encoding='utf-8-sig',newline='') as f:
            rows=csv.reader(f,delimiter='\t' if file.suffix.lower()=='.tsv' else ',')
            headers=next(rows,[]);values=next((r for n,r in enumerate(rows,2) if n==row),None)
    elif file.suffix.lower()=='.xlsx':
        from openpyxl import load_workbook
        book=load_workbook(file,read_only=True,data_only=True)
        try:
            sheet=book[cell['sheet']]
            headers=next(sheet.iter_rows(min_row=1,max_row=1,values_only=True),[])
            values=next(sheet.iter_rows(min_row=row,max_row=row,values_only=True),None)
        finally:book.close()
    else:raise ValueError('Numeric check supports CSV, TSV or XLSX; use a located quote for other evidence.')
    if list(headers).count(column)!=1 or values is None:raise ValueError('Column or row missing/ambiguous.')
    column_no=list(headers).index(column)
    if column_no>=len(values):raise ValueError('The requested source cell is absent.')
    raw=values[column_no];value=Decimal(str(raw).strip().replace('−','-'))
    if not value.is_finite():raise ValueError('Source cell has no finite observation.')
    return value,{**cell,'raw':str(raw),'column_index':column_no+1}

def calculate(root,measure):
    cells=[original_cell(root,c) for c in measure['cells']]
    vals=[r[0] for r in cells]; op=measure['operation']
    if not vals:raise ValueError('No operands.')
    if op=='value' and len(vals)==1:value=vals[0]
    elif op=='difference' and len(vals)==2:value=vals[0]-vals[1]
    elif op=='ratio' and len(vals)==2 and vals[1]!=0:value=vals[0]/vals[1]
    elif op=='percent_change' and len(vals)==2 and vals[1]!=0:value=(vals[0]-vals[1])/abs(vals[1])*100
    elif op=='mean':value=sum(vals)/len(vals)
    elif op=='mean_paired_difference' and len(vals)%2==0:
        value=sum(a-b for a,b in zip(vals[::2],vals[1::2]))/(len(vals)//2)
    else:raise ValueError('Check operation, operand order/count, or zero denominator.')
    claimed=Decimal(str(measure['expected']));places=measure.get('decimals')
    if places is not None:
        if type(places) is not int or not 0<=places<=12:raise ValueError('Invalid declared decimal places.')
        compared=value.quantize(Decimal(1).scaleb(-places))
    else:compared=value
    return {'operation':op,'cells':[r[1] for r in cells],'exact_value':str(value),'display_value':str(compared),
            'unit':measure.get('unit'),'expected':str(claimed),'matches':compared==claimed}

def svg_objects(file):
    root=ET.parse(file).getroot()
    ids={};symbols={}
    for node in root.iter():
        key=node.get('id')
        if not key:continue
        text=' '.join(''.join(t.itertext()) for t in node.iter() if t.tag.rsplit('}',1)[-1]=='text')
        ids['id:'+key]=text
        if node.get('data-from'):
            symbols[key]={k:node.get(k) for k in ('data-from','data-to','data-relation','marker-end','stroke-dasharray')}
    ids['figure']=' '.join(''.join(t.itertext()) for t in root.iter() if t.tag.rsplit('}',1)[-1]=='text')
    return ids,symbols

def deck_objects(file):
    pages=slide_detail(file);objects={}
    def contents(objs):
        for ob in objs:
            if ob.get('text'):yield ob['text']
            for c in ob.get('cells',[]):yield c['text']
            for pl in ob.get('chart_plots',[]):
                yield from pl['categories']
                for s in pl['series']:yield str(s['name']);yield from [str(v) for v in s['values']]
            yield from contents(ob.get('children',[]))
    def register(objs):
        for ob in objs:
            objects[ob['anchor']]=' '.join(contents([ob]))
            for c in ob.get('cells',[]):objects[c['anchor']]=c['text']
            register(ob.get('children',[]))
    for p in pages:
        key='slide:'+str(p['page']);objects[key]=' '.join(contents(p['objects']))
        objects[key+'/notes']=p['notes']['text']
        objects['slide-'+str(p['page'])]=objects[key]
        objects[p['notes']['anchor']]=p['notes']['text']
        register(p['objects'])
    return objects,{str(p['page']):{'layout':p['layout'],'has_notes':bool(p['notes']['text'].strip())} for p in pages}

def review(plan,root,work,stage,product):
    file=stage/product['editable']
    objects,structure=svg_objects(file) if file.suffix.lower()=='.svg' else deck_objects(file)
    index={(s['source'],s['location']):s['text'] for s in read(work/'sources.json')['sources']}
    checks=[];issues=[]
    for i,claim in enumerate(plan.get('facts',[]),1):
        cid=claim.get('id',str(i));key=claim.get('object','');text=claim.get('text','')
        problems=[];observed=objects.get(key)
        if observed is None:problems.append('Rendered source has no such object.')
        elif not text or normalize(text) not in normalize(observed):problems.append('Declared text is absent from this editable object.')
        refs=[]
        for ref in claim.get('sources',[]):
            quote=ref.get('quote','')
            raw=index.get((ref.get('file'),ref.get('loc')))
            found=bool(raw and quote and normalize(quote) in normalize(raw))
            refs.append({**ref,'found':found})
            if not found:problems.append('Source passage or cited excerpt not found.')
        measurement=None
        if 'measurement' in claim:
            try:
                measurement=calculate(root,claim['measurement'])
                if not measurement['matches']:problems.append('Calculated value differs from the declared comparison.')
                span=claim['measurement'].get('visible_span',text)
                if not isinstance(span,str) or not span or normalize(span) not in normalize(text):
                    problems.append('The numeric span must occur in the visible claim.')
                else:
                    standardized=normalize(span).replace('−','-')
                    nums=re.findall(r'(?<![\d.])[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?(?![\d.])',standardized)
                    if len(nums)!=1:
                        problems.append('Select one visible number with visible_span when the claim contains multiple numbers.')
                    elif Decimal(nums[0])!=Decimal(measurement['display_value']):
                        problems.append('Visible number differs from the value calculated from the original cells.')
            except (KeyError,ValueError,IndexError,InvalidOperation,ArithmeticError) as exc:
                problems.append('Numeric check: '+str(exc))
        if not refs and measurement is None:problems.append('A source passage or measured value is needed for this claim.')
        checks.append({'id':cid,'kind':claim.get('kind'),'object':key,'visible_text':text,'sources':refs,
                       'measurement':measurement,'issues':problems})
        issues.extend(str(cid)+': '+msg for msg in problems)
    write(stage/'object-verification.json',{'editable':product['editable'],'structure':structure,'facts':checks,
          'source_check':'Located excerpts and arithmetic. Interpret evidence strength in its experimental or observational context.'})
    answer=plan.get('answer') or {}
    if answer:
        conclusion=answer.get('conclusion','').strip();scope=answer.get('scope','').strip()
        ids=answer.get('evidence',[]);known={c['id']:c for c in checks}
        if not conclusion or not ids or any(k not in known for k in ids):
            issues.append('Link the conclusion to an existing fact and its source.')
        elif any(known[k]['issues'] for k in ids):
            issues.append('A fact supporting the conclusion still needs correction.')
        else:
            product['answer']={'conclusion':conclusion,'evidence':ids,'scope':scope}
            lines=['# '+conclusion,'']
            for k in ids:
                claim=known[k];lines.append('- '+claim['visible_text']+'  ['+claim['object']+']')
                for ref in claim['sources']:lines.append('  '+ref['file']+' '+ref['loc']+' — '+ref['quote'])
                if claim['measurement']:
                    m=claim['measurement'];lines.append('  '+m['operation']+' = '+m['display_value']+' '+str(m['unit'] or ''))
            if scope:lines.extend(['',scope])
            (stage/'findings.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return issues
