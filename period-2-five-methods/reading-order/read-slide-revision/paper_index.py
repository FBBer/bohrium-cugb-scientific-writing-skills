"""Locate figure/table captions on supplied paper pages and identify nearby image objects for visual confirmation."""
import argparse
from pathlib import Path
import re
from casework import write

CAPTION=re.compile(r'^\s*((?:fig(?:ure)?\.?|table|图|表)\s*(?:[Ss]\s*)?\d+[A-Za-z]?)\s*([.．:：)\-–]|\s{2,})',re.I)
def scan(file):
    import fitz
    captions=[]
    with fitz.open(file) as doc:
        for num,page in enumerate(doc,1):
            labels=[]
            for block in page.get_text('blocks',flags=fitz.TEXTFLAGS_TEXT):
                if len(block)>6 and block[6]!=0:continue
                text=' '.join(block[4].split());m=CAPTION.match(block[4])
                if m:labels.append((fitz.Rect(block[:4]),m.group(1),text))
            if not labels:continue
            images=[fitz.Rect(obj['bbox']) for obj in page.get_image_info() if obj['width']>40 and obj['height']>30]
            for bounds,label,text in labels:
                candidates=[]
                for img in images:
                    overlap=max(0,min(bounds.x1,img.x1)-max(bounds.x0,img.x0))
                    if min(bounds.width,img.width)<=0 or overlap/min(bounds.width,img.width)<.55:continue
                    distance=bounds.y0-img.y1
                    if -.5<=distance<page.rect.height*.18 and img.get_area()>page.rect.get_area()*.012:
                        candidates.append((distance,img))
                candidates.sort(key=lambda t:t[0])
                captions.append({'page':num,'label':label,'caption':text,'caption_bbox_pt':list(bounds),
                                 'rotation':page.rotation,'image_candidates_above':[list(rect) for _,rect in candidates[:3]]})
    return captions

def preview(pdf,number,image_out):
    import fitz
    from PIL import Image,ImageDraw
    entries=[c for c in scan(pdf) if c['page']==number]
    with fitz.open(pdf) as doc:
        if not 1<=number<=len(doc):raise ValueError('Physical page outside supplied PDF.')
        page=doc[number-1];scale=1.35;pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
        im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);pen=ImageDraw.Draw(im)
        for rec in entries:
            for points,color in [(rec['caption_bbox_pt'],'#873D19')]+[(r,'#0D6772') for r in rec['image_candidates_above']]:
                r=fitz.Rect(points)*page.rotation_matrix
                pen.rectangle(tuple(round(v*scale) for v in r),outline=color,width=2)
        image_out.parent.mkdir(parents=True,exist_ok=True);im.save(image_out)
    return entries
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pdf',type=Path)
    p.add_argument('--page',type=int,required=True);p.add_argument('--preview',required=True,type=Path)
    args=p.parse_args();result=preview(args.pdf,args.page,args.preview);print([(c['page'],c['label']) for c in result])
