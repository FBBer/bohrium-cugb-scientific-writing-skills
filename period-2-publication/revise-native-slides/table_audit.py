"""Audit delimited source tables by physical column; retain missing, qualified and malformed observations."""
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import unicodedata
from collections import Counter
from casework import write

MISSING={'','na','n/a','nan','null','—','–','..','缺测','未测'}
NUMBER=re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z')
GROUPED=re.compile(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?\Z')

def value(raw):
    text=unicodedata.normalize('NFKC',raw).strip().replace('−','-')
    if text.casefold() in MISSING:return 'missing',None
    if GROUPED.fullmatch(text):text=text.replace(',','')
    if not NUMBER.fullmatch(text):return 'other',None
    try: x=Decimal(text)
    except InvalidOperation:return 'other',None
    return ('numeric',x) if x.is_finite() else ('other',None)

def audit(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        rd=csv.reader(f,delimiter='\t' if path.suffix.lower()=='.tsv' else ',',strict=True)
        header=next(rd,[])
        repeated=[k for k,v in Counter(header).items() if v>1]
        s=[{'number':j,'label':h,'counts':{'numeric':0,'missing':0,'other':0},'total':Decimal(0),'min':None,'max':None,'examples':{}} for j,h in enumerate(header,1)]
        rows=0;irregular=[]
        for row_number,row in enumerate(rd,2):
            if not row:continue
            rows+=1
            if len(row)!=len(header):irregular.append(row_number)
            for j,col in enumerate(s):
                raw=row[j] if j<len(row) else ''
                kind,x=value(raw);col['counts'][kind]+=1
                if kind not in col['examples']:col['examples'][kind]={'loc':f'R{row_number}:C{j+1}','raw':raw}
                if x is not None:
                    col['total']+=x
                    for key,comparison in [('min',min),('max',max)]:
                        current=col[key];col[key]=x if current is None else comparison(current,x)
    for col in s:
        n=col['counts']['numeric'];total=col.pop('total')
        col['mean_of_numeric_cells']=str(total/n) if n else None
        for key in ('min','max'):
            if col[key] is not None:col[key]=str(col[key])
    return {'rows':rows,'columns':s,'repeated_headers':repeated,'irregular_row_numbers':irregular}

def audit_inputs(root,inventory,work):
    result={}
    for name in inventory:
        if Path(name).suffix.lower() in {'.csv','.tsv'}:
            try:result[name]=audit(root/name)
            except (UnicodeError,csv.Error,OSError,ValueError) as ex:result[name]={'read_error':str(ex)}
    write(work/'table-audit.json',result)
