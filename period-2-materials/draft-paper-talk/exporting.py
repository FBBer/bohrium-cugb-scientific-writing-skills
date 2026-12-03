"""Produce actual previews of a native file with a fresh output/profile per conversion."""
from pathlib import Path
import shutil
import os
from fonts import choose
import subprocess
import tempfile
from casework import write

def call(args,env=None):
    proc=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=120,env=env)
    if proc.returncode:raise RuntimeError(proc.stderr[-700:] or proc.stdout[-700:] or 'Renderer failed')
def signed_bars(native):
    """Detect negative bar data already stored in the native chart, before previewing it."""
    from zipfile import ZipFile
    from xml.etree import ElementTree as ET
    ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
    with ZipFile(native) as deck:
        for name in deck.namelist():
            if not name.startswith('ppt/charts/') or not name.endswith('.xml'):continue
            tree=ET.fromstring(deck.read(name))
            for value in tree.findall('.//c:barChart/c:ser/c:val//c:v',ns):
                try:
                    if float(value.text)<0:return True
                except (TypeError,ValueError):continue
    return False

def export(out,editable,plan):
    src=out/editable
    if src.suffix=='.svg':
        pdf=src.with_suffix('.pdf');png=src.with_suffix('.png')
        if editable=='figure.svg' and plan.get('data') and not plan.get('reading_note') and pdf.is_file() and png.is_file():
            engine='matplotlib'
        else:
            import fitz
            try:
                import cairosvg
                from lxml import etree
                tree=etree.parse(str(src),etree.XMLParser(resolve_entities=False,no_network=True))
                for node in tree.iter():
                    family=node.get('font-family')
                    if family and ',' in family:
                        # Cairo's toy text API can mistake a CSS family list for one missing font.
                        candidates=[f.strip().strip(chr(34)+chr(39)) for f in family.split(',')]
                        actual=next((f for f in candidates if choose(f)[0]==f and choose(f)[1]),choose()[0])
                        node.set('font-family',actual)
                cairosvg.svg2pdf(bytestring=etree.tostring(tree),url=str(src),write_to=str(pdf))
                engine='CairoSVG'
            except (ImportError,OSError):
                if not shutil.which('inkscape'):raise RuntimeError('Install CairoSVG with Cairo or Inkscape.')
                call(['inkscape',src,'--export-type=pdf','--export-filename='+str(pdf)])
                engine='Inkscape'
            with fitz.open(pdf) as checked:
                if len(checked)!=1:raise ValueError('SVG exporter did not produce one readable PDF page; try another installed renderer.')
                checked[0].get_pixmap(dpi=int(plan.get('dpi',300)),alpha=False).save(png)
    else:
        pdf=src.with_suffix('.pdf')
        office=shutil.which('soffice') or shutil.which('libreoffice')
        if not office:raise RuntimeError('LibreOffice unavailable: editable presentation retained; record missing preview.')
        with tempfile.TemporaryDirectory() as tmp:
            profile=Path(tmp)/'profile'
            env=os.environ.copy()
            family,filename=choose(plan.get('font'))
            if filename:
                private=profile/'user'/'fonts';private.mkdir(parents=True)
                (private/Path(filename).name).symlink_to(Path(filename).resolve())
                env['SAL_FONTPATH']=str(private)+os.pathsep+env.get('SAL_FONTPATH','')
                env['SAL_FONTPATH_PRIVATE']=str(private)
            args=[office,'-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to']
            render_from=src
            through_odp=src.suffix.lower()=='.pptx' and signed_bars(src)
            if through_odp:
                call([*args,'odp','--outdir',tmp,src],env)
                render_from=Path(tmp)/src.with_suffix('.odp').name
                if not render_from.is_file():raise RuntimeError('Office renderer could not prepare a signed-chart ODP preview.')
            call([*args,'pdf','--outdir',tmp,render_from],env)
            generated=Path(tmp)/pdf.name
            if not generated.is_file():raise RuntimeError('Office renderer produced no PDF.')
            shutil.copyfile(generated,pdf)
        engine='LibreOffice via ODP' if through_odp else 'LibreOffice'
    import fitz
    with fitz.open(pdf) as doc:
        if not len(doc):raise ValueError('PDF has no pages')
        pages=[]
        for i,page in enumerate(doc,1):
            name=f'page-{i:02}.png'
            if src.suffix=='.pptx':
                page.get_pixmap(matrix=fitz.Matrix(1.45,1.45),alpha=False).save(out/name)
            pages.append({'page':i,'points':[round(page.rect.width,2),round(page.rect.height,2)],
                          'preview':name if src.suffix=='.pptx' else png.name,'characters':len(page.get_text().strip())})
    report={'renderer':engine,'pdf':pdf.name,'pages':pages}
    write(out/'render-check.json',report)
    return report
