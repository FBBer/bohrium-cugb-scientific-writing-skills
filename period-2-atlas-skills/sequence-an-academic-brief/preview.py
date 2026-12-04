"""Produce physical PDF/PNG previews of the native master without altering its bytes."""
import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from lxml import etree


@lru_cache(maxsize=2)
def font_info(cjk=True):
    if not cjk:return 'DejaVu Sans',None
    exe=shutil.which('fc-match')
    if exe:
        proc=subprocess.run([exe,'-f','%{family}\n%{file}','sans-serif:lang=zh-cn'],capture_output=True,text=True,timeout=12)
        pair=proc.stdout.splitlines()
        if len(pair)==2 and Path(pair[1]).is_file():return pair[0].split(',')[0],Path(pair[1])
    return 'Noto Sans CJK SC',None


def office_pdf(src,target):
    tool=shutil.which('libreoffice') or shutil.which('soffice')
    if tool is None:raise RuntimeError('LibreOffice is required for actual slide rendering.')
    ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
    with ZipFile(src) as storage:
        signed=False
        for n in storage.namelist():
            if n.startswith('ppt/charts/') and n.endswith('.xml'):
                vals=etree.fromstring(storage.read(n)).xpath('//c:barChart/c:ser/c:val//c:pt/c:v/text()',namespaces=ns)
                signed=signed or any(float(v)<0 for v in vals)
    with TemporaryDirectory(prefix='scientific-slides-render-') as tmp:
        folder=Path(tmp)
        profile=folder/'profile'
        environ=os.environ.copy()
        family,font=font_info()
        if font:
            private=profile/'user/fonts';private.mkdir(parents=True)
            shutil.copyfile(font,private/font.name)
            environ.update(SAL_FONTPATH=str(private),SAL_FONTPATH_PRIVATE=str(private))
        def convert(f,suffix):
            result=subprocess.run([tool,'-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to',suffix,
                                   '--outdir',str(folder),str(f)],env=environ,capture_output=True,text=True,timeout=105)
            p=folder/(f.stem+'.'+suffix)
            if result.returncode or not p.is_file():raise RuntimeError(f'Office export of {f.name} to {suffix} failed.')
            return p
        projected=convert(src,'odp') if signed else src
        shutil.copyfile(convert(projected,'pdf'),target)
    return 'LibreOffice + ODP' if signed else 'LibreOffice'


def render(file,out,dpi):
    import fitz
    if not 72<=dpi<=1000:raise ValueError('DPI must be between 72 and 1000.')
    dest=out/(file.stem+'.pdf')
    if file.suffix=='.svg':
        import cairosvg
        cairosvg.svg2pdf(url=str(file),write_to=str(dest))
        engine='CairoSVG'
    else:
        engine=office_pdf(file,dest)
    pages=[]
    with fitz.open(dest) as doc:
        for i,p in enumerate(doc,1):
            f=out/f'preview-{i:02d}.png'
            pix=p.get_pixmap(dpi=dpi,alpha=False)
            pix.save(f)
            faces=p.get_fonts()
            pages.append({'page':i,'png':f.name,'pixels':[pix.width,pix.height],
                          'paper_mm':[round(p.rect.width*25.4/72,3),round(p.rect.height*25.4/72,3)],
                          'selectable_text':p.get_text().strip(),'fonts':sorted(set(n[3] for n in faces))})
    if not pages:raise ValueError('The actual PDF has no pages.')
    return {'engine':engine,'dpi':dpi,'pdf':dest.name,'pages':pages}
