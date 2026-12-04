"""Inspect original materials, produce a native artifact and validate the actual case contract."""
import argparse,copy,hashlib,json,math,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
from lxml import etree as ET
from material import Sources,filehash,inspect,load,rooted,write

def han(code):
    return 0x3400<=code<=0x9fff or 0xf900<=code<=0xfaff

def missing_glyphs(page):
    expected={ord(c) for c in page.get_text() if han(ord(c))}
    drawn={c[0] for span in page.get_texttrace() for c in span['chars'] if c[1]>0 and han(c[0])}
    return expected-drawn

def render(native,out,dpi):
    import fitz
    if not 72<=dpi<=1200:raise ValueError('Set a print or screen DPI between 72 and 1200.')
    substitutions=[]
    if native.suffix=='.svg':
        import cairosvg
        pdf=out/'artwork.pdf'
        cairosvg.svg2pdf(url=str(native),write_to=str(pdf));engine='CairoSVG'
        with fitz.open(pdf) as trial:missing=missing_glyphs(trial[0])
        if missing:
            from plate import serifless
            replacement=serifless()
            tree=ET.parse(str(native),ET.XMLParser(resolve_entities=False,no_network=True))
            for node in tree.xpath('//*[local-name()="text" or local-name()="tspan"]'):
                if any(han(ord(c)) for c in ''.join(node.itertext())):
                    node.set('font-family',replacement)
                    old=node.get('style','')
                    node.set('style',re.sub(r'(^|;)\s*font-family\s*:[^;]*',r'\1',old).rstrip(';')+';font-family:'+replacement)
            cairosvg.svg2pdf(bytestring=ET.tostring(tree),write_to=str(pdf))
            substitutions.append({'format':'PDF/PNG','family':replacement,'reason':'Missing visible Chinese glyphs in initial export'})
    else:
        office=shutil.which('libreoffice') or shutil.which('soffice')
        if not office:raise ValueError('Editable file has been built; install an Office PDF renderer to finish the preview.')
        with tempfile.TemporaryDirectory() as temp:
            profile=Path(temp)/'profile'
            fontdir=profile/'user/fonts';fontdir.mkdir(parents=True)
            if shutil.which('fc-match'):
                font=Path(subprocess.check_output(['fc-match','-f','%{file}','sans-serif:lang=zh-cn'],text=True).strip())
                if font.is_file():shutil.copyfile(font,fontdir/font.name)
            call=subprocess.run([office,'-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to','pdf','--outdir',str(out),str(native)],capture_output=True,text=True,timeout=120)
            if call.returncode:raise ValueError('Office PDF export failed: '+call.stderr[-450:])
        pdf=out/(native.stem+'.pdf');engine='LibreOffice'
    pages=[]
    with fitz.open(pdf) as doc:
        for idx,p in enumerate(doc,1):
            missing=missing_glyphs(p)
            if missing:raise ValueError('Visible Chinese glyphs are absent in the PDF. Supply a font with coverage for '+''.join(chr(c) for c in sorted(missing)[:12]))
            img=p.get_pixmap(dpi=dpi,alpha=False);n=f'page-{idx:02d}.png';img.save(out/n)
            txt=p.get_text().strip()
            pages.append({'page':idx,'mm':[round(p.rect.width*25.4/72,3),round(p.rect.height*25.4/72,3)],'pixels':[img.width,img.height],'png':n,'text':txt,'fonts':sorted(set(f[3] for f in p.get_fonts()))})
    if not pages:raise ValueError('The rendered artifact is empty.')
    return {'engine':engine,'dpi':dpi,'pdf':pdf.name,'pages':pages,'font_substitutions':substitutions}

def schema_for(case):
    c=case.get('output_contract')
    if isinstance(c,dict):
        s=c.get('schema',c.get('json_schema',c))
        if isinstance(s,dict) and any(k in s for k in ('type','properties','required','$ref','anyOf','allOf','oneOf')):return s
        c=c.get('required_fields',c.get('fields',c))
        if isinstance(c,dict) and c and all(isinstance(k,str) and k.isidentifier() for k in c):c=list(c)
    if isinstance(c,list):
        names=[k if isinstance(k,str) else k.get('name') if isinstance(k,dict) else None for k in c]
        if names and all(isinstance(k,str) and k.isidentifier() for k in names):return {'type':'object','required':names}
    raise ValueError('Read the supplied output contract. For a prose or referenced contract pass its case-specific JSON Schema with --schema.')

def validate(root,out,external=None):
    import jsonschema
    case=load(root/'case.json');res=load(out/'result.json')
    schema=load(external) if external else schema_for(case)
    cls=jsonschema.validators.validator_for(schema);cls.check_schema(schema)
    errors=sorted(cls(schema).iter_errors(res),key=lambda err:str(list(err.path)))
    if errors:raise ValueError('Original result contract: '+' | '.join(f'{list(e.path)} {e.message}' for e in errors[:4]))
    if 'case_id' in case and 'case_id' in res and res['case_id']!=case['case_id']:raise ValueError('Wrong case_id in result.json.')
    rec=load(out/'delivery.json')
    for name,sha in rec['sha256'].items():
        if filehash(rooted(out,name))!=sha:raise ValueError('Published artifact changed: '+name)
    return {'status':'valid','native':rec['native'],'pages':len(load(out/'rendered.json')['pages'])}

