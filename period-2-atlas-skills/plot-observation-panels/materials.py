"""Read original material without translating physical rows or printed page indices."""
import csv
import hashlib
import json
import os
import tempfile
from functools import lru_cache
from pathlib import Path


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, encoding='utf-8', delete=False) as handle:
        tmp = Path(handle.name)
        try:
            json.dump(data, handle, ensure_ascii=False, indent=2, default=str, allow_nan=False)
            handle.write('\n')
            handle.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def inside(root, name):
    candidate = (root / name).resolve()
    if not candidate.is_relative_to(root.resolve()) or not candidate.is_file():
        raise ValueError(f'Original file is unavailable in the specified case: {name}')
    return candidate


def digest(path):
    checksum = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(262144), b''):
            checksum.update(block)
    return checksum.hexdigest()


def spacing(value):
    return ' '.join(str(value).split())


@lru_cache(maxsize=32)
def read_table(path, sheet=None, header=1):
    if header < 1:
        raise ValueError('The physical header row must be positive.')
    if path.suffix.lower() == '.xlsx':
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            if sheet is None and len(book.sheetnames) > 1:
                raise ValueError(f'Choose one sheet in {path.name}.')
            source = book[sheet] if sheet else book.active
            numbered = list(enumerate(source.values, start=1))
        finally:
            book.close()
    else:
        delim = '\t' if path.suffix.lower() == '.tsv' else ','
        with path.open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.reader(handle, delimiter=delim)
            numbered = []
            position = 1
            for values in reader:
                numbered.append((position, values))
                position = reader.line_num + 1
    keys = next((list(row) for n, row in numbered if n == header), [])
    while keys and (keys[-1] is None or not str(keys[-1]).strip()):
        keys.pop()
    keys = [str(key).strip() if key is not None else '' for key in keys]
    if not keys or '' in keys or len(set(keys)) != len(keys):
        raise ValueError(f'Choose the row with distinct, nonempty column names in {path.name}.')
    mapped = {}
    for n, row in numbered:
        if n <= header or not any(v is not None and str(v).strip() for v in row):
            continue
        if any(v is not None and str(v).strip() for v in row[len(keys):]):
            raise ValueError(f'Unlabelled original value on row {n}.')
        values = list(row) + [None] * (len(keys) - len(row))
        mapped[n] = dict(zip(keys, values))
    return keys, mapped


@lru_cache(maxsize=10)
def pdf_pages(path):
    import fitz
    with fitz.open(path) as doc:
        return [[{'block': int(b[5])+1, 'bbox': list(b[:4]), 'text': spacing(b[4])}
                 for b in pg.get_text('blocks') if b[6] == 0] for pg in doc]


def at_pointer(obj, pointer):
    if not pointer:
        return obj
    if not pointer.startswith('/'):
        raise ValueError('JSON pointers start with /.')
    for token in pointer[1:].split('/'):
        name = token.replace('~1','/').replace('~0','~')
        obj = obj[int(name)] if isinstance(obj, list) else obj[name]
    return obj


