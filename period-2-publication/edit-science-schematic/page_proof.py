"""Read rendered geometry in PDF points and check nominated text in its intended page region."""
import math
import re
from pathlib import Path
import fitz
from casework import write

def box_on(page,box):
    if not isinstance(box,(list,tuple)) or len(box)!=4 or not all(type(v) in (float,int) and math.isfinite(v) for v in box):
        raise ValueError('Specify four finite coordinates.')
    x0,y0,x1,y1=box
    if not 0<=x0<x1<=1 or not 0<=y0<y1<=1:raise ValueError('Coordinates must be normalized and lie on the page.')
    return fitz.Rect(page.rect.x0+x0*page.rect.width,page.rect.y0+y0*page.rect.height,page.rect.x0+x1*page.rect.width,page.rect.y0+y1*page.rect.height)

def page_dimensions(pdf,spec):
    issues=[];rows=[];matches=[]
    with fitz.open(pdf) as doc:
        for page in doc:
            extent=page.rect
            words=page.get_text('words')
            edge=min((min(w[0]-extent.x0,w[1]-extent.y0,extent.x1-w[2],extent.y1-w[3]) for w in words),default=None)
            line_sizes=[s['size'] for b in page.get_text('dict')['blocks'] for line in b.get('lines',[]) for s in line['spans'] if s['text'].strip()]
            dims=[float(extent.width)*25.4/72,float(extent.height)*25.4/72]
            rows.append({'page':page.number+1,'size_mm':[round(v,3) for v in dims],'smallest_text_pt':round(min(line_sizes),2) if line_sizes else None,
                         'nearest_text_edge_mm':round(edge*25.4/72,2) if edge is not None else None})
            if 'size_mm' in spec and (len(spec['size_mm'])!=2 or any(abs(a-b)>float(spec.get('tolerance_mm',.6)) for a,b in zip(dims,spec['size_mm']))):
                issues.append(f'Page {page.number+1}: physical size outside specified tolerance.')
            if line_sizes and 'min_font_pt' in spec and min(line_sizes)+.1<float(spec['min_font_pt']):issues.append(f'Page {page.number+1}: inspect small text.')
        for rule in spec.get('regions',[]):
            number=rule['page'];phrase=rule['contains']
            if type(number)!=int or not 1<=number<=len(doc) or not phrase.strip():raise ValueError('Region needs a page and a text fragment.')
            page=doc[number-1];box=box_on(page,rule['box']);got=page.get_textbox(box)
            norm=lambda text:re.sub(r'\s+','',text).casefold()
            hit=norm(phrase) in norm(got)
            matches.append({'page':number,'box':rule['box'],'contains':phrase,'found':hit})
            if not hit:issues.append(f'Page {number}: expected text absent from its designated area: {phrase}.')
    return {'pages':rows,'regions':matches,'issues':issues}

def audit(stage,rendered,plan):
    report=page_dimensions(stage/rendered['pdf'],plan.get('page_proof',{}))
    write(stage/'page-proof.json',report)
    return report['issues']