def result_for(root,out,explicit=None):
    manifest=load(out/'delivery.json');c=load(root/'case.json');e=load(out/'evidence.json')
    vals={'case_id':c.get('case_id'),'native':manifest['native'],'files':sorted(manifest['sha256']),'evidence':e['claims'],'limits':manifest['limits'],'state':'partial' if manifest['limits'] else 'success'}
    template=explicit if explicit is not None else {'case_id':'@case_id','status':'@state','main_result':{'file':'@native'},'artifacts':'@files','sources':'@evidence','uncertainty':'@limits','change_records':manifest['changes']}
    def expand(x):
        if isinstance(x,str) and x[0:1]=='@' and x[1:] in vals:return vals[x[1:]]
        if isinstance(x,list):return [expand(v) for v in x]
        if isinstance(x,dict):return {k:expand(v) for k,v in x.items()}
        return x
    return expand(template)

def make(plan,book,dst):
    mode=plan['mode'];allowed=load(Path(__file__).with_name('scope.json'))['modes']
    if mode not in allowed:raise ValueError('Choose a native mode supported by the selected skill.')
    if mode in ('scene','repair'):
        from plate import scene,repair
        result=(scene if mode=='scene' else repair)(plan,book,dst)
    elif mode=='circuit':
        from arrange import layout
        result=layout(plan,book,dst)
    elif mode=='talk':
        from talk import build
        result=build(plan,book,dst)
    else:
        from plots import data_plot
        result=data_plot(plan,book,dst)
    return result

def build(args):
    dst=args.out;dst.mkdir(parents=True,exist_ok=True)
    p=load(args.plan);book=Sources(args.input)
    # Make each artifact set in an isolated directory before replacing owned output files.
    with tempfile.TemporaryDirectory(prefix='work-',dir=dst.parent) as temp:
        stage=Path(temp);native=make(p,book,stage)
        if p.get('limit_sources'):
            for j,r in enumerate(p['limit_sources'],1):book.cite(r,'scope/'+str(j))
        write(stage/'edit-plan.json',p)
        write(stage/'evidence.json',{'files':book.files,'claims':book.items})
        ready={'native':native.name,'limits':list(p.get('limits',[])),'changes':list(p.get('changes',[]))}
        try:preview=render(native,stage,int(p.get('dpi',200)))
        except (ImportError,OSError,ValueError,RuntimeError,subprocess.SubprocessError) as ex:
            ready['limits'].append('Export unavailable for this native artifact: '+str(ex))
            preview={'engine':None,'pages':[],'error':str(ex)}
        if preview['pages'] and 'tiff' in p.get('exports',[]):
            from PIL import Image
            for page in preview['pages']:
                n=page['page'];dpi=preview['dpi']
                with Image.open(stage/page['png']) as im:im.save(stage/f'page-{n:02d}.tiff',dpi=(dpi,dpi),compression='tiff_lzw')
        write(stage/'rendered.json',preview)
        if preview['pages'] and p.get('must_show'):
            for n,words in enumerate(p['must_show']):
                from material import fold
                for word in words:
                    if fold(word).replace(' ','') not in fold(preview['pages'][n]['text']).replace(' ',''):raise ValueError('Rendered page is missing expected text: '+word)
        ready['sha256']={x.name:filehash(x) for x in sorted(stage.iterdir()) if x.is_file()}
        write(stage/'delivery.json',ready)
        write(stage/'result.json',result_for(args.input,stage,p.get('result')))
        previous=load(dst/'delivery.json').get('sha256',{}) if (dst/'delivery.json').is_file() else {}
        for f in sorted(stage.iterdir()):os.replace(f,dst/f.name)
        for name in set(previous)-set(ready['sha256']):
            old=dst/name
            if old.parent==dst and old.is_file() and filehash(old)==previous[name]:old.unlink()
    return validate(args.input,dst,args.schema)

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('action',choices=['inspect','make','finish','check'])
    a.add_argument('--input',type=Path,default=Path('/input'));a.add_argument('--out',type=Path,default=Path('/app/output'))
    a.add_argument('--plan',type=Path,default=Path('/app/work/scene.json'));a.add_argument('--schema',type=Path);a.add_argument('--result',type=Path)
    args=a.parse_args()
    if args.action=='inspect':d=inspect(args.input)
    elif args.action=='make':d=build(args)
    else:
        if args.action=='finish':
            if not args.result:raise ValueError('Provide the result template with its case-specific fields.')
            write(args.out/'result.json',result_for(args.input,args.out,load(args.result)))
        d=validate(args.input,args.out,args.schema)
    print(json.dumps(d,ensure_ascii=False))
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,IndexError,RuntimeError) as ex:
        print(str(ex),file=sys.stderr);raise SystemExit(2)
