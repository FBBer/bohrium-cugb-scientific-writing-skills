"""Export genuine previews from editable material and reopen the PDF before acceptance."""
import os,shutil,subprocess,tempfile
from pathlib import Path

def fonts():
    result=subprocess.run(['fc-match','-f','%{family}|%{file}','Noto Sans CJK SC:lang=zh-cn'],capture_output=True,text=True,timeout=10) if shutil.which('fc-match') else None
    if result and '|' in result.stdout:
        name,path=result.stdout.split('|',1)
        if name and Path(path).is_file():return name.split(',')[0],path
    return 'sans-serif',None

def signed_bars(file):
    import zipfile
    from xml.etree import ElementTree as XML
    c={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
    with zipfile.ZipFile(file) as z:
        for name in z.namelist():
            if not name.startswith('ppt/charts/') or not name.endswith('.xml'):continue
            for node in XML.fromstring(z.read(name)).findall('.//c:barChart/c:ser/c:val//c:v',c):
                try:
                    if float(node.text)<0:return True
                except (TypeError,ValueError):continue
    return False

def office(src,pdf):
    exe=shutil.which('soffice') or shutil.which('libreoffice')
    if not exe:raise RuntimeError('An Office renderer is required for a verified PDF.')
    ODP=signed_bars(src)
    with tempfile.TemporaryDirectory(prefix='ppt-preview-') as folder:
        p=Path(folder);profile=p/'profile';env=os.environ.copy()
        _,file=fonts()
        if file:
            private=profile/'user/fonts';private.mkdir(parents=True)
            shutil.copyfile(file,private/Path(file).name)
            env.update(SAL_FONTPATH=str(private),SAL_FONTPATH_PRIVATE=str(private))
        cmd=[exe,'-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to']
        def convert(kind,path):
            run=subprocess.run([*cmd,kind,'--outdir',folder,str(path)],capture_output=True,env=env,text=True,timeout=90)
            dest=p/path.with_suffix('.'+kind).name
            if run.returncode or not dest.is_file():raise RuntimeError(f'Export to {kind} failed: '+(run.stderr or run.stdout)[-400:])
            return dest
        preview=convert('odp',src) if ODP else src
        shutil.copy2(convert('pdf',preview),pdf)
    return 'LibreOffice through ODP' if ODP else 'LibreOffice'

def export(file,out,dpi):
    import fitz
    pdf=out/(file.stem+'.pdf')
    if file.suffix=='.svg':
        import cairosvg
        cairosvg.svg2pdf(url=str(file),write_to=str(pdf))
        engine='CairoSVG'
    elif file.suffix=='.pptx':engine=office(file,pdf)
    else:raise ValueError('The first artifact must be a native drawing or slides.')
    pages=[]
    export_dpi=dpi if file.suffix=='.svg' else min(dpi,150)
    with fitz.open(pdf) as book:
        for i,page in enumerate(book,1):
            png=file.stem+'.png' if file.suffix=='.svg' and i==1 else f'page-{i:02d}.png'
            page.get_pixmap(dpi=export_dpi,alpha=False).save(out/png)
            text=page.get_text().strip()
            pages.append({'page':i,'preview':png,'width_mm':round(page.rect.width*25.4/72,3),'height_mm':round(page.rect.height*25.4/72,3),'selectable_characters':len(text)})
    if not pages:raise ValueError('The rendered PDF has no pages.')
    return {'pdf':pdf.name,'engine':engine,'dpi':export_dpi,'pages':pages}
