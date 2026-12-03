"""Resolve a reader's selected paper figure into an explicit crop and original caption passage."""
from casework import read,write
from paper_index import scan
from evidence import inside
import argparse
from pathlib import Path
import re

def normalize(s):return ' '.join(s.split()).casefold()

def resolve(root,paper,requests):
    path=inside(root,paper);items=scan(path);output=[]
    for req in requests:
        hits=[x for x in items if normalize(x['label'])==normalize(req['label']) and
              (not req.get('page') or x['page']==req['page']) and normalize(req['quote']) in normalize(x['caption'])]
        if len(hits)!=1:raise ValueError('A figure must match exactly one original caption: '+req['label'])
        hit=hits[0];regions=hit['image_candidates_above']
        if 'clip_pt' in req:region=req['clip_pt']
        elif len(regions)==1:region=regions[0]
        else:raise ValueError('Inspect the PDF page and supply clip_pt for '+req['label']+'.')
        import fitz
        with fitz.open(path) as doc:
            bounds=fitz.Rect(region)
            if bounds.is_empty or not doc[hit['page']-1].rect.contains(bounds):raise ValueError('Selected crop exceeds original page.')
        output.append({'picture':{'file':paper,'page':hit['page'],'clip_pt':list(bounds),'box':req.get('box',[.29,.20,.66,.65])},
                       'sources':[{'file':paper,'loc':'p'+str(hit['page'])+'/'+hit['label'],'quote':req['quote']}],'caption':hit['caption']})
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('paper');p.add_argument('requests',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--input',type=Path,default=Path('/input'));a=p.parse_args()
    write(a.output,resolve(a.input,a.paper,read(a.requests)))
