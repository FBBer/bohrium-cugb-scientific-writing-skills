"""Populate an editable drawing or slide plan from exact, uniquely keyed original records."""
from copy import deepcopy
import csv
from decimal import Decimal,InvalidOperation
from pathlib import Path
from casework import write
from evidence import digest,inside

def source_table(path,sheet=None):
    if path.suffix.lower() in {'.tsv','.csv'}:
        with path.open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.reader(f,delimiter='\t' if path.suffix.lower()=='.tsv' else ',',strict=True))
    elif path.suffix.lower()=='.xlsx':
        from openpyxl import load_workbook
        wb=load_workbook(path,read_only=True,data_only=True)
        try:
            if sheet is None and len(wb.sheetnames)!=1:raise ValueError('Select one original worksheet.')
            name=sheet or wb.sheetnames[0];rows=[list(r) for r in wb[name].values]
        finally:wb.close()
    else:raise ValueError('Binding supports original CSV, TSV and XLSX records.')
    if not rows:raise ValueError('The specified source table is empty.')
    header=[str(x).strip() if x is not None else '' for x in rows[0]]
    if not all(header) or len(set(header))!=len(header):raise ValueError('Choose a table with nonempty, unique headings.')
    found=[]
    for n,row in enumerate(rows[1:],2):
        if not any(x is not None and str(x).strip() for x in row):continue
        if len(row)!=len(header):raise ValueError(f'Source record {n} has a different width from its header.')
        found.append((n,dict(zip(header,row))))
    return header,found

def position(plan,pointer):
    if not isinstance(pointer,str) or not pointer.startswith('/') or pointer=='/':raise ValueError('Use a JSON pointer to an existing plan field.')
    route=[s.replace('~1','/').replace('~0','~') for s in pointer[1:].split('/')]
    owner=plan
    for step in route[:-1]:
        if isinstance(owner,list):
            if not step.isdigit():raise ValueError('Choose an existing list index.')
            step=int(step)
        owner=owner[step]
    key=route[-1]
    if isinstance(owner,list):
        if not key.isdigit():raise ValueError('Choose an existing list index.')
        key=int(key)
    if isinstance(owner,dict) and key not in owner:raise ValueError('Plan field does not exist: '+pointer)
    return owner,key

def convert(raw,cast):
    if raw is None or not str(raw).strip():raise ValueError('The selected original value is missing.')
    if cast=='text':return str(raw)
    if cast not in ('number','integer'):raise ValueError('Select text, number, or integer.')
    number=Decimal(str(raw).strip().replace('−','-'))
    if not number.is_finite() or cast=='integer' and number!=number.to_integral_value():raise ValueError('Invalid numeric source field.')
    if cast=='integer':return int(number)
    result=float(number)
    import math
    if not math.isfinite(result):raise ValueError('Number exceeds the rendering range.')
    return result

def materialize(root,work,original):
    plan=deepcopy(original);rules=plan.get('source_cards',[]);trace=[];tables={};written=set()
    for rule in rules:
        file=rule['file'];sheet=rule.get('sheet');path=inside(root,file);identity=(file,sheet)
        if identity not in tables:tables[identity]=(*source_table(path,sheet),digest(path))
        headers,rows,sha=tables[identity];criteria=rule.get('where',{})
        if any(k not in headers for k in criteria):raise ValueError('Selection field is absent from original table.')
        matches=[(n,r) for n,r in rows if all(str(r[k])==str(v) for k,v in criteria.items())]
        ptr=rule['to']
        if ptr in written:raise ValueError('Two bindings target the same plan field.')
        owner,key=position(plan,ptr);written.add(ptr)
        if 'expect' in rule and owner[key]!=rule['expect']:raise ValueError('The draft value changed before binding '+ptr)
        def location(n,field):
            col=headers.index(field)+1
            if path.suffix.lower()=='.xlsx':
                from openpyxl.utils import get_column_letter
                return (sheet+'!' if sheet else '')+get_column_letter(col)+str(n)
            return f'R{n}:C{col}'
        if 'columns' in rule:
            mapping=rule['columns']
            if not isinstance(owner[key],list) or not mapping or not matches:raise ValueError('Row expansion needs a destination list and matched records.')
            output=[]
            for n,row in matches:
                item=dict(rule.get('constants',{}))
                for dest,field in mapping.items():
                    item[dest]=convert(row[field],'text');trace.append({'field':ptr+'/'+str(len(output))+'/'+dest,'file':file,'loc':location(n,field),'raw':row[field],'sha256':sha})
                if rule.get('cite') and path.suffix.lower() in {'.csv','.tsv'}:
                    field=rule['cite'];item['sources']=[{'file':file,'loc':location(n,field),'quote':str(row[field])}]
                output.append(item)
            owner[key]=output
        else:
            if len(matches)!=1:raise ValueError(f'{file}: {len(matches)} rows match {criteria}; select one unambiguous record.')
            n,row=matches[0];field=rule['column'];owner[key]=convert(row[field],rule.get('cast','text'))
            trace.append({'field':ptr,'file':file,'loc':location(n,field),'raw':row[field],'value':owner[key],'sha256':sha})
    write(work/'bound-source-cells.json',trace)
    write(work/'resolved-plan.json',plan)
    return plan

def issue(work,stage,plan):
    if not plan.get('source_cards'):return
    from casework import read
    from html import escape
    records=read(work/'bound-source-cells.json');dest=stage if plan.get('deliver_cards') else work
    if dest!=work:write(dest/'bound-source-cells.json',records)
    title=str(plan.get('title') or '图稿与演示材料')
    body=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(title)+'</title><style>body{max-width:56rem;margin:2rem auto;padding:0 1.2rem;font:1.05rem/1.6 system-ui;color:#1b3439}h1{font-size:1.7rem}table{border-collapse:collapse;width:100%}th,td{padding:.65rem .8rem;border-bottom:1px solid #b7c9c7;text-align:left;vertical-align:top}th{background:#e4eeeb}code,small{display:block;font-size:.84em;color:#385754;overflow-wrap:anywhere}caption{text-align:left;margin:.6rem 0;font-weight:600}</style><h1>'+escape(title)+'</h1><table><caption>定稿值与来源</caption><thead><tr><th>成品字段</th><th>实际取用值</th><th>原始位置</th></tr></thead><tbody>']
    names={'title':'标题','label':'图元文字','ylabel':'纵轴及单位','text':'编辑单指定文字','layouts':'母版版式','seconds':'讲解秒数'}
    for rec in records:
        parts=rec['field'].strip('/').split('/');label=names.get(parts[-1],names.get(parts[0],parts[-1]))
        if parts[0]=='slides' and len(parts)>2:label='第 '+str(int(parts[1])+1)+' 页'+label
        body.append('<tr><td>'+escape(label)+'<code>'+escape(rec['field'])+'</code></td><td>'+escape(str(rec.get('value',rec['raw'])))+'</td><td>'+escape(rec['file']+' · '+rec['loc'])+'<small>SHA-256 '+escape(rec['sha256'][:12])+'…</small></td></tr>')
    (dest/'source-cards.html').write_text(''.join(body)+'</tbody></table></html>\n',encoding='utf-8')
