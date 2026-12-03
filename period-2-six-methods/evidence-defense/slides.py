"""Create native slide objects on the actual specified layouts and preserve per-page evidence."""
from pathlib import Path
from io import BytesIO
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.util import Pt
from casework import write
from evidence import inside
def choose_layout(prs, selector):
    layouts=[layout for m in prs.slide_masters for layout in m.slide_layouts]
    if isinstance(selector,dict):
        return prs.slide_masters[selector['master']].slide_layouts[selector['index']]
    if isinstance(selector,int):return layouts[selector]
    if selector is not None:
        hits=[layout for layout in layouts if layout.name==selector]
        if len(hits)!=1:raise ValueError(f'Choose an existing unambiguous layout for {selector!r}, or master/index.')
        return hits[0]
    return next((l for l in layouts if any(ph.placeholder_format.type==PP_PLACEHOLDER.OBJECT for ph in l.placeholders)),layouts[0])
def clear_sample_slides(prs):
    ids=prs.slides._sldIdLst
    for sid in list(ids):
        prs.part.drop_rel(sid.rId);ids.remove(sid)
def box(prs,xy):
    x,y,w,h=xy
    if min(x,y)<0 or min(w,h)<=0 or x+w>1.001 or y+h>1.001:raise ValueError('Fractional box outside slide: '+repr(xy))
    return [int(i*s) for i,s in zip((x,y,w,h),(prs.slide_width,prs.slide_height,prs.slide_width,prs.slide_height))]
def add_text(slide,prs,bounds,text,size,name):
    shape=slide.shapes.add_textbox(*box(prs,bounds));shape.name=name
    tf=shape.text_frame;tf.word_wrap=True;tf.text=text
    for p in tf.paragraphs:p.font.size=Pt(size)
    return shape
def write_body(frame,paragraphs):
    frame.clear();frame.word_wrap=True
    for j,text in enumerate(paragraphs):
        p=frame.paragraphs[0] if j==0 else frame.add_paragraph()
        p.text=text;p.level=0
def add_visual(slide,prs,pic,root):
    from PIL import Image
    path=inside(root,pic['file'])
    if path.suffix.lower()=='.pdf':
        import fitz
        with fitz.open(path) as doc:
            if not 1<=int(pic['page'])<=len(doc):raise ValueError('PDF page outside source document.')
            page=doc[int(pic['page'])-1];clip=fitz.Rect(pic['clip_pt']) if 'clip_pt' in pic else page.rect
            if clip.is_empty or not page.rect.contains(clip):raise ValueError('Figure crop outside PDF page')
            target_width=prs.slide_width/914400*pic.get('box',[.52,.24,.42,.48])[2]
            requested=float(pic.get('render_dpi',220))
            if not 72<=requested<=600:raise ValueError('Set render_dpi between 72 and 600 for a paper crop.')
            scale=min(8,3200/max(clip.width,clip.height),max(1,target_width*requested/clip.width))
            stream=BytesIO(page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=clip,alpha=False).tobytes('png'))
    else:stream=BytesIO(path.read_bytes())
    x,y,w,h=box(prs,pic.get('box',[.52,.24,.42,.48]))
    with Image.open(stream) as im:iw,ih=im.size
    scale=min(w/iw,h/ih);nw,nh=int(iw*scale),int(ih*scale);stream.seek(0)
    sh=slide.shapes.add_picture(stream,int(x+(w-nw)/2),int(y+(h-nh)/2),nw,nh);sh.name=pic.get('id','Source figure')
