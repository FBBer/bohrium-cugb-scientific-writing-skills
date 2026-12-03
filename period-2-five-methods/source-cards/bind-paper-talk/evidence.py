"""Build a case-specific inventory; quoted support and visual inspection remain distinct."""
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
from casework import prepare, read, write
from zipfile import ZipFile
from posixpath import normpath, join

DRAW = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
PRES = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
SVG = '{http://www.w3.org/2000/svg}'

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()

def inside(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f'File not found inside input: {name}')
    return path

def ppt_inventory(path):
    from pptx import Presentation
    prs = Presentation(path)
    return {'size_emu':[prs.slide_width, prs.slide_height],
            'masters':[[{'name':l.name, 'placeholders':[
                [ph.placeholder_format.idx,ph.name] for ph in l.placeholders
            ]} for l in master.slide_layouts] for master in prs.slide_masters],
            'slides':[{'page':n,'layout':s.slide_layout.name,'objects':[
                {'id':obj.shape_id,'name':obj.name,'text':obj.text[:400] if obj.has_text_frame else '',
                 'type':str(obj.shape_type),'bounds_emu':[obj.left,obj.top,obj.width,obj.height]}
                for obj in s.shapes]} for n,s in enumerate(prs.slides,1)]}

def svg_inventory(path):
    tree = ET.parse(path)
    return [{'id':e.get('id'), 'tag':e.tag.rsplit('}',1)[-1],
             'text':' '.join(''.join(e.itertext()).split())[:150] if e.tag in {SVG+'text',SVG+'tspan'} else ''}
            for e in tree.iter() if e.get('id')]

def inspect(root, work):
    prepare(root, work)
    files = {}
    for p in sorted(root.rglob('*')):
        if not p.is_file() or p.is_symlink():
            continue
        info = {'bytes':p.stat().st_size,'sha256':digest(p)}
        try:
            if p.suffix.lower()=='.pptx':
                info['editable'] = ppt_inventory(p)
            if p.suffix.lower()=='.svg':
                info['editable'] = svg_inventory(p)
        except (ImportError,ValueError,KeyError,OSError,ET.ParseError) as error:
            info['inspection_issue'] = str(error)
        files[p.relative_to(root).as_posix()] = info
    write(work/'inventory.json',files)
    case=read(root/'case.json')
    return {'case_id':case['case_id'],'files':list(files),'output_contract':case.get('output_contract',{}),
            'source_index':str(work/'sources.json'),'editable_index':str(work/'inventory.json')}
