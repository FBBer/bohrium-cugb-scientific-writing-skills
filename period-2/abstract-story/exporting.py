"""Produce actual previews of a native file with a fresh output/profile per conversion."""
from pathlib import Path
import shutil
import subprocess
import tempfile
from casework import write

def call(args):
    proc=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=120)
    if proc.returncode:raise RuntimeError(proc.stderr[-700:] or proc.stdout[-700:] or 'Renderer failed')
def export(out,editable,plan):
    src=out/editable
    if src.suffix=='.svg':
        pdf=src.with_suffix('.pdf');png=src.with_suffix('.png')
        if editable=='figure.svg' and plan.get('data') and pdf.is_file() and png.is_file():
            engine='matplotlib'
        else:
            import fitz
            try:
                import cairosvg
                cairosvg.svg2pdf(url=str(src),write_to=str(pdf))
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
            profile=(Path(tmp)/'profile').as_uri()
            call([office,'-env:UserInstallation='+profile,'--headless','--convert-to','pdf','--outdir',tmp,src])
            generated=Path(tmp)/pdf.name
            if not generated.is_file():raise RuntimeError('Office renderer produced no PDF.')
            shutil.copyfile(generated,pdf)
        engine='LibreOffice'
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
