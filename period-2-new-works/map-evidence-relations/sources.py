"""Load only given materials and verify original locations before writing an artifact."""
from csv import reader
import hashlib,json,os,tempfile
from pathlib import Path
from functools import lru_cache

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,encoding='utf8',delete=False) as output:
        temp=Path(output.name)
        try:
            json.dump(value,output,ensure_ascii=False,indent=2,default=str)
            output.write('\n')
            output.close()
            os.replace(temp,path)
        finally:
            temp.unlink(missing_ok=True)

def resolve(root,name):
    path=(root/name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f'Give an original file inside the case directory: {name}')
    return path

def hash_of(path):
    with path.open('rb') as resource:return hashlib.file_digest(resource,'sha256').hexdigest()

def normalized(value):
    return ' '.join(str(value).split())

def table(path,sheet=None,header=1):
    """Return original physical row indices, headers, and values. XLSX metadata never becomes data."""
    if header<1:raise ValueError('Header row starts at 1.')
    suffix=path.suffix.lower()
    if suffix=='.xlsx':
        from openpyxl import load_workbook
        wb=load_workbook(path,read_only=True,data_only=True)
        try:
            if sheet is None and len(wb.sheetnames)!=1:raise ValueError('Name the original worksheet.')
            ws=wb[sheet] if sheet else wb.active
            rows=list(enumerate(ws.values,1))
        finally:wb.close()
    elif suffix in ('.csv','.tsv'):
        with path.open(encoding='utf-8-sig',newline='') as f:
            for _ in range(header-1):next(f,None)
            csv_reader=reader(f,delimiter='\t' if suffix=='.tsv' else ',',strict=True)
            rows=[(r+header-1,values) for r,values in _numbered(csv_reader)]
        header=rows[0][0] if rows else header
    else:raise ValueError('Use original CSV, TSV or XLSX data.')
    try:columns=[normalized(x) if x is not None else '' for i,items in rows if i==header for x in items]
    except TypeError as e:raise ValueError('Invalid table header.') from e
    while columns and not columns[-1]:columns.pop()
    if not columns or not all(columns) or len(set(columns))!=len(columns):raise ValueError('Table header has missing or repeated names.')
    values=[]
    for i,r in rows:
        if i<=header or all(x is None or not str(x).strip() for x in r):continue
        if len(r)<len(columns) or any(x is not None and str(x).strip() for x in r[len(columns):]):
            raise ValueError(f'Unexpected field count on original row {i}.')
        values.append((i,dict(zip(columns,r))))
    return columns,values

def _numbered(csv_reader):
    start=1
    for row in csv_reader:
        yield start,row
        start=csv_reader.line_num+1

@lru_cache(maxsize=10)
def pdf_blocks(path):
    import fitz
    result={}
    with fitz.open(path) as pages:
        for i,p in enumerate(pages,1):
            result[i]=[{'block':int(b[5])+1,'box':list(b[:4]),'text':normalized(b[4])} for b in p.get_text('blocks') if int(b[6])==0]
    return result

class Ledger:
    def __init__(self,root):
        self.root=root
        self.records=[]
        self._tables={}
        self._hash={}
    def path(self,name):
        file=resolve(self.root,name)
        if name not in self._hash:self._hash[name]=hash_of(file)
        return file
    def rows(self,file,sheet=None,header=1):
        key=(file,sheet,header)
        if key not in self._tables:self._tables[key]=table(self.path(file),sheet,header)
        return self._tables[key]
    def add(self,ref,target):
        file=ref['file'];path=self.path(file);kind=path.suffix.lower()
        if kind in ('.csv','.tsv','.xlsx'):
            column=ref['column'];rows=dict(self.rows(file,ref.get('sheet'),ref.get('header',1))[1])
            value=rows[ref['row']][column]
            anchor={'row':ref['row'],'column':column,**({'sheet':ref['sheet']} if ref.get('sheet') else {})}
        elif kind=='.pdf':
            page=int(ref['page']);matches=[b for b in pdf_blocks(str(path))[page] if ref.get('block') in (None,b['block']) and normalized(ref.get('quote','')) in b['text']]
            if len(matches)!=1 or not ref.get('quote'):raise ValueError(f'Source excerpt must occur exactly once on {file} page {page}.')
            value=matches[0]['text'];anchor={'page':page,'block':matches[0]['block']}
        elif kind in ('.txt','.md'):
            l=int(ref['line']);end=int(ref.get('end',l));lines=path.read_text(encoding='utf-8-sig').splitlines()
            if not 1<=l<=end<=len(lines):raise ValueError('Original line range is outside the file.')
            value=' '.join(lines[l-1:end]);anchor={'line':l,'end':end}
        else:raise ValueError(f'Use an excerpt from a readable original, not from {file}.')
        if ref.get('quote') is not None and normalized(ref['quote']) not in normalized(value):
            raise ValueError(f'Original excerpt changed in {file}: {anchor}')
        text=normalized(ref.get('quote',value))
        entry={'target':target,'file':file,'position':anchor,'excerpt':text,'sha256':self._hash[file]}
        self.records.append(entry)
        return entry
    def cell(self,file,row,column,target,value=None,sheet=None,header=1):
        r={'file':file,'row':row,'column':column,'header':header}
        if sheet:r['sheet']=sheet
        if value is not None:r['quote']=str(value)
        return self.add(r,target)
    def archive_item(self,file,position,value,target):
        self.path(file)
        entry=dict(target=target,file=file,position=position,excerpt=normalized(value),sha256=self._hash[file])
        self.records.append(entry)
        return entry
    def unchanged(self):
        for name,before in self._hash.items():
            if hash_of(resolve(self.root,name))!=before:
                raise ValueError(f'The original file changed during this build: {name}')

