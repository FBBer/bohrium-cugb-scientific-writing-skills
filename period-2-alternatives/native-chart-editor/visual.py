"""Inspect rendered glyphs and compare original and revised pages using the same converter."""
import re,tempfile,shutil
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw,ImageFont
import fitz
from casework import write
from evidence import inside
from exporting import export
from fonts import choose
def image_of(page,scale=1):
    pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False);return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
def inspect_pdf(pdf):
    result=[]
    with fitz.open(pdf) as doc:
        for i,page in enumerate(doc,1):
            invisible=[];zero=[];bitmap=image_of(page,1.5).convert('L')
            for b in page.get_text('dict')['blocks']:
                for line in b.get('lines',[]):
                    for span in line['spans']:
                        text=span['text'].strip()
                        if len(text)<2:continue
                        rect=fitz.Rect(span['bbox']) & page.rect
                        if rect.is_empty:invisible.append(text[:32]);continue
                        pix=bitmap.crop(tuple(int(v*1.5) for v in rect))
                        ext=pix.getextrema()
                        if ext and ext[1]-ext[0]<12:invisible.append(text[:32])
            for span in page.get_texttrace():
                for ch in span.get('chars',[]):
                    if ch[1]==0 and ch[0]>=0x3000 and chr(ch[0]).strip():zero.append(chr(ch[0]))
            result.append({'page':i,'missing_glyph_candidates':sorted(set(zero)),'low_contrast_text':invisible,'width_pt':round(page.rect.width,2),'height_pt':round(page.rect.height,2)})
    return result
def compare(p,root,out,rendered):
    name=p.get('starting_svg') or p.get('starting_deck')
    if not name:return []
    original=inside(root,name);results=[]
    with tempfile.TemporaryDirectory() as tmp:
        temp=Path(tmp);native=temp/('original'+original.suffix.lower())
        if original.suffix.lower()=='.svg':
            from lxml import etree
            from svg_edit import local_media
            tree=etree.parse(str(original),etree.XMLParser(resolve_entities=False,no_network=True))
            local_media(tree,original,root,temp);tree.write(str(native),encoding='UTF-8',xml_declaration=True)
        else:shutil.copyfile(original,native)
        ref=export(temp,native.name,{'dpi':120,'font':p.get('font'),'preview_via_odp':p.get('preview_via_odp',False)})
        with fitz.open(temp/ref['pdf']) as a,fitz.open(out/rendered['pdf']) as b:
            for i in range(min(len(a),len(b))):
                ia,ib=image_of(a[i]),image_of(b[i])
                same=ia.size==ib.size
                bbox=ImageChops.difference(ia,ib).getbbox() if same else None
                row={'page':i+1,'same_canvas':same,'identical_pixels':same and bbox is None,'change_box_px':list(bbox) if bbox else None}
                if not row['identical_pixels']:
                    ia.thumbnail((650,420));ib.thumbnail((650,420));w=max(ia.width,ib.width);h=max(ia.height,ib.height)
                    sheet=Image.new('RGB',(2*w+12,h+31),'#e9edef');sheet.paste(ia,((w-ia.width)//2,28));sheet.paste(ib,(w+12+(w-ib.width)//2,28))
                    draw=ImageDraw.Draw(sheet);file=choose()[1];font=ImageFont.truetype(file,16) if file else ImageFont.load_default()
                    draw.text((7,4),'Original',font=font,fill='black');draw.text((w+19,4),'Revised',font=font,fill='black')
                    row['comparison']=f'comparison-{i+1:02}.png';sheet.save(out/row['comparison'])
                results.append(row)
    return results
