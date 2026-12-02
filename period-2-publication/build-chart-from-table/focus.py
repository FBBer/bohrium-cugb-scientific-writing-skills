"""Render a whole page beside its specified detail; report PDF coordinates and text for inspection."""
from pathlib import Path
import fitz
from PIL import Image,ImageDraw,ImageFont
from casework import write
from page_proof import box_on
from fonts import choose

def bitmap(page,rect,width,height):
    factor=min(width/rect.width,height/rect.height,4)
    pix=page.get_pixmap(matrix=fitz.Matrix(factor,factor),clip=rect,colorspace=fitz.csRGB,alpha=False)
    return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)

def focus_pages(pdf,stage,rules):
    records=[];fontfile=choose()[1];font=ImageFont.truetype(fontfile,19) if fontfile else ImageFont.load_default()
    with fitz.open(pdf) as doc:
        for idx,rule in enumerate(rules,1):
            n=rule.get('page');label=str(rule.get('label','')).strip()
            if type(n)!=int or not 1<=n<=len(doc) or not label:raise ValueError('Each detail needs a page and a short label.')
            page=doc[n-1];rect=box_on(page,rule['box']);whole=bitmap(page,page.rect,510,375);crop=bitmap(page,rect,760,375)
            canvas=Image.new('RGB',(1332,448),'#f1f4f4');pen=ImageDraw.Draw(canvas)
            pen.text((16,12),f'P{n}  |  '+label,font=font,fill='#182a2b')
            lx,ly=18+(510-whole.width)//2,50+(375-whole.height)//2;canvas.paste(whole,(lx,ly))
            pen.rectangle((lx-1,ly-1,lx+whole.width,ly+whole.height),outline='#9ba8a9')
            dx=whole.width/page.rect.width;dy=whole.height/page.rect.height
            coords=(lx+(rect.x0-page.rect.x0)*dx,ly+(rect.y0-page.rect.y0)*dy,lx+(rect.x1-page.rect.x0)*dx,ly+(rect.y1-page.rect.y0)*dy)
            pen.rectangle(coords,outline='#ae3e28',width=3)
            cx,cy=549+(760-crop.width)//2,50+(375-crop.height)//2;canvas.paste(crop,(cx,cy))
            pen.rectangle((cx-1,cy-1,cx+crop.width,cy+crop.height),outline='#9ba8a9')
            filename=f'proof-detail-{idx:02}.png';canvas.save(stage/filename)
            records.append({'page':n,'label':label,'box':rule['box'],'pdf_points':list(rect),'file':filename,'excerpt':page.get_textbox(rect).strip()[:260]})
    write(stage/'proof-details.json',records);return records