class Originals:
    def __init__(self, root):
        self.root = root
        self.used = {}
        self.ledger = []
        self.locations = {}

    def file(self, name):
        resource = inside(self.root, name)
        if name not in self.used:
            self.used[name] = digest(resource)
        return resource

    def remember(self, target, name, position, value):
        self.file(name)
        token = json.dumps([name,position], sort_keys=True, ensure_ascii=False)
        if token not in self.locations:
            self.locations[token] = len(self.ledger)
            self.ledger.append({'path':name, 'location':position, 'value':value, 'sha256':self.used[name], 'targets':[]})
        ix = self.locations[token]
        entry = self.ledger[ix]
        if target not in entry['targets']:
            entry['targets'].append(target)
        return {'source_index':ix+1, 'path':name, 'location':position}

    def evidence(self, ref, target):
        name = ref['path']
        resource = self.file(name)
        ext = resource.suffix.lower()
        if ext in ('.md','.txt'):
            lines = resource.read_text(encoding='utf-8-sig').splitlines()
            first, last = ref['line'], ref.get('through',ref['line'])
            if not 1 <= first <= last <= len(lines):
                raise ValueError(f'Physical line reference outside {name}.')
            position, value = {'line':first,'through':last}, ' '.join(lines[first-1:last])
        elif ext in ('.xlsx','.csv','.tsv'):
            cols, rows = read_table(resource, ref.get('sheet'), ref.get('header',1))
            column, row = ref['column'], int(ref['row'])
            if row not in rows or column not in cols:
                raise ValueError(f'Unknown physical data cell {name} row {row} {column}.')
            position = {k:ref[k] for k in ('sheet','header','row','column') if k in ref}
            value = rows[row][column]
        elif ext == '.pdf':
            page, quote = ref['page'], spacing(ref['quote'])
            pages = pdf_pages(resource)
            if not 1 <= page <= len(pages) or not quote:
                raise ValueError('A PDF reference needs its original physical page and a short quotation.')
            matches = [b for b in pages[page-1] if quote in b['text'] and ref.get('block',b['block']) == b['block']]
            if len(matches)!=1:
                raise ValueError(f'Anchor must match one original block on {name}, physical page {page}.')
            position = {'page':page,'block':matches[0]['block']}
            value = matches[0]['text']
        elif ext == '.json':
            position={'pointer':ref['pointer']}
            value=at_pointer(load_json(resource),ref['pointer'])
        else:
            raise ValueError('Use a line, PDF block, JSON pointer, table cell, or the native-office workflow.')
        if 'quote' in ref and spacing(ref['quote']) not in spacing(value):
            raise ValueError(f'The original excerpt disagrees with {name} {position}.')
        return self.remember(target,name,position,value)

    def observations(self, spec, fields, target):
        name=spec['path']
        columns,rows=read_table(self.file(name),spec.get('sheet'),spec.get('header',1))
        chosen=spec.get('rows')
        if chosen is None:chosen=list(rows)
        if set(fields)-set(columns) or any(n not in rows for n in chosen) or len(set(chosen))!=len(chosen):
            raise ValueError('Read the named columns and unique physical rows from the original table.')
        records=[]
        for n in chosen:
            row=rows[n]
            for col in dict.fromkeys(fields):
                position={k:spec[k] for k in ('sheet','header') if k in spec}
                self.remember(target+f'/r{n}',name,{**position,'row':n,'column':col},row[col])
            records.append((n,{k:row[k] for k in fields}))
        return records

    def recheck(self):
        for name,old in self.used.items():
            if digest(inside(self.root,name))!=old:
                raise ValueError(f'Original file changed during this run: {name}')


def inventory(root):
    case=load_json(root/'case.json')
    result={'case_id':case.get('case_id'),'contract':case.get('output_contract'),'input_files':[]}
    for f in sorted(root.rglob('*')):
        if not f.is_file() or f.is_symlink() or f.name=='case.json':
            continue
        kind=f.suffix.lower()
        item={'path':f.relative_to(root).as_posix(),'bytes':f.stat().st_size}
        try:
            if kind=='.pdf':
                item['pages']=[[{**b,'text':b['text'][:240]} for b in page[:30]] for page in pdf_pages(f)]
            elif kind in ('.txt','.md','.csv','.tsv'):
                item['lines']=[{'line':i,'value':s} for i,s in enumerate(f.read_text(encoding='utf-8-sig').splitlines()[:60],1)]
            elif kind=='.json':
                data=load_json(f)
                item['root']=list(data)[:80] if isinstance(data,dict) else type(data).__name__
            elif kind=='.xlsx':
                from openpyxl import load_workbook
                book=load_workbook(f,read_only=True,data_only=True)
                try:item['sheets']={s.title:list(s.iter_rows(max_row=8,max_col=min(20,s.max_column),values_only=True)) for s in book}
                finally:book.close()
            elif kind=='.svg':
                from lxml import etree
                tree=etree.parse(str(f),etree.XMLParser(resolve_entities=False,no_network=True))
                item['objects']=[{'id':e.get('id'),'type':etree.QName(e).localname} for e in tree.xpath('//*[@id]')]
            elif kind=='.pptx':
                from pptx import Presentation
                ppt=Presentation(f)
                item['size_mm']=[ppt.slide_width/36000,ppt.slide_height/36000]
                item['masters']=[{'name':m._element.cSld.get('name',''),'layouts':[l.name for l in m.slide_layouts]} for m in ppt.slide_masters]
                item['pages']=[]
                for index,page in enumerate(ppt.slides,1):
                    shapes=[]
                    for s in page.shapes:
                        d={'id':s.shape_id,'name':s.name,'rect_mm':[round(x/36000,2) if x is not None else None for x in (s.left,s.top,s.width,s.height)]}
                        if s.has_text_frame:d['text']=s.text
                        if s.has_table:d['table']=[[c.text for c in row.cells] for row in s.table.rows]
                        if s.has_chart:d['series']=[{'name':v.name,'values':list(v.values)} for v in s.chart.series]
                        shapes.append(d)
                    nt=page.notes_slide.notes_text_frame if page.has_notes_slide else None
                    item['pages'].append({'page':index,'layout':page.slide_layout.name,'objects':shapes,'notes':nt.text if nt else ''})
        except (ValueError,TypeError,IndexError,KeyError,OSError) as err:
            item['read_issue']=str(err)
        result['input_files'].append(item)
    return result
