"""Rasterize requested physical pages directly from the finished PDF and reopen each publication file."""
import math
from pathlib import Path
import fitz
from PIL import Image
from casework import write

def render_press(pdf,folder,spec):
    fmt=spec.get('format','tiff').lower();dpi=spec.get('dpi',300)
    if fmt not in ('tiff','png') or type(dpi)!=int or not 36<=dpi<=1200:raise ValueError('Print export needs TIFF or PNG and a DPI from 36 through 1200.')
    records=[]
    with fitz.open(pdf) as doc:
        numbers=spec.get('pages',list(range(1,len(doc)+1)))
        if not isinstance(numbers,list) or not numbers or any(type(n)!=int or not 1<=n<=len(doc) for n in numbers) or len(set(numbers))!=len(numbers):
            raise ValueError('Select distinct existing pages for print export.')
        for n in numbers:
            page=doc[n-1];w,h=page.rect.width,page.rect.height
            if math.ceil(w*dpi/72)*math.ceil(h*dpi/72)>70_000_000:
                raise ValueError(f'Page {n} exceeds the in-memory print size; render at a lower DPI or in tiles.')
            pix=page.get_pixmap(dpi=dpi,colorspace=fitz.csRGB,alpha=False)
            im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
            name=f'press-{n:02d}.'+('tif' if fmt=='tiff' else 'png')
            options={'compression':'tiff_lzw'} if fmt=='tiff' else {}
            im.save(folder/name,dpi=(dpi,dpi),**options)
            with Image.open(folder/name) as opened:
                opened.load()
                tagged=opened.info.get('dpi',())
                if opened.format!=fmt.upper() or opened.mode!='RGB' or opened.size!=im.size or len(tagged)!=2 or max(abs(v-dpi) for v in tagged)>.1:
                    raise ValueError(f'Failed to reopen {name} at its requested resolution.')
                records.append({'file':name,'page':n,'pixels':list(opened.size),'dpi':[round(float(v),3) for v in tagged],
                                'page_mm':[round(w*25.4/72,3),round(h*25.4/72,3)],'mode':opened.mode})
    write(folder/'print-files.json',records);return records