def build(p,root,out,mode):
    if p.get('starting_deck'):
        from office_edit import adapt,edit_deck
        if p.get('template') and not p.get('edits'):return adapt(p,root,out)
        return edit_deck(p,root,out)
    template=p.get('template')
    prs=Presentation(inside(root,template)) if template else Presentation()
    clear_sample_slides(prs)
    story=p['slides']
    if not story:raise ValueError('No pages supplied.')
    if p.get('slide_count',len(story))!=len(story):raise ValueError('Requested page count differs from storyboard.')
    if p.get('duration_seconds') is not None and sum(s.get('seconds',0) for s in story)!=p['duration_seconds']:
        raise ValueError('Slide durations must add up to the specified total.')
    evidence=[];timeline=[];elapsed=0;notes=[]
    for n,s in enumerate(story,1):
        layout=choose_layout(prs,s.get('layout'));slide=prs.slides.add_slide(layout)
        if template and p.get('use_native_master_geometry'):
            from talk_evidence import within_template
            s=within_template(prs,slide,s)
        title=slide.shapes.title
        if title is None:title=add_text(slide,prs,[.06,.05,.88,.13],s['title'],30,'Claim')
        else:title.text=s['title']
        if s.get('title_box'):
            from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
            from pptx.dml.color import RGBColor
            title.left,title.top,title.width,title.height=box(prs,s['title_box'])
            tf=title.text_frame;tf.word_wrap=True;tf.margin_left=0;tf.margin_right=0;tf.margin_top=0;tf.margin_bottom=0
            tf.vertical_anchor=MSO_ANCHOR.MIDDLE
            for para in tf.paragraphs:
                para.alignment=PP_ALIGN.LEFT;para.font.size=Pt(s.get('title_font_pt',26));para.font.bold=True
                para.font.color.rgb=RGBColor.from_string('172F40')
        if p.get('title_align')=='left':
            from pptx.enum.text import PP_ALIGN
            for para in title.text_frame.paragraphs:para.alignment=PP_ALIGN.LEFT
        body=s.get('body',[])
        if body:
            ph=next((x for x in slide.placeholders if x!=title and x.placeholder_format.type in (PP_PLACEHOLDER.BODY,PP_PLACEHOLDER.OBJECT,PP_PLACEHOLDER.SUBTITLE)),None)
            if ph is not None and 'body_box' not in s:write_body(ph.text_frame,body)
            else:add_text(slide,prs,s.get('body_box',[.06,.24,.87,.46]),'\n'.join(body),s.get('body_font_pt',20),'Body')
        if s.get('evidence_card'):
            from pptx.dml.color import RGBColor
            card=add_text(slide,prs,[.065,.54,.87,.27],s['evidence_card'],17,'Original evidence excerpt')
            card.fill.solid();card.fill.fore_color.rgb=RGBColor.from_string('EAF2F5')
            for para in card.text_frame.paragraphs:para.font.color.rgb=RGBColor.from_string('294351')
        comparison=None
        if s.get('comparison'):
            from slide_evidence import add_comparison
            comparison=add_comparison(slide,prs,root,s['comparison'])
        chart_map=[]
        if s.get('chart'):
            from native_chart import insert
            chart_map=insert(slide,prs,s['chart'],root,s['chart'].get('box',[.1,.29,.80,.55]))
        if s.get('picture'):add_visual(slide,prs,s['picture'],root)
        if s.get('table'):
            t=s['table'];rows=t['rows']
            if not rows or not rows[0] or len({len(r) for r in rows})!=1:raise ValueError('Require a rectangular editable table')
            tbl=slide.shapes.add_table(len(rows),len(rows[0]),*box(prs,t.get('box',[.08,.51,.83,.31]))).table
            for i,row in enumerate(rows):
                for j,v in enumerate(row):
                    cell=tbl.cell(i,j);cell.text=str(v)
                    from pptx.enum.text import MSO_ANCHOR,PP_ALIGN
                    cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                    for para in cell.text_frame.paragraphs:
                        para.font.size=Pt(t.get('font_pt',18));para.font.bold=(i==0);para.alignment=PP_ALIGN.CENTER
        note='\n'.join(filter(None,[s.get('notes'),s.get('transition'),s.get('qa')]))
        citations=' · '.join(str(r.get('file',''))+' '+str(r.get('loc','')) for r in s.get('sources',[]))
        note='\n'.join(filter(None,[note,citations]))
        if note:slide.notes_slide.notes_text_frame.text=note
        if s.get('source_label'):add_text(slide,prs,s.get('footer_box',[.07,.91,.86,.06]),s['source_label'],s.get('source_font_pt',11),'Source and scope')
        sec=s.get('seconds',0)
        if type(sec) not in (int,float) or sec<0:raise ValueError('Use nonnegative slide seconds.')
        timeline.append({'slide':n,'start_s':elapsed,'end_s':elapsed+sec,'role':s.get('role'),'audience':p.get('audience'),'transition':s.get('transition'),'question':s.get('qa'),'seconds_origin':s.get('seconds_origin')});elapsed+=sec
        notes.append('## '+str(n)+' · '+s['title']+'\n\n'+note+'\n')
        evidence.append({'slide':n,'title':s['title'],'layout':layout.name,'layout_part':str(layout.part.partname),
                         'sources':s.get('sources',[]),'comparison_source':comparison,'chart_source_rows':chart_map,'seconds':s.get('seconds'),'notes':note,'picture':s.get('picture')})
    from slide_evidence import timing_review
    timing_review(story,timeline,out)
    if p.get('presenter_guide'):
        from talk_evidence import speaker_guide
        speaker_guide(story,timeline,out)
    prs.save(out/'presentation.pptx')
    write(out/'timing.json',timeline);(out/'speaker-notes.md').write_text('\n'.join(notes),encoding='utf-8')
    write(out/'storyboard.json',p);write(out/'slide-map.json',evidence)
    if p.get('defense_questions'):
        from defense_sheet import materialize
        materialize(p,root,out)
    return {'editable':'presentation.pptx','pages':len(story)}
