"""Resolve source locations against actual local materials, preserving physical row and page numbers."""
from pathlib import Path
from zipfile import ZipFile
import csv,hashlib,json,re
from lxml import etree as ET

def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def write(p,data):
    Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False,default=str)+'\n',encoding='utf8')

def filehash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def rooted(base,relative):
    base=Path(base).resolve();p=(base/relative).resolve()
    if not p.is_relative_to(base) or not p.is_file():raise ValueError(f'Cannot locate an original in the input directory: {relative}')
    return p

def ordered_table(path,sheet=None):
    if path.suffix.lower() in ('.xlsx','.xlsm'):
        import openpyxl
        b=openpyxl.load_workbook(path,data_only=True,read_only=True)
        try:
            if not sheet and len(b.sheetnames)!=1:raise ValueError('Choose a source sheet explicitly.')
            ws=b[sheet] if sheet else b.active
            return [list(r) for r in ws.values],ws.title
        finally:b.close()
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f,delimiter='\t' if path.suffix.lower()=='.tsv' else ',')),None

def read_table(root,spec,keys):
    p=rooted(root,spec['file']);rows,sheet=ordered_table(p,spec.get('sheet'))
    header=int(spec.get('header',1));head=[str(v) if v is not None else '' for v in rows[header-1]]
    if len(set(keys))!=len(keys) or any(head.count(k)!=1 for k in keys):raise ValueError('Source field absent or duplicated: '+str(keys))
    cols=[head.index(k) for k in keys]
    selected=spec.get('rows')
    if selected is not None and (len(set(selected))!=len(selected) or any(not header<r<=len(rows) for r in selected)):
        raise ValueError('Source row selection is duplicated or out of range.')
    for n in selected if selected is not None else range(header+1,len(rows)+1):
        r=rows[n-1];yield n,{k:(r[c] if c<len(r) else None) for k,c in zip(keys,cols)},sheet

def fold(s):return ' '.join(str(s).split())

def get_text(p,at):
    if at.startswith('L'):
        m=re.fullmatch(r'L(\d+)(?:-(\d+))?',at)
        if not m:raise ValueError('Use L2 or L2-4 for text.')
        a=int(m[1]);b=int(m[2] or a);arr=p.read_text(encoding='utf-8-sig').splitlines()
        if not 1<=a<=b<=len(arr):raise ValueError('Line outside original.')
        return '\n'.join(arr[a-1:b])
    if at.startswith('PDF:'):
        import fitz
        loc=at.split(':');n=int(loc[1])
        with fitz.open(p) as doc:
            if not 1<=n<=len(doc):raise ValueError('Physical PDF page outside original.')
            pg=doc[n-1]
            if len(loc)==2:return pg.get_text()
            if len(loc)!=3:raise ValueError('Use PDF:page[:block].')
            blocks=pg.get_text('blocks');idx=int(loc[2])
            if not 1<=idx<=len(blocks):raise ValueError('PDF block outside original.')
            return str(blocks[idx-1][4])
    if at.startswith('SVG:'):
        tree=ET.parse(str(p),ET.XMLParser(resolve_entities=False,no_network=True));matches=tree.xpath('//*[@id=$i]',i=at[4:])
        if len(matches)!=1:raise ValueError('SVG object ID missing or ambiguous.')
        el=matches[0];return ET.tostring(el,encoding='unicode',with_tail=False)
    if at.startswith('JSON:'):
        val=load(p)
        for s in at[5:].strip('/').split('/') if at[5:] else []:
            key=s.replace('~1','/').replace('~0','~');val=val[int(key)] if isinstance(val,list) else val[key]
        return val if isinstance(val,str) else json.dumps(val,ensure_ascii=False)
    if at.startswith('ROW|'):
        _,number,sheet,*keys=at.split('|');rows,_=ordered_table(p,sheet or None);n=int(number)
        if not 1<=n<=len(rows):raise ValueError('Row outside original.')
        values=rows[n-1]
        if keys:
            head=next((row for row in rows[:n-1] if all(row.count(k)==1 for k in keys)),None)
            if head is None:raise ValueError('The cited field header is absent from the named sheet.')
            values=[values[head.index(k)] if head.index(k)<len(values) else None for k in keys]
        return ' | '.join(str(v) if v is not None else '' for v in values)
    if at.startswith('DOCX:'):
        from docx import Document
        paras=Document(p).paragraphs;n=int(at.partition(':')[2])
        if not 1<=n<=len(paras):raise ValueError('DOCX paragraph outside original.')
        return paras[n-1].text
    if at.startswith('PPTX:'):
        from pptx import Presentation
        bits=at.split(':');slides=Presentation(p).slides;n=int(bits[1])
        if not 1<=n<=len(slides):raise ValueError('PPTX slide outside original.')
        slide=slides[n-1]
        return '\n'.join(s.text for s in slide.shapes if s.has_text_frame and (len(bits)==2 or s.name==':'.join(bits[2:])))
    raise ValueError('Unknown original locator '+at)

class Sources:
    def __init__(self,root):
        self.root=Path(root);self.items=[];self.files={}
    def source_file(self,name):
        p=rooted(self.root,name)
        if name not in self.files:self.files[name]=filehash(p)
        return p
    def cite(self,ref,owner):
        p=self.source_file(ref['file']);at=ref['at'];original=get_text(p,at);quote=ref.get('quote')
        if not fold(original) or (quote is not None and fold(quote) not in fold(original)):raise ValueError(f'Unsupported source passage for {owner} at {at}.')
        item={'target':owner,'file':ref['file'],'at':at}
        if quote:item['quote']=quote
        self.items.append(item);return item
    def row(self,file,sheet,n,fields,owner):
        self.source_file(file);item={'target':owner,'file':file,'row':n,'fields':fields}
        if sheet:item['sheet']=sheet
        self.items.append(item);return item

def inspect(root):
    root=Path(root);files=[]
    for p in sorted(root.rglob('*')):
        if not p.is_file() or p.is_symlink():continue
        d={'file':str(p.relative_to(root)),'bytes':p.stat().st_size,'sha256':filehash(p)}
        if p.suffix.lower() in ('.csv','.tsv'):
            rows,_=ordered_table(p);d['header']=rows[:1];d['records_after_header']=max(0,len(rows)-1)
        elif p.suffix.lower()=='.pdf':
            import fitz
            with fitz.open(p) as doc:d['pages']=len(doc);d['first_page_text']=fold(doc[0].get_text())[:250] if len(doc) else ''
        elif p.suffix.lower()=='.pptx':
            from pptx import Presentation
            pr=Presentation(p);d['slides']=len(pr.slides);d['layouts']=[[l.name for l in m.slide_layouts] for m in pr.slide_masters]
        elif p.suffix.lower() in ('.xlsx','.xlsm'):
            import openpyxl
            b=openpyxl.load_workbook(p,read_only=True)
            try:d['sheets']=b.sheetnames
            finally:b.close()
        files.append(d)
    return {'files':files,'contract':load(root/'case.json') if (root/'case.json').is_file() else None}
