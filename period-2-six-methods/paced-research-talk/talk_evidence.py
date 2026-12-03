"""Connect agenda claims to original documents and compose on native slide layouts."""
import math,re
from pathlib import Path
from evidence import inside
from source_draft import Records,require_text

def attach(root,work,story,filename):
    from brief import build_brief
    from proof import check_references
    from paper_index import scan
    table=Records(root,filename);build_brief(root,work)
    field=table.col('slide','page','页码',required=True)
    source_col=table.col('source','file','原始文件',required=True)
    loc_col=table.col('loc','locator','定位',required=True)
    quote_col=table.col('quote','excerpt','原文',required=True)
    kind_col=table.col('kind','type','类型')
    clip_col=table.col('clip','裁切')
    files={filename};scans={}
    anchored=set()
    for n,row in table.rows:
        page=int(require_text(row[field],'slide'))
        if not 1<=page<=len(story):raise ValueError(f'Evidence row {n} points past the provided agenda.')
        filename=require_text(row[source_col],'original filename')
        target=inside(root,filename);files.add(filename)
        locator=require_text(row[loc_col],'source position')
        excerpt=require_text(row[quote_col],'evidence excerpt')
        ref={'file':filename,'loc':locator,'quote':excerpt}
        located,errors=check_references({'sources':[ref]},root,work)
        if len(located)!=1 or errors:raise ValueError(f'Slide {page} evidence on row {n}: '+', '.join(errors))
        ref['loc']=located[0]['loc']
        s=story[page-1];s['sources'].append(ref)
        if page not in anchored:s['source_label']=f'{target.stem} · {ref["loc"]}'
        anchored.add(page)
        kind=str(row[kind_col] or 'text').strip().lower() if kind_col else 'text'
        if kind=='text':continue
        if kind!='figure' or target.suffix.lower()!='.pdf':raise ValueError('Visual evidence uses a named figure from a supplied PDF.')
        if any(s.get(key) for key in ('picture','chart','table','comparison')):raise ValueError(f'Slide {page} already has an evidence panel.')
        parsed=re.fullmatch(r'p([1-9]\d*)/(.+)',ref['loc'])
        if not parsed:raise ValueError('Use pPHYSICAL_PAGE/Figure NUMBER or pPHYSICAL_PAGE/Table NUMBER.')
        physical=int(parsed[1]);tag=parsed[2]
        if filename not in scans:scans[filename]=scan(target)
        figs=[f for f in scans[filename] if f['page']==physical and f['label']==tag]
        if len(figs)!=1:raise ValueError('Original figure caption is absent or ambiguous.')
        clip=None
        if clip_col and row[clip_col]:
            clip=[float(x) for x in str(row[clip_col]).split(',')]
            if len(clip)!=4 or not all(math.isfinite(v) for v in clip):raise ValueError('Give four finite PDF point coordinates.')
        if not clip:
            candidates=figs[0]['image_candidates_above']
            if len(candidates)!=1:raise ValueError('Inspect the physical page and supply one verified crop in PDF points.')
            clip=candidates[0]
        s['picture']={'file':filename,'page':physical,'clip_pt':clip,'box':[.41,.25,.55,.60],'id':tag}
        s.update(body_box=[.06,.28,.31,.49],body_font_pt=18,source_label=f'{Path(filename).stem} · {tag} · p{physical}')
    missing=[n for n in range(1,len(story)+1) if n not in anchored]
    if missing:raise ValueError('The evidence table lacks source rows for slides '+', '.join(map(str,missing)))
    for slide in story:
        cited={}
        for ref in slide['sources']:
            if ref['file'] in files and ref['file']!=table.name:
                cited.setdefault(ref['file'],[]).append(ref['loc'])
        slide['source_label']=' · '.join(Path(f).stem+' · '+', '.join(dict.fromkeys(locators)) for f,locators in cited.items())

    return sorted(files)

def within_template(prs,sl,slide):
    """Honor the source master title and available area for a figure or native comparison."""
    from pptx.enum.shapes import PP_PLACEHOLDER
    from content_fit import bbox,TYPES
    W,H=prs.slide_width,prs.slide_height
    title=sl.shapes.title
    normalized=lambda rect:[v/axis for v,axis in zip(rect,(W,H,W,H))]
    x0,y0,x1,y1=.052,.19,.948,.89
    title_bounds=bbox(title) if title is not None else None
    if title_bounds:y0=max(y0,(title_bounds[1]+title_bounds[3])/H+.022)
    lower={PP_PLACEHOLDER.DATE,PP_PLACEHOLDER.FOOTER,PP_PLACEHOLDER.SLIDE_NUMBER}
    for ph in sl.slide_layout.placeholders:
        bound=bbox(ph)
        if bound and ph.placeholder_format.type in lower and bound[1]/H>.72:
            y1=min(y1,bound[1]/H-.012)
    safe=[x0,y0,x1-x0,y1-y0]
    if min(safe[2:])<.17:raise ValueError('The named native layout has insufficient space under its title.')
    has_panel=next((k for k in ('picture','chart','table','comparison') if slide.get(k)),None)
    s=dict(slide)
    if title is not None:s.pop('title_box',None)
    body=next((p for p in sl.placeholders if p.has_text_frame and p.placeholder_format.type in TYPES and p!=title),None)
    body_bounds=bbox(body) if body is not None else None
    body_region=normalized(body_bounds) if body_bounds is not None else None
    body_ok=body_region and body_region[1]>=y0-.012 and body_region[1]+body_region[3]<=y1+.012
    if has_panel:
        s['body_box']=[x0,y0+.017,safe[2]*.31,safe[3]-.025]
        s['body_font_pt']=17 if safe[3]<.39 else 19
        panel=[x0+safe[2]*.35,y0+.014,safe[2]*.65,safe[3]-.028]
        s[has_panel]={**slide[has_panel],'box':panel}
    elif body_ok:s.pop('body_box',None)
    else:s['body_box']=safe
    s['footer_box']=[x0,y1+.004,x1-x0,min(.038,.96-y1-.004)]
    return s

def speaker_guide(story,timeline,out):
    blocks=['# Presenter guide','']
    for item,clock in zip(story,timeline,strict=True):
        start,end=clock['start_s'],clock['end_s']
        blocks.extend([f"## {clock['slide']} · {item['title']} · {start}–{end} s",''])
        blocks.extend([*item.get('body',[]),''])
        if item.get('transition'):blocks.extend([item['transition'],''])
        if item.get('qa'):blocks.extend([item['qa'],''])
        blocks.extend([f"- {q['file']} · {q['loc']}" for q in item.get('sources',[])])
        blocks.append('')
    (out/'presenter-guide.md').write_text('\n'.join(blocks),encoding='utf8')
