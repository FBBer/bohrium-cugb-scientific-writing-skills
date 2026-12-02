"""Place an approved, source-verified reading note in the editable figure or a single native slide."""
from io import BytesIO
from pathlib import Path
import math
import re
import zipfile
from lxml import etree
from casework import write
from fonts import choose

SVG='http://www.w3.org/2000/svg'
A='http://schemas.openxmlformats.org/drawingml/2006/main'

def viewport(el):
    values=[float(x) for x in re.split(r'[\s,]+',el.get('viewBox','').strip()) if x]
    if len(values)!=4 or min(values[2:])<=0 or not all(map(math.isfinite,values)):
        raise ValueError('A positive SVG viewBox is required to add a note.')
    return values

def add_svg(path,text):
    from PIL import ImageFont
    doc=etree.parse(str(path),etree.XMLParser(resolve_entities=False,no_network=True))
    root=doc.getroot();x,y,w,h=viewport(root)
    if root.xpath('//*[@id="source-reading-note"]'):raise ValueError('Source-note ID already used.')
    family,font_file=choose()
    size=w/46
    font=ImageFont.truetype(font_file,100) if font_file else ImageFont.load_default(size=100)
    lines=[];current=''
    for char in text:
        if char=='\n' or (current and font.getlength(current+char)*size/100>w*.90):
            lines.append(current.rstrip());current=''
        if char!='\n':current+=char
    if current:lines.append(current.rstrip())
    if not lines:return
    pad=size*.9;extra=size*1.42*len(lines)+2*pad
    height=root.get('height')
    if height:
        match=re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*(mm|cm|in|pt|pc|px|%)?\s*',height)
        if not match:raise ValueError('SVG height must specify a length.')
        if match[2]!='%':root.set('height',f'{float(match[1])*(h+extra)/h:.5f}'+(match[2] or ''))
    root.set('viewBox',f'{x:g} {y:g} {w:.9g} {h+extra:.9g}')
    note=etree.SubElement(root,'{'+SVG+'}g',id='source-reading-note')
    etree.SubElement(note,'{'+SVG+'}rect',x=str(x),y=str(y+h),width=str(w),height=str(extra),fill='#edf3f2')
    for j,line in enumerate(lines):
        row=etree.SubElement(note,'{'+SVG+'}text',x=str(x+w*.044),y=str(y+h+pad+size*(1+j*1.42)),fill='#1a2928')
        row.set('font-family',family);row.set('font-size',str(size));row.text=line
    doc.write(str(path),encoding='UTF-8',xml_declaration=True)
    return {'id':'source-reading-note','lines':len(lines)}

def add_slide(path,text,spec):
    from pptx import Presentation
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    from pptx.oxml.xmlchemy import OxmlElement
    prs=Presentation(path);page=spec.get('slide');rect=spec.get('box')
    if type(page)!=int or not 1<=page<=len(prs.slides):raise ValueError('Select a valid slide for the source note.')
    if not isinstance(rect,list) or len(rect)!=4 or not all(type(v) in (int,float) and math.isfinite(v) for v in rect):raise ValueError('Supply normalized x, y, width and height.')
    x,y,w,h=rect
    if min(x,y)<0 or min(w,h)<=0 or x+w>1.000001 or y+h>1.000001:raise ValueError('Source note exceeds slide boundaries.')
    slide=prs.slides[page-1];part=str(slide.part.partname).lstrip('/')
    if any(s.name=='Source reading note' for s in slide.shapes):raise ValueError('The slide already contains the source note.')
    sh=slide.shapes.add_textbox(round(x*prs.slide_width),round(y*prs.slide_height),round(w*prs.slide_width),round(h*prs.slide_height))
    sh.name='Source reading note';tf=sh.text_frame
    tf.margin_top=tf.margin_bottom=tf.margin_left=tf.margin_right=0;tf.word_wrap=True
    para=tf.paragraphs[0];run=para.add_run();run.text=text
    font=run.font;family=choose(spec.get('font'))[0];font.name=family;font.size=Pt(float(spec.get('size_pt',14)))
    font.color.rgb=RGBColor.from_string('243B39');props=run._r.get_or_add_rPr()
    east=OxmlElement('a:ea');east.set('typeface',family);props.append(east)
    payload=slide.part.blob
    copy=BytesIO()
    with zipfile.ZipFile(path) as src,zipfile.ZipFile(copy,'w') as dst:
        for member in src.infolist():dst.writestr(member,payload if member.filename==part else src.read(member))
    path.write_bytes(copy.getvalue())
    return {'slide':page,'shape_id':sh.shape_id,'name':sh.name}

def annotate(stage,product,plan,ledger):
    spec=plan.get('reading_note')
    if not spec:return
    text=spec.get('text','').strip();refs=spec.get('sources',[])
    if not text or not refs:raise ValueError('The reading note needs text and a located passage.')
    resolved=[x for x in ledger if x.get('object')=='reading_note' and x.get('match')=='located excerpt']
    if len(resolved)!=len(refs):raise ValueError('The source of the visible note could not be located.')
    path=stage/product['editable']
    if path.suffix.lower()=='.svg':anchor=add_svg(path,text)
    elif path.suffix.lower()=='.pptx':anchor=add_slide(path,text,spec)
    else:raise ValueError('Unsupported editable note target.')
    write(stage/'reading-note.json',{'text':text,'native_object':anchor,'sources':resolved})