def master_name(master):
    return master._element.cSld.get('name') or master._element.get('name') or ''

def box_mm(shape):
    return [round(n/36000,3) if n is not None else None for n in (shape.left,shape.top,shape.width,shape.height)]

def slide_material(deck):
    masters=[]
    for j,m in enumerate(deck.slide_masters):
        layouts=[]
        for i,l in enumerate(m.slide_layouts):
            slots=[{'id':p.placeholder_format.idx,'type':str(p.placeholder_format.type),'box_mm':box_mm(p)} for p in l.placeholders]
            layouts.append({'index':i,'name':l.name,'placeholders':slots})
        masters.append({'index':j,'name':master_name(m),'layouts':layouts})
    slides=[]
    for i,page in enumerate(deck.slides,1):
        shapes=[]
        for s in page.shapes:
            data={'id':s.shape_id,'name':s.name,'box_mm':box_mm(s)}
            if s.is_placeholder:data['placeholder']=str(s.placeholder_format.type)
            if s.has_text_frame:data['paragraphs']=[p.text for p in s.text_frame.paragraphs]
            if s.has_table:
                data['table']=[[s.table.cell(r,c).text for c in range(len(s.table.columns))] for r in range(len(s.table.rows))]
            if s.has_chart:
                chart=s.chart
                plot=chart.plots[0] if len(chart.plots) else None
                data['chart']={'type':str(chart.chart_type),'series':[{'name':ser.name,'values':list(ser.values)} for ser in chart.series]}
                if plot is not None and hasattr(plot,'categories'):
                    data['chart']['categories']=[category.label for category in plot.categories]
            shapes.append(data)
        notes=page.notes_slide.notes_text_frame if page.has_notes_slide else None
        slides.append({'page':i,'layout':page.slide_layout.name,'master':master_name(page.slide_layout.slide_master),
                       'shapes':shapes,'notes':notes.text if notes is not None else ''})
    return masters,slides

def locate_source_request(root):
    case=read(root/'case.json')
    report={'case_id':case['case_id'],'contract':case.get('output_contract',{}),'materials':[]}
    for src in sorted(root.rglob('*')):
        if not src.is_file() or src.is_symlink() or src.name=='case.json':continue
        file=src.relative_to(root).as_posix();entry={'file':file,'bytes':src.stat().st_size}
        suffix=src.suffix.lower()
        try:
            if suffix in ('.txt','.md'):
                entry['lines']=[{'line':i,'text':x} for i,x in enumerate(src.read_text(encoding='utf-8-sig').splitlines()[:100],1)]
            elif suffix in ('.csv','.tsv'):
                entry['physical_lines']=[{'line':i,'text':x} for i,x in enumerate(src.read_text(encoding='utf-8-sig').splitlines()[:52],1)]
            elif suffix=='.xlsx':
                from openpyxl import load_workbook
                wb=load_workbook(src,read_only=True,data_only=True)
                try:entry['sheets']={ws.title:list(ws.iter_rows(max_row=10,max_col=min(16,ws.max_column),values_only=True)) for ws in wb}
                finally:wb.close()
            elif suffix=='.pdf':
                entry['pdf_pages']={i:[{**x,'text':x['text'][:560]} for x in blocks[:35]] for i,blocks in pdf_blocks(str(src)).items()}
            elif suffix=='.pptx':
                from pptx import Presentation
                deck=Presentation(src)
                entry['dimensions_mm']=[round(x/36000,3) for x in (deck.slide_width,deck.slide_height)]
                entry['masters'],entry['slides']=slide_material(deck)
            elif suffix=='.svg':
                from lxml import etree
                tree=etree.parse(str(src),etree.XMLParser(resolve_entities=False,no_network=True))
                entry['editable_ids']=[{'id':x.get('id'),'type':etree.QName(x).localname,'text':normalized(''.join(x.itertext()))[:140]} for x in tree.xpath('//*[@id]')]
        except (ValueError,OSError,IndexError,TypeError) as e:entry['issue']=str(e)
        report['materials'].append(entry)
    return report
